"""Day-by-day simulation. Decide on the week's last close, trade at the next open."""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .costs import buy_cost, sell_cost
from .decision import BUY, SELL, decide


@dataclass
class Position:
    name: int
    shares: int
    entry_day: int
    entry_price: float
    paid: float                  # everything spent, costs included
    planned_loss: float
    stop: float
    top: float                   # highest close since entry
    score: float
    reason: str
    last_price: float


@dataclass
class Result:
    equity: pd.Series
    invested: pd.Series
    trades: pd.DataFrame
    decisions: pd.DataFrame
    pauses: list


def run(market, factors, cfg, start, end, keep_decisions=False):
    """Split the money into sleeves that decide on different weeks, and add them up.

    One portfolio that decides every fourth week can be lucky or unlucky with
    its weeks. Four staggered ones average that luck away.
    """
    part = replace(cfg, capital=cfg.capital / cfg.sleeves)
    runs = [Backtest(market, factors, part, start, end, k, keep_decisions).run() for k in range(cfg.sleeves)]
    equity = sum(r.equity for r in runs)
    invested = sum(r.invested * r.equity for r in runs) / equity
    trades = pd.concat([r.trades.assign(sleeve=k) for k, r in enumerate(runs)], ignore_index=True)
    decisions = pd.concat([r.decisions.assign(sleeve=k) for k, r in enumerate(runs)], ignore_index=True)
    pauses = [f"sleeve {k + 1}: {d}" for k, r in enumerate(runs) for d in r.pauses]
    return Result(equity, invested, trades, decisions, pauses)


class Backtest:
    def __init__(self, market, factors, cfg, start, end, sleeve=0, keep_decisions=False):
        self.cfg, self.keep = cfg, keep_decisions
        self.dates = market.close.index
        self.names = list(market.close.columns)
        self.o, self.h, self.l, self.c = (x.to_numpy() for x in (market.open, market.high, market.low, market.close))
        self.value = market.traded_value.to_numpy()
        self.universe = market.universe.to_numpy()
        self.atr = factors["atr"].to_numpy()
        self.scores = {f: factors[f].to_numpy() for f in cfg.factors}
        self.health = factors["health"]["health"].to_numpy()
        self.first = self.dates.searchsorted(pd.Timestamp(start))
        self.last = self.dates.searchsorted(pd.Timestamp(end), side="right") - 1
        week = self.dates.to_period("W")
        last_of_week = np.append(week[1:] != week[:-1], False)
        turn = (week.astype("int64") - sleeve) % cfg.review_weeks == 0
        self.decision_day = last_of_week & turn

        self.cash = cfg.capital
        self.book = {}               # column number -> Position
        self.to_sell, self.to_buy = {}, []
        self.trades, self.log, self.pauses = [], [], []

    def run(self):
        equity, invested = [], []
        peak, paused_until = self.cfg.capital, -1
        for d in range(self.first, self.last + 1):
            self.sell_at_open(d)
            self.buy_at_open(d)
            self.check_stops(d)
            held = self.mark_to_market(d)
            total = self.cash + held
            equity.append(total)
            invested.append(held / total)

            if d == paused_until:
                peak = total
            peak = max(peak, total)
            if d > paused_until and total < peak * (1 - self.cfg.max_drawdown):
                paused_until = d + self.cfg.pause_days
                self.pauses.append(str(self.dates[d].date()))
                self.to_sell = {n: "circuit breaker: portfolio fell 20% from its peak" for n in self.book}
                self.to_buy = []
            elif self.decision_day[d]:
                self.make_decisions(d, total, allow_buys=d > paused_until)

        for n in list(self.book):    # value what is left at the last close, costs included
            self.close_position(n, self.last, self.book[n].last_price, "still open when the test ended")
        equity[-1] = self.cash
        days = self.dates[self.first:self.last + 1]
        return Result(pd.Series(equity, days), pd.Series(invested, days), pd.DataFrame(self.trades),
                      pd.DataFrame(self.log), self.pauses)

    # ---- deciding -------------------------------------------------------
    def make_decisions(self, d, total, allow_buys):
        cfg, health = self.cfg, self.health[d]
        buys = []
        self.to_sell, self.to_buy = dict(self.to_sell), []
        members = set(np.flatnonzero(self.universe[d])) | set(self.book)
        scores_now = {}
        for n in sorted(members):
            row = {f: s[d, n] for f, s in self.scores.items()}
            choice = decide(row, health, n in self.book, cfg)
            scores_now[n] = choice.score
            if choice.action == SELL:
                self.to_sell.setdefault(n, choice.reason)
            elif choice.action == BUY and allow_buys:
                buys.append((choice.score, n, choice.reason))
            if self.keep:
                self.log.append({"date": self.dates[d], "ticker": self.names[n], "action": choice.action,
                                 "score": choice.score, "health": health, "reason": choice.reason, **row})

        limit = 0.5 if cfg.use_health and not health >= cfg.health_half else 1.0
        self.trim_to(limit * total, scores_now, health)
        staying = sum(p.shares * p.last_price for n, p in self.book.items() if n not in self.to_sell)
        room = limit * total - staying
        slots = cfg.max_positions - sum(n not in self.to_sell for n in self.book)
        for score, n, reason in sorted(buys, reverse=True):
            if slots == 0 or room < 0.01 * total:
                break
            order = self.size_order(d, n, total, room)
            if order:
                self.to_buy.append((n, order, score, reason))
                room -= order
                slots -= 1

    def trim_to(self, limit, scores_now, health):
        """In an unhealthy market, sell the weakest stocks until we are under the limit."""
        keep = [n for n in self.book if n not in self.to_sell]
        held = sum(self.book[n].shares * self.book[n].last_price for n in keep)
        for n in sorted(keep, key=lambda n: scores_now[n]):
            if held <= limit * 1.02:     # small tolerance, so price drift does not cause trades
                break
            held -= self.book[n].shares * self.book[n].last_price
            self.to_sell[n] = f"market health fell to {health:.0f}, cutting to half invested, weakest first"

    def size_order(self, d, n, total, room):
        """Rupees to spend: the smallest of four limits."""
        cfg = self.cfg
        stop_distance = cfg.stop_atr * self.atr[d, n] / self.c[d, n]
        if not stop_distance > 0:
            return 0
        return min(cfg.risk_per_trade * total / stop_distance, cfg.max_weight * total,
                   cfg.max_volume_share * self.value[d, n], room)

    # ---- trading --------------------------------------------------------
    def sell_at_open(self, d):
        for n in list(self.to_sell):
            if n not in self.book:
                del self.to_sell[n]
            elif self.can_trade(d, n):
                self.close_position(n, d, self.o[d, n], self.to_sell.pop(n))

    def buy_at_open(self, d):
        cfg = self.cfg
        for n, rupees, score, reason in self.to_buy:
            if not self.can_trade(d, n):
                continue
            price = self.o[d, n] * (1 + cfg.slippage)
            shares = int(min(rupees, self.cash * 0.997) / price)
            if shares < 1:
                continue
            paid = shares * price + buy_cost(shares * price, cfg)
            distance = cfg.stop_atr * self.atr[d - 1, n]
            self.cash -= paid
            self.book[n] = Position(n, shares, d, price, paid, shares * distance, price - distance, price,
                                    score, reason, price)
        self.to_buy = []

    def check_stops(self, d):
        for n, p in list(self.book.items()):
            if self.can_trade(d, n) and self.l[d, n] <= p.stop:
                fill = min(self.o[d, n], p.stop)     # a gap down fills at the open, not at the stop
                self.close_position(n, d, fill, "stop hit")
                self.to_sell.pop(n, None)

    def close_position(self, n, d, price, why):
        p, cfg = self.book.pop(n), self.cfg
        price *= 1 - cfg.slippage
        got = p.shares * price - sell_cost(p.shares * price, cfg)
        self.cash += got
        self.trades.append({
            "ticker": self.names[n], "bought": self.dates[p.entry_day], "sold": self.dates[d],
            "days": d - p.entry_day, "shares": p.shares, "buy_price": p.entry_price, "sell_price": price,
            "spent": p.paid, "profit": got - p.paid, "return": got / p.paid - 1,
            "planned_loss": p.planned_loss, "score": p.score, "why_bought": p.reason, "why_sold": why})

    def mark_to_market(self, d):
        for n, p in self.book.items():
            if self.c[d, n] == self.c[d, n]:
                p.last_price = self.c[d, n]
                p.top = max(p.top, p.last_price)
                trail = p.top - self.cfg.stop_atr * self.atr[d, n]
                if self.cfg.trailing and trail > p.stop:
                    p.stop = trail
        return sum(p.shares * p.last_price for p in self.book.values())

    def can_trade(self, d, n):
        """False with no price, or when the stock is locked at one price all day (circuit limit)."""
        return self.o[d, n] == self.o[d, n] and self.h[d, n] > self.l[d, n]
