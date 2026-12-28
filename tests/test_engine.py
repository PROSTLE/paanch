from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from paanch import engine, evaluate, experiments
from paanch.costs import buy_cost, sell_cost


@pytest.fixture(scope="module")
def result(market, scores, cfg):
    days = market.close.index
    return engine.run(market, scores, cfg, days[600], days[-1], keep_decisions=True)


def test_costs_match_a_hand_calculation(cfg):
    # Rs 1,00,000: STT 100, exchange 3.07, SEBI 0.10, stamp 15, GST 18% of the fees
    assert buy_cost(100_000, cfg) == pytest.approx(100 + 15 + 3.17 * 1.18)
    assert sell_cost(100_000, cfg) == pytest.approx(100 + (3.17 + 20) * 1.18)


def test_money_adds_up(result, cfg):
    assert result.equity.iloc[-1] == pytest.approx(cfg.capital + result.trades.profit.sum())


def test_never_borrows(result):
    assert result.invested.max() <= 1.0


def test_buys_happen_the_day_after_a_buy_decision(result, market):
    days = market.close.index
    decided = result.decisions[result.decisions.action == "BUY"]
    assert len(result.trades) > 50
    allowed = set(zip(decided.sleeve, decided.ticker, decided.date))
    for t in result.trades.itertuples():
        assert (t.sleeve, t.ticker, days[days.get_loc(t.bought) - 1]) in allowed


def test_buy_price_is_the_open_plus_slippage(result, market, cfg):
    t = result.trades.iloc[0]
    quoted = market.open.at[t.bought, t.ticker] * market.to_quoted.at[t.bought, t.ticker]
    assert t.buy_price == pytest.approx(quoted * (1 + cfg.slippage))


def test_planned_loss_stays_inside_the_limit(result, cfg):
    t = result.trades
    assert (t.planned_loss <= cfg.risk_per_stock * t.money_then / cfg.sleeves * 1.001).all()


def test_the_loss_at_the_stop_matches_the_plan(result, market, scores, cfg):
    """Work the risk out again from the shares really bought and the distance to the stop.
    Orders are sized from the evening's close, so only a cheaper open may push it above 1%."""
    days = market.close.index
    for t in result.trades.itertuples():
        before = days[days.get_loc(t.bought) - 1]
        distance = cfg.stop_atr * scores["atr"].at[before, t.ticker] * market.to_quoted.at[t.bought, t.ticker]
        cheaper = max(1, market.close.at[before, t.ticker] / market.open.at[t.bought, t.ticker])
        assert t.shares * distance <= cfg.risk_per_stock * t.money_then / cfg.sleeves * cheaper * 1.001


def test_reasons_never_contradict_themselves(result):
    """49.75 used to be written as "score fell to 50, below 50"."""
    for limit in (50, 75, 25):
        assert not result.decisions.reason.str.contains(f" {limit}, below {limit}| {limit} is below {limit}").any()


def test_one_stock_stays_near_its_limit_across_all_sleeves(market, scores, cfg):
    """A stock may drift above 8% between reviews, but never by much."""
    days = market.close.index
    bt = engine.Backtest(market, scores, cfg, days[600], days[-1])
    seen, mark = [], bt.mark_to_market

    def watch(d):
        held = mark(d)
        if held:
            seen.append(max(bt.stock_value(n) for _, n in bt.book) / (bt.cash + held))
        return held

    bt.mark_to_market = watch
    bt.run()
    assert max(seen) < cfg.max_weight * 1.35


def test_each_week_only_one_sleeve_decides(result):
    assert (result.decisions.groupby("date").sleeve.nunique() == 1).all()
    assert set(result.decisions.sleeve) == {0, 1, 2, 3}


def one_stock_market(market, prices):
    """Copy the market but force a price path onto one stock."""
    m = replace_tables(market)
    for field, path in prices.items():
        getattr(m, field).iloc[-len(path):, 0] = path
    return m


def replace_tables(market):
    return replace(market, **{f: getattr(market, f).copy() for f in ("open", "high", "low", "close", "volume")})


def give_lot(bt, d, stop, shares=10):
    price = bt.o[d, 0]
    bt.book[0, 0] = engine.Lot(shares, 1.0, d, price, shares * price, 0, 1e6, stop, price, price, 80, "")


def test_gap_below_the_stop_fills_at_the_open(market, scores, cfg):
    m = one_stock_market(market, {"open": [100, 70], "high": [101, 72], "low": [99, 65], "close": [100, 68]})
    bt = engine.Backtest(m, scores, cfg, m.close.index[-5], m.close.index[-1])
    give_lot(bt, len(m.close) - 2, stop=90)
    bt.check_stops(len(m.close) - 1)
    assert bt.trades[0]["sell_price"] == pytest.approx(70 * (1 - cfg.slippage))


def test_cannot_sell_when_locked_at_the_circuit_limit(market, scores, cfg):
    m = one_stock_market(market, {"open": [100, 80], "high": [101, 80], "low": [99, 80], "close": [100, 80]})
    bt = engine.Backtest(m, scores, cfg, m.close.index[-5], m.close.index[-1])
    give_lot(bt, len(m.close) - 2, stop=90)
    bt.check_stops(len(m.close) - 1)
    assert (0, 0) in bt.book


def test_circuit_limits_block_only_the_impossible_side(market, scores, cfg):
    d = len(market.close) - 1
    for price, buy, sell in ((80, True, False), (120, False, True)):
        m = one_stock_market(market, {"open": [100, price], "high": [101, price], "low": [99, price], "close": [100, price]})
        bt = engine.Backtest(m, scores, cfg, m.close.index[-5], m.close.index[-1])
        assert (bt.can_buy(d, 0), bt.can_sell(d, 0)) == (buy, sell)


def test_with_the_same_trades_more_slippage_always_costs_more(result, cfg):
    profit = list(experiments.same_trades_other_costs(result, cfg).values())
    assert profit == sorted(profit, reverse=True)
    assert experiments.same_trades_other_costs(result, cfg)["0.10%"] == pytest.approx(result.trades.profit.sum(), rel=1e-6)


def test_every_month_is_counted():
    days = pd.bdate_range("2023-01-02", "2026-11-27")
    assert len(evaluate.monthly_returns(pd.Series(1.0, days))) == 47


def test_circuit_breaker_sells_everything_and_waits(market, scores, cfg):
    m = replace_tables(market)
    crash = 850
    for f in ("open", "high", "low", "close"):
        table = getattr(m, f)
        table.iloc[crash:] *= np.linspace(1, 0.4, len(table) - crash)[:, None]
    nervous = replace(cfg, max_drawdown=0.05, stop_atr=50, use_health=False, risk_per_stock=1)
    r = engine.Backtest(m, scores, nervous, m.close.index[700], m.close.index[-1]).run()
    assert r.pauses
    pause = r.equity.index.get_loc(pd.Timestamp(r.pauses[0]))
    assert (r.invested.iloc[pause + 2: pause + 60] == 0).all()


def test_we_never_take_more_than_one_percent_of_the_trading(result, market, cfg):
    days = market.close.index
    for t in result.trades.itertuples():
        before = days[days.get_loc(t.bought) - 1]
        most = cfg.max_volume_share * market.traded_value.at[before, t.ticker]
        # sized from the evening's close, so allow for the open being a little different
        assert t.shares * market.close.at[before, t.ticker] * market.to_quoted.at[before, t.ticker] <= most * 1.15


def test_no_sleeve_holds_more_than_its_limit(result, cfg):
    t = result.trades
    for day in result.equity.index[::20]:
        held = t[(t.bought <= day) & (t.sold > day)]
        assert held.empty or held.groupby("sleeve").size().max() <= cfg.max_positions


def test_every_trade_has_two_reasons(result):
    assert (result.trades.why_bought.str.len() > 10).all() and (result.trades.why_sold.str.len() > 5).all()


def test_the_same_input_gives_the_same_result(market, scores, cfg):
    days = market.close.index
    a, b = (engine.run(market, scores, cfg, days[600], days[-1]).equity for _ in range(2))
    assert a.equals(b)
