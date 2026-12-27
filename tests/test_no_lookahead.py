"""The most important property: tomorrow's prices must not change today's answer."""
import pandas as pd

from paanch import data, engine, factors


def test_factors_do_not_change_when_the_future_is_deleted(long, market, scores, cfg):
    day = market.close.index[800]
    past = data.build(long[long.date <= day], cfg)
    # A later split rescales old prices, so compare the daily range as a share of the price.
    full_scores = scores | {"atr": scores["atr"] / market.close}
    past_scores = factors.compute_all(past, cfg)
    past_scores["atr"] /= past.close
    for name, table in past_scores.items():
        full = full_scores[name].loc[day].dropna()
        not_tradable_yet = full.index.difference(table.columns)     # joins the top 200 only later
        assert not market.universe.loc[:day, market.close.columns.intersection(not_tradable_yet)].any(axis=None)
        full = full.drop(not_tradable_yet)
        cut = table.loc[day].reindex(full.index)
        pd.testing.assert_series_equal(cut, full, check_names=False, obj=name)


def test_trades_do_not_change_when_the_future_is_deleted(long, market, scores, cfg):
    start, day = market.close.index[600], market.close.index[900]
    full = engine.run(market, scores, cfg, start, market.close.index[-1]).trades
    past_market = data.build(long[long.date <= day], cfg)
    past = engine.run(past_market, factors.compute_all(past_market, cfg), cfg, start, day).trades
    closed = full[full.sold < day].sort_values(["sleeve", "ticker", "bought"]).reset_index(drop=True)
    again = past[past.sold < day].sort_values(["sleeve", "ticker", "bought"]).reset_index(drop=True)
    assert len(closed) > 20
    pd.testing.assert_frame_equal(closed, again)


def test_a_later_split_does_not_change_who_was_large_today(long, market, cfg):
    """The made-up market has a split near its end. It must not reach back into the universe."""
    assert any(g["ticker"] == "FAKE007" for g in market.log["repaired_gaps"])
    day = market.close.index[800]
    past = data.build(long[long.date <= day], cfg)
    now = set(market.universe.columns[market.universe.loc[day]])
    then = set(past.universe.columns[past.universe.loc[day]])
    assert now == then
