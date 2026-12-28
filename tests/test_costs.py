"""NSE delivery charges."""
from dataclasses import replace

import pytest

from paanch.costs import buy_cost, sell_cost


def test_a_typical_round_trip(cfg):
    """Rs 20,000 in and out: tax 40, stamp duty 3, exchange and SEBI fees with GST 1.50, depository 23.60."""
    assert buy_cost(20_000, cfg) + sell_cost(20_000, cfg) == pytest.approx(68.10, abs=0.01)


def test_the_depository_fee_is_flat(cfg):
    free = replace(cfg, dp_fee=0)
    for value in (1_000, 1_000_000):
        assert sell_cost(value, cfg) - sell_cost(value, free) == pytest.approx(20 * 1.18)


def test_stamp_duty_only_when_buying(cfg):
    free = replace(cfg, stamp_duty=0)
    assert buy_cost(100_000, cfg) - buy_cost(100_000, free) == pytest.approx(15)
    assert sell_cost(100_000, cfg) == sell_cost(100_000, free)
