"""Prove that the past does not depend on the future.

Cut off all prices after a date, build everything again, and run to that date.
If the full data gives any other trade or a single rupee more, something in the
system has been peeking.
"""
import pandas as pd

from . import data, engine, factors

SAME = ["ticker", "sleeve", "bought", "sold", "shares", "why_sold"]


def compare(long, cfg, actions, splits, cuts):
    """cuts: list of (start, last day kept). Returns one row for each."""
    def build(table):
        market = data.build(table, cfg, actions, splits)
        return market, factors.compute_all(market, cfg)

    full, rows = build(long), []
    for start, cut in cuts:
        with_future = engine.run(*full, cfg, start, cut)
        without = engine.run(*build(long[long.date <= cut]), cfg, start, cut)
        a, b = (r.trades[SAME].sort_values(SAME[:3]).reset_index(drop=True) for r in (with_future, without))
        rows.append({"from": start, "future deleted after": cut, "trades": len(a), "same trades": a.equals(b),
                     "largest difference in rupees": round(float((with_future.equity - without.equity).abs().max()), 2)})
    return pd.DataFrame(rows)
