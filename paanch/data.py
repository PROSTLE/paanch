"""Load prices, clean them, and pick the tradable universe for each day."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

FIELDS = ["open", "high", "low", "close", "volume"]
INDEX_NAMES = ["^NSEI", "NIFTYBEES"]
IMPOSSIBLE_GAP = 0.25


@dataclass
class Market:
    """Date x ticker tables that share one index and one set of columns."""
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    close: pd.DataFrame
    volume: pd.DataFrame
    universe: pd.DataFrame       # True where the stock may be traded that day
    traded_value: pd.DataFrame   # median daily rupees traded
    index_fund: pd.Series | None
    log: dict


def load(path, cfg):
    return build(pd.read_parquet(path), cfg)


def build(long, cfg):
    """Turn a long table (date, ticker, open, high, low, close, volume) into a Market."""
    long = long.assign(ticker=long["ticker"].astype(str))
    fund = long[long.ticker == "NIFTYBEES"].set_index("date")["close"]
    long = long[~long.ticker.isin(INDEX_NAMES)]

    tables = {f: long.pivot(index="date", columns="ticker", values=f).astype("float64") for f in FIELDS}
    tables, dropped = drop_fake_sessions(tables)

    # Rupees traded must be measured before prices are repaired. Repairing rescales
    # the past, so a demerger next year would change which stocks were large today.
    rupees = tables["close"] * tables["volume"].replace(0, np.nan)
    value = rupees.rolling(cfg.liquidity_days, min_periods=int(cfg.liquidity_days * 0.8)).median()
    tables, repaired = remove_impossible_gaps(tables)

    has_history = tables["close"].notna().rolling(cfg.year + 1).sum() >= cfg.year * 0.97
    trades_today = tables["close"].notna()
    rank = value.where(has_history & trades_today).rank(axis=1, ascending=False)
    universe = rank <= cfg.universe_size

    keep = universe.any()
    keep = keep[keep].index      # stocks that never qualify are dead weight
    fund = smooth_fund(fund, tables["close"].index) if len(fund) else None
    return Market(**{f: tables[f][keep] for f in FIELDS}, universe=universe[keep],
                  traded_value=value[keep], index_fund=fund,
                  log={"dropped_sessions": dropped, "repaired_gaps": repaired})


def smooth_fund(fund, days):
    """The NIFTY fund's price data has an unadjusted split. Apply the same 25% rule to it."""
    r = fund.reindex(days).ffill().pct_change()
    r[r.abs() > IMPOSSIBLE_GAP] = 0
    return (1 + r.fillna(0)).cumprod()


def drop_fake_sessions(t):
    """Yahoo fills some holidays with copies of the last price. Remove those days."""
    flat = (t["high"] == t["low"]) & (t["open"] == t["close"]) & (t["volume"] == 0)
    share = flat.sum(axis=1) / t["close"].notna().sum(axis=1)
    fake = share.index[share > 0.9]
    return {k: v.drop(index=fake) for k, v in t.items()}, [str(d.date()) for d in fake]


def remove_impossible_gaps(t):
    """Scale out overnight jumps above 25%.

    Among large stocks in this data, crashes open about 10% down at most, even
    in March 2020. Bigger overnight jumps are nearly always demergers, bonuses
    or glitches. We rescale all earlier prices so the jump becomes zero. This
    removes false gains as well as false losses.
    """
    prev = t["close"].ffill().shift(1)
    gap = t["open"] / prev - 1
    hits = gap.where(gap.abs() > IMPOSSIBLE_GAP).stack().dropna()
    t = {k: v.copy() for k, v in t.items()}
    repaired = []
    for (day, name), size in hits.items():
        first_price = t["open"].at[day, name]
        if abs(t["close"].at[day, name] / first_price - 1) > IMPOSSIBLE_GAP:
            first_price = t["close"].at[day, name]     # the open itself is wrong
        ratio = first_price / prev.at[day, name]
        before = t["close"].index < day
        for f in ("open", "high", "low", "close"):
            t[f].loc[before, name] *= ratio
        repaired.append({"date": str(day.date()), "ticker": name, "gap": round(float(size), 3)})
    return t, repaired
