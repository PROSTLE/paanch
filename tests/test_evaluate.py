"""The numbers we report, checked on curves where we know the answer."""
import numpy as np
import pandas as pd
import pytest

from paanch import evaluate


def curve(returns, start="2020-01-01"):
    returns = np.r_[0.0, returns]
    return pd.Series(100 * np.cumprod(1 + returns), pd.bdate_range(start, periods=len(returns)))


def test_sharpe_matches_a_hand_calculation():
    r = pd.Series([0.01, -0.01, 0.03])
    assert evaluate.sharpe(r) == pytest.approx(0.01 / 0.02 * np.sqrt(252))


def test_a_flat_line_has_no_sharpe():
    assert evaluate.sharpe(pd.Series([0.0, 0.0, 0.0])) == 0


def test_drawdown_is_measured_from_the_last_peak():
    assert evaluate.drawdown(pd.Series([100, 120, 90, 130])).round(4).tolist() == [0, 0, -0.25, 0]


def test_months_multiply_back_to_the_total():
    c = curve(0.001 * np.random.default_rng(1).standard_normal(300))
    assert (1 + evaluate.monthly_returns(c)).prod() == pytest.approx(c.iloc[-1] / c.iloc[0])


def test_years_multiply_back_to_the_total():
    c = curve(0.001 * np.random.default_rng(1).standard_normal(700))
    years = evaluate.by_year(c)
    assert list(years.index) == [2020, 2021, 2022] and (1 + years).prod() == pytest.approx(c.iloc[-1] / c.iloc[0])


def test_doubling_in_two_years_is_41_percent_a_year():
    c = pd.Series([100.0, 150.0, 200.0], pd.to_datetime(["2020-01-01", "2021-01-01", "2022-01-01"]))
    assert evaluate.summary(c)["return_per_year"] == pytest.approx(2 ** 0.5 - 1, abs=0.001)


def test_a_curve_has_no_edge_over_itself():
    c = curve(0.01 * np.random.default_rng(3).standard_normal(400))
    d = evaluate.sharpe_difference_interval(c, c, rounds=200)
    assert d["low"] == d["high"] == 0


def test_a_clearly_better_curve_is_recognised():
    noise = 0.01 * np.random.default_rng(3).standard_normal(1000)
    d = evaluate.sharpe_difference_interval(curve(noise + 0.002), curve(noise), rounds=300)
    assert d["low"] > 0 and d["chance_better"] == 1


def test_more_tries_make_a_result_less_convincing():
    c = curve(0.0008 + 0.01 * np.random.default_rng(5).standard_normal(1000))
    tried = [0.4, 0.7, 1.0, 1.2]
    chances = [evaluate.deflated_sharpe(c, tried, n) for n in (5, 50, 500)]
    assert chances == sorted(chances, reverse=True)
