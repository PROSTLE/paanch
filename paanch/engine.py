"""Day-by-day simulation. Decide on the week's last close, trade at the next open.

The money is split into four sleeves. Each week only one sleeve is reviewed, so
every sleeve decides once in four weeks. A single portfolio that decides every
fourth week can be lucky or unlucky with its weeks; four in turn average that out.
Cash, the stock limit and the circuit breaker are shared by the whole portfolio.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .costs import buy_cost, sell_cost
from .decision import BUY, SELL, decide, show


@dataclass
class Lot:
    """Shares of one stock held by one sleeve.

    Prices in our tables are corrected for splits, dividends and spin-offs. `rate`
    turns them into the price quoted on the day we bought, so shares x rate x price
    is what those shares, and everything received on them since, are worth.
    """
    shares: int                  # whole shares, at the price quoted that day
    rate: float
    bought: int                  # day number
    buy_price: float
    paid: float                  # everything spent, costs included
    planned_loss: float
    money_then: float            # value of the whole portfolio when we decided to buy
    stop: float
    top: float                   # highest close since buying
    price: float                 # latest close
    score: float
    reason: str

    @property
    def value(self):
        return self.shares * self.rate * self.price


@dataclass
class Result:
    equity: pd.Series
    invested: pd.Series
    trades: pd.DataFrame
    decisions: pd.DataFrame
    pauses: list


def run(market, factors, cfg, start, end, keep_decisions=False):
    return Backtest(market, factors, cfg, start, end, keep_decisions).run()


class Backtest:
    def __init__(self, market, factors, cfg, start, end, keep_decisions=False):
        self.cfg, self.keep = cfg, keep_decisions
        self.dates = market.close.index
        self.names = list(market.close.columns)
        self.o, self.h, self.l, self.c = (x.to_numpy() for x in (market.open, market.high, market.low, market.close))
        self.value, self.to_quoted = market.traded_value.to_numpy(), market.to_quoted.to_numpy()
        self.universe = market.universe.to_numpy()
        self.atr = factors["atr"].to_numpy()
        self.scores = {f: factors[f].to_numpy() for f in cfg.factors}
        self.health = factors["health"]["health"].to_numpy()
        self.first = self.dates.searchsorted(pd.Timestamp(start))
        self.last = self.dates.searchsorted(pd.Timestamp(end), side="right") - 1
        week = self.dates.to_period("W").astype("int64")
        self.review_day = np.append(week[1:] != week[:-1], False)     # last session of each week
        self.turn = week % cfg.sleeves                                # whose turn it is that week

        self.cash = cfg.capital
        self.book = {}               # (sleeve, stock) -> Lot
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
                self.to_sell = {key: f"circuit breaker: portfolio fell {self.cfg.max_drawdown:.0%} from its peak"
                                for key in self.book}
                self.to_buy = []
            elif self.review_day[d]:
                self.review(d, self.turn[d], total, allow_buys=d > paused_until)

        for key in list(self.book):  # value what is left at the last close, costs included
            self.close_lot(key, self.last, self.book[key].price, "still open when the test ended")
        equity[-1] = self.cash
        days = self.dates[self.first:self.last + 1]
        return Result(pd.Series(equity, days), pd.Series(invested, days), pd.DataFrame(self.trades),
                      pd.DataFrame(self.log), self.pauses)

    # ---- deciding -------------------------------------------------------
    def review(self, d, sleeve, total, allow_buys):
        """Decide on every stock for one sleeve, then queue orders for the next open."""
        cfg, health = self.cfg, self.health[d]
        mine = {n for s, n in self.book if s == sleeve}
        buys, score_of = [], {}
        for n in sorted(set(np.flatnonzero(self.universe[d])) | mine):
            row = {f: s[d, n] for f, s in self.scores.items()}
            choice = decide(row, health, n in mine, cfg)
            score_of[n] = choice.score
            if choice.action == SELL:
                self.to_sell.setdefault((sleeve, n), choice.reason)
            elif choice.action == BUY and allow_buys:
                buys.append((choice.score, n, choice.reason))
            if self.keep:
                self.log.append({"date": self.dates[d], "sleeve": sleeve, "ticker": self.names[n],
                                 "action": choice.action, "score": choice.score, "health": health,
                                 "reason": choice.reason, **row})

        for n in mine:
            weight = self.stock_value(n) / total
            if weight > cfg.max_weight:
                self.to_sell.setdefault((sleeve, n), f"grew to {weight:.1%} of our money, above the "
                                                     f"{cfg.max_weight:.0%} limit for one stock")

        limit = total / cfg.sleeves
        if cfg.use_health and not health >= cfg.health_half:
            limit /= 2
            self.trim_to(limit, sleeve, score_of, health)
        staying = self.staying(sleeve)
        room = limit - sum(self.book[k].value for k in staying)
        slots = cfg.max_positions - len(staying)
        for score, n, reason in sorted(buys, reverse=True):
            if slots == 0 or room < 0.01 * total / cfg.sleeves:
                break
            rupees, planned_loss = self.size_order(d, n, total, room)
            if rupees > 0:
                self.to_buy.append((sleeve, n, rupees, planned_loss / rupees, total, score, reason))
                room -= rupees
                slots -= 1

    def staying(self, sleeve):
        return [k for k in self.book if k[0] == sleeve and k not in self.to_sell]

    def stock_value(self, n):
        return sum(lot.value for (_, name), lot in self.book.items() if name == n)

    def trim_to(self, limit, sleeve, score_of, health):
        """In an unhealthy market, sell this sleeve's weakest stocks until it is under the limit."""
        keep = self.staying(sleeve)
        held = sum(self.book[k].value for k in keep)
        for k in sorted(keep, key=lambda k: score_of[k[1]]):
            if held <= limit * 1.02:     # small tolerance, so price drift does not cause trades
                break
            held -= self.book[k].value
            self.to_sell[k] = f"market health fell to {show(health, self.cfg.health_half)}, cutting this sleeve to half, weakest first"

    def size_order(self, d, n, total, room):
        """Rupees to spend on one lot: the smallest of five limits."""
        cfg, share = self.cfg, total / self.cfg.sleeves
        stop_distance = cfg.stop_atr * self.atr[d, n] / self.c[d, n]      # as a fraction of the price
        if not stop_distance > 0:
            return 0, 0
        rupees = min(cfg.risk_per_stock * share / stop_distance,          # hitting the stop costs 1%
                     cfg.max_weight * share,
                     cfg.max_weight * total - self.stock_value(n),        # what other sleeves already hold
                     cfg.max_volume_share * self.value[d, n],
                     room)
        return max(rupees, 0), rupees * stop_distance

    # ---- trading --------------------------------------------------------
    def sell_at_open(self, d):
        for key in list(self.to_sell):
            if key not in self.book:
                del self.to_sell[key]
            elif self.can_sell(d, key[1]):
                self.close_lot(key, d, self.o[d, key[1]], self.to_sell.pop(key))

    def buy_at_open(self, d):
        """All orders go in before the open, so an order that cannot fill still ties up its money that morning."""
        cfg, free = self.cfg, self.cash
        for sleeve, n, rupees, loss_rate, total, score, reason in self.to_buy:
            if not self.has_price(d, n):
                continue
            price, rate = self.o[d, n] * (1 + cfg.slippage), self.to_quoted[d, n]
            quoted = price * rate                                     # what one share cost on that day
            shares = int(min(rupees, free * 0.997) / quoted + 1e-9)      # keep a little for costs
            if shares < 1:
                continue
            paid = shares * quoted + buy_cost(shares * quoted, cfg)
            free -= paid
            if not self.can_buy(d, n):
                continue
            self.cash -= paid
            self.book[sleeve, n] = Lot(shares, rate, d, quoted, paid, shares * quoted * loss_rate, total,
                                       price - cfg.stop_atr * self.atr[d - 1, n], price, price, score, reason)
        self.to_buy = []

    def check_stops(self, d):
        for key, lot in list(self.book.items()):
            n = key[1]
            if self.can_sell(d, n) and self.l[d, n] <= lot.stop:
                self.close_lot(key, d, min(self.o[d, n], lot.stop), "stop hit")   # a gap down fills at the open
                self.to_sell.pop(key, None)

    def close_lot(self, key, d, price, why):
        lot, cfg = self.book.pop(key), self.cfg
        price *= (1 - cfg.slippage) * lot.rate       # per share bought, with later splits and dividends counted in
        got = lot.shares * price - sell_cost(lot.shares * price, cfg)
        self.cash += got
        self.trades.append({
            "ticker": self.names[key[1]], "sleeve": int(key[0]), "bought": self.dates[lot.bought], "sold": self.dates[d],
            "days": d - lot.bought, "shares": lot.shares, "buy_price": lot.buy_price, "sell_price": price,
            "spent": lot.paid, "profit": got - lot.paid, "return": got / lot.paid - 1,
            "planned_loss": lot.planned_loss, "money_then": lot.money_then, "score": lot.score,
            "why_bought": lot.reason, "why_sold": why})

    def mark_to_market(self, d):
        for (_, n), lot in self.book.items():
            if self.c[d, n] == self.c[d, n]:         # skip days without a price
                lot.price = self.c[d, n]
                lot.top = max(lot.top, lot.price)
                if self.cfg.trailing:
                    lot.stop = np.fmax(lot.stop, lot.top - self.cfg.stop_atr * self.atr[d, n])
        return sum(lot.value for lot in self.book.values())

    # A stock at its circuit limit can show one price all day. Locked up, nobody sells
    # to us. Locked down, nobody buys from us. We only have daily prices, so whether an
    # order filled is judged from the whole day. It never decides which orders we send.
    def can_buy(self, d, n):
        return self.has_price(d, n) and (self.h[d, n] > self.l[d, n] or self.c[d, n] < self.c[d - 1, n])

    def can_sell(self, d, n):
        return self.has_price(d, n) and (self.h[d, n] > self.l[d, n] or self.c[d, n] > self.c[d - 1, n])

    def has_price(self, d, n):
        return self.o[d, n] == self.o[d, n]
