"""The most important property: tomorrow's prices must not change today's answer."""
from dataclasses import replace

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


def test_later_splits_and_dividends_do_not_change_how_many_shares_we_buy(long, cfg):
    """Download the same past twice: once today, and once after splits, dividends and
    a spin-off have rewritten every old price. Each order must be the same, share for share."""
    days = pd.DatetimeIndex(sorted(long.date.unique()))
    start, day = days[600], days[900]
    past = long[long.date <= day].assign(adj_close=lambda x: x.close)
    number = past.ticker.str[-3:].astype(int)
    ratio = number.map(lambda n: (1, 2, 5, 10)[n % 4]).astype(float)
    dividend = number.map(lambda n: 1 - 0.07 * (n % 5))
    later = past.copy()
    for f in ("open", "high", "low", "close"):
        later[f] /= ratio
    later["volume"] *= ratio
    later["adj_close"] = later.close * dividend
    splits = pd.DataFrame({"date": days[-1], "ticker": past.ticker, "ratio": ratio}).drop_duplicates("ticker")

    def trades(table, splits):
        m = data.build(table, cfg, None, splits)
        return engine.run(m, factors.compute_all(m, cfg), cfg, start, day).trades

    before, after = trades(past, None), trades(later, splits)
    assert len(before) > 50 and (ratio > 1).any()
    pd.testing.assert_frame_equal(before, after)


def test_a_later_split_does_not_change_who_was_large_today(long, market, cfg):
    """The made-up market has a split near its end. It must not reach back into the universe."""
    assert any(g["ticker"] == "FAKE007" for g in market.log["corrected"])
    day = market.close.index[800]
    past = data.build(long[long.date <= day], cfg)
    now = set(market.universe.columns[market.universe.loc[day]])
    then = set(past.universe.columns[past.universe.loc[day]])
    assert now == then


def test_the_rest_of_the_day_does_not_change_orders_placed_at_the_open(market, scores, cfg):
    """Change tomorrow's high, low, close and volume. What we buy at tomorrow's open must stay the same."""
    days = market.close.index
    checked = 0
    review_day = engine.Backtest(market, scores, cfg, days[0], days[-1]).review_day
    for d in [d for d in range(700, 1000) if review_day[d - 1]][::2]:
        rest = {f: getattr(market, f).copy() for f in ("high", "low", "close", "volume", "rupees")}
        for f, change in (("high", 1.2), ("low", 0.97), ("close", 1.1), ("volume", 9), ("rupees", 9)):
            rest[f].iloc[d] *= change
        a = engine.Backtest(market, scores, cfg, days[600], days[d])
        b = engine.Backtest(replace(market, **rest), scores, cfg, days[600], days[d])
        bought = [{(t["ticker"], t["sleeve"], t["shares"], t["buy_price"]) for t in x.run().trades.to_dict("records")
                   if t["bought"] == days[d]} for x in (a, b)]
        assert bought[0] == bought[1]
        checked += len(bought[0])
    assert checked > 20


def test_an_order_that_cannot_fill_does_not_pass_its_money_to_the_next_one(market, scores, cfg):
    """Two orders, money for one. Whether the first stock trades below its open later in the day must not
    change what the second order gets at the open. Found by an outside review (Change 8 in PLAN.md)."""
    d, bought = 900, []
    for low in (1.0, 0.97):                      # stuck at its upper limit all day, or trading lower later
        tables = {f: getattr(market, f).copy() for f in ("open", "high", "low", "close")}
        price = tables["close"].iloc[d - 1, 0] * 1.05
        for f in tables:
            tables[f].iloc[d, 0] = price * (low if f == "low" else 1)
        bt = engine.Backtest(replace(market, **tables), scores, cfg, market.close.index[600], market.close.index[d])
        bt.cash = 20_000
        bt.to_buy = [(0, n, 19_000, 0.1, 1e6, 80, "") for n in (0, 1)]
        bt.buy_at_open(d)
        bought.append({n: lot.shares for (_, n), lot in bt.book.items()})
    assert 0 not in bought[0] and bought[1][0] > 0          # the first order fills only if somebody sold
    assert bought[0].get(1) == bought[1].get(1)
