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
