"""Each factor on a tiny made-up market where the right answer is obvious."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from paanch import factors

DAYS = pd.bdate_range("2020-01-01", periods=420)


def toy(paths, rupees=None, universe=None):
    """A market from price paths. High and low sit on the close unless a test changes them."""
    close = pd.DataFrame(paths, DAYS)
    rupees = pd.DataFrame(1e8, DAYS, close.columns) if rupees is None else pd.DataFrame(rupees, DAYS)
    universe = pd.DataFrame(True, DAYS, close.columns) if universe is None else universe
    return SimpleNamespace(open=close, high=close, low=close, close=close, rupees=rupees, universe=universe)


def grow(rate, noise=0.0, seed=0):
    """A price that grows by `rate` a day, with some noise so that its risk is not zero."""
    steps = rate + noise * np.random.default_rng(seed).standard_normal(len(DAYS))
    return 100 * np.cumprod(1 + steps)


def test_ranks_go_up_to_100_and_never_reach_zero():
    raw = pd.DataFrame([[1.0, 2.0, 3.0, 4.0]], columns=list("ABCD"))
    assert factors.rank_in_universe(raw, raw > 0).iloc[0].tolist() == [25, 50, 75, 100]


def test_stocks_we_cannot_trade_are_not_ranked():
    raw = pd.DataFrame([[1.0, 2.0, 99.0]], columns=list("ABC"))
    ranks = factors.rank_in_universe(raw, pd.DataFrame([[True, True, False]], columns=list("ABC"))).iloc[0]
    assert ranks["B"] == 100 and np.isnan(ranks["C"])


def test_equal_stocks_share_a_rank():
    raw = pd.DataFrame([[5.0, 5.0, 1.0]], columns=list("ABC"))
    ranks = factors.rank_in_universe(raw, raw > 0).iloc[0]
    assert ranks["A"] == ranks["B"] > ranks["C"]


def test_momentum_prefers_the_stock_that_rose(cfg):
    m = toy({"UP": grow(0.001, 0.01), "DOWN": grow(-0.001, 0.01)})
    last = factors.momentum(m, cfg).iloc[-1]
    assert last["UP"] > last["DOWN"]


def test_momentum_prefers_the_calmer_of_two_equal_rises(cfg):
    calm, wild = grow(0.001, 0.005), grow(0.001, 0.03)
    wild = wild * (calm[-1] / wild[-1]) ** (np.arange(len(DAYS)) / (len(DAYS) - 1))      # both end at the same price
    last = factors.momentum(toy({"CALM": calm, "WILD": wild}), cfg).iloc[-1]
    assert last["CALM"] > last["WILD"]


def test_momentum_ignores_the_last_month(cfg):
    """EARLY rose all year and fell in the last weeks. LATE did nothing all year and jumped in the last weeks."""
    recent = np.arange(len(DAYS)) >= len(DAYS) - cfg.skip_month + 1
    early = grow(0.001, 0.005) * np.where(recent, 0.8, 1)
    late = grow(0.0, 0.005) * np.where(recent, 1.4, 1)
    last = factors.momentum(toy({"EARLY": early, "LATE": late}), cfg).iloc[-1]
    assert last["EARLY"] > last["LATE"]


def test_a_stock_at_its_high_scores_best(cfg):
    fell = grow(0.001)
    fell[-30:] *= 0.8
    last = factors.near_high(toy({"HIGH": grow(0.001), "FELL": fell}), cfg).iloc[-1]
    assert last["HIGH"] == 100 and last["FELL"] == 50


def test_near_high_looks_at_the_days_high(cfg):
    m = toy({"A": grow(0.001), "SPIKE": grow(0.001)})
    m.high = m.close.copy()
    m.high.iloc[-50, 1] *= 1.5          # it touched a much higher price once
    last = factors.near_high(m, cfg).iloc[-1]
    assert last["A"] > last["SPIKE"]


def test_small_steps_beat_one_jump(cfg):
    steps = np.linspace(100, 150, len(DAYS))
    jump = np.where(np.arange(len(DAYS)) < 250, 100.0, 150.0)
    last = factors.smoothness(toy({"STEPS": steps, "JUMP": jump}), cfg).iloc[-1]
    assert last["STEPS"] > last["JUMP"]


def test_conviction_follows_the_money(cfg):
    zigzag = 100 + np.arange(len(DAYS)) % 2                  # up, down, up, down
    up_day = np.arange(len(DAYS)) % 2 == 1
    m = toy({"IN": zigzag, "OUT": zigzag}, {"IN": np.where(up_day, 9e8, 1e8), "OUT": np.where(up_day, 1e8, 9e8)})
    last = factors.conviction(m, cfg).iloc[-1]
    assert last["IN"] > last["OUT"]


def test_conviction_does_not_reward_size(cfg):
    path = grow(0.001, 0.01)
    last = factors.conviction(toy({"SMALL": path, "BIG": path}, {"SMALL": np.full(len(DAYS), 1e7), "BIG": np.full(len(DAYS), 1e10)}), cfg).iloc[-1]
    assert last["SMALL"] == last["BIG"]


def test_the_rejected_factors_point_the_right_way(cfg):
    """We dropped them after a fair try, so they have to be correct too."""
    dipped = grow(0.001, 0.002)
    dipped[-10:] *= 0.95
    m = toy({"QUIET": grow(0.001, 0.002), "DIPPED": dipped, "WILD": grow(0.001, 0.04)})
    assert factors.calm(m, cfg).iloc[-1]["QUIET"] > factors.calm(m, cfg).iloc[-1]["WILD"]
    assert factors.pullback(m, cfg).iloc[-1]["DIPPED"] > factors.pullback(m, cfg).iloc[-1]["QUIET"]
    m.rupees = m.rupees.copy()
    m.rupees.iloc[-21:, 0] *= 3
    assert factors.busier(m, cfg).iloc[-1]["QUIET"] == 100


def test_market_health_stays_in_range(scores):
    h = scores["health"].dropna()
    assert len(h) > 500 and h.min().min() >= 0 and h.max().max() <= 100


def test_market_health_is_the_average_of_three_signs(scores):
    h = scores["health"].dropna()
    assert np.allclose(h["health"], h[["breadth", "steadiness", "independence"]].mean(axis=1))


def test_health_collapses_when_everything_falls_together(cfg):
    rng = np.random.default_rng(2)
    r = 0.0008 + 0.01 * rng.standard_normal((len(DAYS), 30))
    r[-25:] = -0.03 + 0.03 * rng.standard_normal((25, 1)) + 0.005 * rng.standard_normal((25, 30))     # one shared shock
    m = toy(dict(enumerate((100 * np.cumprod(1 + r, axis=0)).T)))
    h = factors.market_health(m, cfg)
    assert h["health"].iloc[-1] < 15 < 40 < h["health"].iloc[-40]


def test_percentile_of_own_past_cannot_see_the_future(cfg):
    x = pd.Series(np.random.default_rng(4).standard_normal(400))
    whole = factors.percentile_of_own_past(x, cfg)
    assert whole.iloc[:300].equals(factors.percentile_of_own_past(x.iloc[:300], cfg))


def test_the_daily_range_counts_overnight_gaps(cfg):
    """Close 100, then a day that trades between 110 and 111. The range is 11, not 1."""
    m = toy({"A": np.r_[np.full(len(DAYS) - 1, 100.0), 110.5]})
    m.high, m.low = m.close.copy(), m.close.copy()
    m.high.iloc[-1], m.low.iloc[-1] = 111, 110
    assert factors.average_true_range(m, cfg).iloc[-1]["A"] == pytest.approx(11 / cfg.atr_days)
