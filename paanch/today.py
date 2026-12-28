"""This week's answers: fetch the newest prices and apply the same frozen rules to them.

This is separate from the backtest. It writes data/now.parquet (not in git) and site/today.js, and never
touches data/prices.parquet or results/. Nothing here can change a rule.
"""
import datetime as dt
import json

import pandas as pd

from . import data, factors
from .decision import decide

HISTORY = "2022-06-01"       # market health compares with its last 756 days, and those need a year before them
CLOSE = dt.time(16, 0)       # NSE closes at 15:30. Before this, today's bar is not finished


def last_finished_week(days, now):
    """The last session of the newest week that is over. Friday evening counts, Wednesday does not."""
    days = days[days <= pd.Timestamp(now.date())]
    if len(days) and days[-1].date() == now.date() and now.time() < CLOSE:
        days = days[:-1]
    this_week = pd.Timestamp(now.date()).to_period("W")
    over = now.weekday() > 4 or (now.weekday() == 4 and now.time() >= CLOSE)
    return days[-1] if over else days[days.to_period("W") < this_week][-1]


def answers(market, scores, cfg, day):
    """One row for every stock in the universe that day, best score first."""
    health = scores["health"].loc[day]
    rows = []
    for name in market.close.columns[market.universe.loc[day]]:
        s = {f: float(scores[f].at[day, name]) for f in cfg.factors}
        new, owned = (decide(s, health["health"], held, cfg) for held in (False, True))
        rows.append({"t": name, "s": [None if v != v else round(v, 2) for v in s.values()],
                     "score": None if new.score != new.score else round(new.score, 2),
                     "new": new.action, "owned": owned.action, "why": new.reason, "why_owned": owned.reason})
    rows.sort(key=lambda r: -(r["score"] if r["score"] is not None else -1))
    return {"day": str(day.date()), "factors": list(cfg.factors), "stocks": rows,
            "health": {k: round(float(v), 1) for k, v in health.items()}}


def since(market, scores, cfg, start, day, nifty):
    """What the BUYs of the last tested week did afterwards, in weeks the backtest never saw.

    From the next morning's open to the close of `day`, every stock counted equally, before costs.
    """
    then = answers(market, scores, cfg, start)["stocks"]
    days = market.close.index
    first = days[days > start][0]
    gain = market.close.loc[day] / market.open.loc[first] - 1
    buys = gain[[r["t"] for r in then if r["new"] == "BUY"]].dropna()
    return {"start": str(start.date()), "end": str(day.date()), "buys": len(buys), "up": int((buys > 0).sum()),
            "paanch": round(float(buys.mean()), 5), "all": round(float(gain[[r["t"] for r in then]].mean()), 5),
            "nifty": round(float(nifty.close[day] / nifty.open[first] - 1), 5)}


def fetch(home, now):
    from fetch_data import INDICES, in_batches
    names = (home / "data" / "tickers.txt").read_text().split()
    p, missing = in_batches([n + ".NS" for n in names] + INDICES, start=HISTORY, end=str(now.date() + dt.timedelta(days=1)))
    p["date"] = pd.to_datetime(p["date"]).dt.tz_localize(None).dt.normalize()
    p["volume"] = p["volume"].astype("float64")
    p.drop_duplicates(["ticker", "date"]).sort_values(["ticker", "date"]).to_parquet(home / "data" / "now.parquet", index=False)
    print("fetched", p.ticker.nunique(), "stocks up to", p.date.max().date(), "| no answer for", len(missing))


def write(home, cfg, now=None, refresh=True):
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)
    if refresh:
        fetch(home, now)
    market = data.load(home / "data" / "now.parquet", cfg)
    for g in market.log["unexplained_gaps"]:
        print(f"WARNING: {g['ticker']} jumped {g['gap']:+.0%} overnight on {g['date']}. Check it before you trust its score.")
    day = last_finished_week(market.close.index, now)
    scores = factors.compute_all(market, cfg)
    out = answers(market, scores, cfg, day)
    start = pd.Timestamp(cfg.locked_end)
    if day > start:
        prices = pd.read_parquet(home / "data" / "now.parquet")
        out["since"] = since(market, scores, cfg, start, day, prices[prices.ticker == "^NSEI"].set_index("date"))
    (home / "site" / "today.js").write_text("window.TODAY = " + json.dumps(out, separators=(",", ":")) + ";\n", encoding="utf-8")
    buys = [r["t"] for r in out["stocks"] if r["new"] == "BUY"]
    print(f"{out['day']}: market health {out['health']['health']:.0f}, {len(buys)} to buy: {', '.join(buys)}")
    if "since" in out:
        print("Since the test ended:", out["since"])
    return out
