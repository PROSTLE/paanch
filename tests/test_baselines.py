"""The rivals have to be fair, or beating them means nothing."""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from paanch import baselines


def test_the_index_fund_starts_with_our_money(market, cfg):
    days = market.close.index
    fund = pd.Series(np.linspace(50, 100, len(days)), days)
    c = baselines.index_fund(replace(market, index_fund=fund), cfg, days[600], days[-1])
    assert c.iloc[0] == cfg.capital and c.iloc[-1] / c.iloc[0] == pytest.approx(fund.iloc[-1] / fund.iloc[600])


def test_no_money_invested_means_a_flat_line():
    days = pd.bdate_range("2024-01-01", periods=50)
    equal = pd.Series(np.linspace(100, 150, 50), days)
    assert baselines.same_cash_level(equal, pd.Series(0.0, days)).nunique() == 1
    full = baselines.same_cash_level(equal, pd.Series(1.0, days))
    assert full.iloc[-1] == pytest.approx(equal.iloc[-1])


def test_the_equal_weight_rival_pays_costs(market, cfg):
    days = market.close.index
    free = replace(cfg, stt=0, exchange_fee=0, sebi_fee=0, stamp_duty=0, dp_fee=0, slippage=0)
    paid, unpaid = (baselines.equal_weight(market, c, days[600], days[-1]).iloc[-1] for c in (cfg, free))
    assert paid < unpaid


def test_random_scores_have_the_memory_we_ask_for():
    x = pd.DataFrame(baselines.slow_random((600, 200), 0.9, np.random.default_rng(1)))
    week_apart = x.iloc[5:].corrwith(x.shift(5).iloc[5:], axis=1).mean()
    assert week_apart == pytest.approx(0.9, abs=0.02)
