"""Load prices, clean them, and pick the tradable universe for each day."""
import pathlib
from dataclasses import dataclass

import numpy as np
import pandas as pd

FIELDS = ["open", "high", "low", "close", "volume"]
PRICES = ["open", "high", "low", "close"]
INDEX_NAMES = ["^NSEI", "NIFTYBEES"]
DATA = pathlib.Path(__file__).parents[1] / "data"
ACTIONS, SPLITS = DATA / "corporate_actions.csv", DATA / "splits.csv"
BIG_GAP = 0.25


@dataclass
class Market:
    """Date x ticker tables that share one index and one set of columns."""
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    close: pd.DataFrame
    volume: pd.DataFrame
    rupees: pd.DataFrame         # money traded that day, before any price correction
    universe: pd.DataFrame       # True where the stock may be traded that day
    traded_value: pd.DataFrame   # median daily rupees traded
    to_quoted: pd.DataFrame      # corrected price x this = the price quoted on the exchange that day
    index_fund: pd.Series | None
    log: dict


def load(path, cfg):
    splits = pd.read_csv(SPLITS, parse_dates=["date"]) if SPLITS.exists() else None
    return build(pd.read_parquet(path), cfg, pd.read_csv(ACTIONS, parse_dates=["date"]), splits)


def build(long, cfg, actions=None, splits=None):
    """Turn a long table (date, ticker, open, high, low, close, volume) into a Market.

    If the table has adj_close, prices are also corrected for dividends.
    """
    long = long.assign(ticker=long["ticker"].astype(str))
    if actions is not None:
        long = drop_bad_prices(long, actions)
    t = {f: long.pivot(index="date", columns="ticker", values=f).astype("float64") for f in FIELDS}

    # Money traded is measured on uncorrected prices. Corrections rescale the past,
    # so a dividend or demerger next year would change which stocks were large today.
    t["rupees"] = t["close"] * t["volume"].replace(0, np.nan)
    t["quoted"] = t["close"] * undo_splits(t["close"], splits, actions)
    if "adj_close" in long:
        dividends = long.pivot(index="date", columns="ticker", values="adj_close").astype("float64") / t["close"]
        for f in PRICES:
            t[f] = t[f] * dividends

    fund = t["close"]["NIFTYBEES"] if "NIFTYBEES" in t["close"] else None
    t = {k: v.drop(columns=INDEX_NAMES, errors="ignore") for k, v in t.items()}
    t, dropped = drop_fake_sessions(t)

    value = t["rupees"].rolling(cfg.liquidity_days, min_periods=int(cfg.liquidity_days * 0.8)).median()
    has_history = t["close"].notna().rolling(cfg.year + 1).sum() >= cfg.year * 0.97
    rank = value.where(has_history & t["close"].notna()).rank(axis=1, ascending=False)
    universe = rank <= cfg.universe_size

    keep = universe.any()
    keep = keep[keep].index      # stocks that never qualify are dead weight
    t = {k: v[keep] for k, v in t.items()}
    t, corrected = apply_corporate_actions(t, actions)
    to_quoted = t.pop("quoted") / t["close"]
    fund = smooth_fund(fund, t["close"].index) if fund is not None else None
    return Market(**t, universe=universe[keep], traded_value=value[keep], to_quoted=to_quoted, index_fund=fund,
                  log={"dropped_sessions": dropped, "corrected": corrected,
                       "unexplained_gaps": unexplained_gaps(t, universe[keep], actions)})


def drop_bad_prices(long, actions):
    bad = actions.loc[actions.kind == "bad price", ["date", "ticker"]].assign(bad=True)
    marked = long.merge(bad, on=["date", "ticker"], how="left")
    return marked[marked.bad.isna()].drop(columns="bad")


def undo_splits(close, splits, actions):
    """What to multiply Yahoo's close by to get the price people really paid that day.

    Yahoo divides old prices by every later split. That is right for returns, but
    we can only buy whole shares, and how many we can afford depends on the real
    price. Without this, a split next year would change what we buy today.
    """
    factor = pd.DataFrame(1.0, close.index, close.columns)
    if splits is not None:
        for s in splits.itertuples():
            factor.loc[factor.index < s.date, factor.columns == s.ticker] *= s.ratio
        if actions is not None:
            for a in actions[actions.kind == "missing split"].itertuples():      # Yahoo adjusted for it but does not list it
                factor.loc[factor.index < a.date, factor.columns == a.ticker] *= a.ratio
            for a in actions[actions.kind == "wrong date"].itertuples():         # Yahoo left the prices before this date alone
                factor.loc[factor.index < a.date, factor.columns == a.ticker] /= a.ratio
    return factor


def smooth_fund(fund, days):
    """The NIFTY fund's price data has an unadjusted split in December 2019. A fund of 50 large
    companies cannot move 25% in a day, so such a move is treated as no move."""
    r = fund.reindex(days).ffill().pct_change()
    r[r.abs() > BIG_GAP] = 0
    return (1 + r.fillna(0)).cumprod()


def drop_fake_sessions(t):
    """Yahoo fills some holidays with copies of the last price. Remove those days."""
    flat = (t["high"] == t["low"]) & (t["open"] == t["close"]) & (t["volume"] == 0)
    share = flat.sum(axis=1) / t["close"].notna().sum(axis=1)
    fake = share.index[share > 0.9]
    return {k: v.drop(index=fake) for k, v in t.items()}, [str(d.date()) for d in fake]


def apply_corporate_actions(t, actions):
    """Rescale prices before each event listed in data/corporate_actions.csv.

    With a known ratio we divide by it exactly, so the real move that day survives.
    For a demerger the value of the new company is not in our data, so we assume
    shareholders neither gained nor lost overnight. A gap that is not in the
    list is treated as a real gain or loss.
    """
    corrected = []
    if actions is None:
        return t, corrected
    t = {k: v.copy() for k, v in t.items()}
    previous = t["close"].ffill().shift(1)
    for a in actions.itertuples():
        if a.kind in ("real", "bad price", "missing split") or a.ticker not in t["close"] or a.date not in t["close"].index:
            continue
        gap = t["open"].at[a.date, a.ticker] / previous.at[a.date, a.ticker]
        scale = 1 / a.ratio if a.ratio == a.ratio else gap
        for f in PRICES:
            t[f].loc[t[f].index < a.date, a.ticker] *= scale
        corrected.append({"date": str(a.date.date()), "ticker": a.ticker, "kind": a.kind, "gap": round(float(gap - 1), 3)})
    return t, corrected


def unexplained_gaps(t, universe, actions):
    """Overnight jumps above 25% that are not in our list and could still affect a decision.

    A jump matters if the stock was in the top 200 from a month before it to
    about a year after it, because the factors look back one year. This should
    be empty. If it is not, find out what happened and add a line to the list.
    """
    listed = set() if actions is None else set(zip(actions.date, actions.ticker))
    gap = t["open"] / t["close"].ffill().shift(1) - 1
    left = gap.where(gap.abs() > BIG_GAP).stack().dropna()
    return [{"date": str(d.date()), "ticker": n, "gap": round(float(g), 3)} for (d, n), g in left.items()
            if (d, n) not in listed
            and universe.loc[d - pd.Timedelta(days=30):d + pd.Timedelta(days=400), n].any()]
