"""Every big fall, the worst days and every newly listed stock, found by a rule and not picked by hand."""
import numpy as np
import pandas as pd

FALL = 0.10          # what counts as a big fall of the average stock
DAYS = 12            # how many of the worst days to show


def average_stock(market, start, end):
    """Daily return of all 200 stocks together, each counting the same."""
    r = market.close.pct_change(fill_method=None).where(market.universe.shift(1, fill_value=False))
    return r.mean(axis=1).loc[start:end]


def falls(daily):
    """Each time the average stock fell 10% or more from a peak: the peak, the bottom and the day it was made good."""
    level, out = (1 + daily.fillna(0)).cumprod(), []
    top_day = low_day = level.index[0]
    for day, v in level.items():
        if v >= level[top_day]:
            if level[low_day] / level[top_day] - 1 <= -FALL:
                out.append((top_day, low_day, day))
            top_day = low_day = day
        elif v < level[low_day]:
            low_day = day
    if level[low_day] / level[top_day] - 1 <= -FALL:
        out.append((top_day, low_day, None))
    return [{"top": a, "bottom": b, "over": c, "average": float(level[b] / level[a] - 1)} for a, b, c in out]


def change(curve, a, b):
    """How a portfolio did between two days. None if it did not exist yet."""
    before, after = curve.loc[:a], curve.loc[:b]
    moved = float(after.iloc[-1] / before.iloc[-1] - 1) if len(before) and len(after) else np.nan
    return moved if np.isfinite(moved) else None


def told(names, a, b):
    """What the news said about these days, from data/events.csv."""
    return "; ".join(e.what for e in names.itertuples() if e.first <= b and e.last >= a)


def table_of_falls(daily, health, curves, names):
    rows = []
    for f in falls(daily):
        curve = next((c for c in curves if c.index[0] <= f["bottom"] <= c.index[-1]), None)
        rows.append({"top": day(f["top"]), "bottom": day(f["bottom"]), "over": f["over"] and day(f["over"]), "average": f["average"],
                     "health": float(health.loc[f["top"]:f["bottom"]].min()), "what": told(names, f["top"], f["bottom"]),
                     **{k: None if curve is None or k not in curve else change(curve[k], f["top"], f["bottom"]) for k in ("paanch", "nifty_fund")}})
    return rows


def worst_days(daily, health, curves, names):
    rows = []
    for d in daily.nsmallest(DAYS).index:
        curve = next((c.paanch for c in curves if c.index[0] < d <= c.index[-1]), None)
        rows.append({"day": day(d), "average": float(daily[d]), "paanch": None if curve is None else float(curve.pct_change()[d]),
                     "health": float(health.shift(1)[d]), "what": told(names, d, d)})
    return rows


def newcomers(first_price, market, trades, start):
    """Every stock whose first price came after our data began and that later made the top 200."""
    rows = []
    for name, listed in first_price[first_price >= start].sort_values(ascending=False).items():
        if name in market.universe and market.universe[name].any():
            t = trades[trades.ticker == name]
            rows.append([name, day(listed), day(market.universe.index[market.universe[name]][0]), len(t),
                         None if t.empty else float(t.profit.sum() / t.spent.sum()), None if t.empty else t.bought.min()])
    return rows


def day(d):
    return str(pd.Timestamp(d).date())


def build(home, cfg, market, scores, end):
    curves = [pd.read_csv(home / "results" / f"{n}_equity.csv", index_col=0, parse_dates=True) for n in ("dev", "locked") if (home / "results" / f"{n}_equity.csv").exists()]
    trades = pd.concat([pd.read_csv(home / "results" / f"{n}_trades.csv") for n in ("dev", "locked") if (home / "results" / f"{n}_trades.csv").exists()])
    names = pd.read_csv(home / "data" / "events.csv", parse_dates=["first", "last"])
    daily, health = average_stock(market, cfg.dev_start, end), scores["health"]["health"]
    prices = pd.read_parquet(home / "data" / "prices.parquet", columns=["date", "ticker"])
    new = newcomers(prices.groupby("ticker").date.min(), market, trades, prices.date.min() + pd.Timedelta(days=150))
    fresh = trades[trades.ticker.isin([r[0] for r in new])]
    rest = trades[~trades.ticker.isin([r[0] for r in new])]
    return {"falls": table_of_falls(daily, health, curves, names), "days": worst_days(daily, health, curves, names), "new": new,
            "new_lots": [len(fresh), float((fresh.profit > 0).mean()), float(fresh["return"].mean())],
            "old_lots": [len(rest), float((rest.profit > 0).mean()), float(rest["return"].mean())]}
