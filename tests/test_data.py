import numpy as np
import pandas as pd
import pytest

from paanch import data


def tables(close, open_=None, volume=None):
    days = pd.bdate_range("2024-01-01", periods=len(close))
    c = pd.DataFrame({"A": close, "B": np.arange(len(close)) + 100.0}, index=days, dtype="float64")
    o = c.copy()
    if open_:
        o["A"] = open_
    v = pd.DataFrame(1000.0, index=days, columns=c.columns)
    if volume:
        v["A"] = v["B"] = volume
    return {"open": o, "high": pd.DataFrame(np.maximum(o, c)), "low": pd.DataFrame(np.minimum(o, c)), "close": c,
            "volume": v}


def test_a_bonus_issue_is_not_a_crash():
    t, log = data.remove_impossible_gaps(tables([300, 303, 202, 204], [300, 300, 202, 202]))
    assert log[0]["ticker"] == "A"
    assert t["close"]["A"].pct_change().abs().max() < 0.02


def test_a_real_crash_is_left_alone():
    t, log = data.remove_impossible_gaps(tables([100, 100, 65, 60], [100, 100, 90, 64]))
    assert not log and t["close"]["A"].iloc[2] == 65


def test_a_one_day_glitch_cancels_out():
    t, _ = data.remove_impossible_gaps(tables([100, 200, 100, 101], [100, 200, 100, 100]))
    assert t["close"]["A"].iloc[-1] / t["close"]["A"].iloc[0] == pytest.approx(1.01)


def test_fake_holiday_sessions_are_removed():
    t, dropped = data.drop_fake_sessions(tables([100, 100, 101], volume=[1000, 0, 1000]))
    assert dropped == ["2024-01-02"] and len(t["close"]) == 2


def test_universe_has_the_right_size_and_needs_history(market, cfg):
    assert market.universe.iloc[-1].sum() == cfg.universe_size
    assert market.universe.iloc[:cfg.year - 10].to_numpy().sum() == 0
