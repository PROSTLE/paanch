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
