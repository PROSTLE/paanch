import numpy as np
import pandas as pd
import pytest

from paanch import data


def tables(close, open_=None, volume=None):
    days = pd.bdate_range("2024-01-01", periods=len(close))
    c = pd.DataFrame({"A": close, "B": np.arange(len(close)) + 100.0}, index=days, dtype="float64")
    o = c.copy()
    if open_:
        o["A"] = np.array(open_, dtype="float64")
    v = pd.DataFrame(1000.0, index=days, columns=c.columns)
    if volume:
        v["A"] = v["B"] = volume
    return {"open": o, "high": pd.DataFrame(np.maximum(o, c)), "low": pd.DataFrame(np.minimum(o, c)), "close": c,
            "volume": v}


def actions(*rows):
    return pd.DataFrame(rows, columns=["date", "ticker", "kind", "ratio"]).assign(date=lambda x: pd.to_datetime(x.date))


def test_a_bonus_is_corrected_exactly_and_the_real_move_survives():
    # 1:2 bonus: 300 becomes 200. The stock then opens at 190, a true loss of 5%.
    t, log = data.apply_corporate_actions(tables([300, 300, 190, 191], [300, 300, 190, 190]),
                                          actions(["2024-01-03", "A", "wrong date", 1.5]))
    assert len(log) == 1
    assert t["close"]["A"].pct_change().iloc[2] == pytest.approx(-0.05)


def test_a_demerger_is_not_a_loss():
    t, _ = data.apply_corporate_actions(tables([770, 773, 270, 294], [770, 770, 289, 277]),
                                        actions(["2024-01-03", "A", "demerger", np.nan]))
    assert t["open"]["A"].iloc[2] == pytest.approx(t["close"]["A"].iloc[1])


def test_a_crash_that_is_not_on_the_list_is_kept():
    before = tables([100, 100, 65, 60], [100, 100, 60, 64])
    t, log = data.apply_corporate_actions(before, actions(["2024-01-03", "A", "real", np.nan]))
    assert not log and t["close"]["A"].iloc[2] / t["close"]["A"].iloc[1] == pytest.approx(0.65)


def test_an_unexplained_gap_raises_the_alarm_only_if_it_can_matter():
    t = tables([100, 100, 65, 60], [100, 100, 60, 64])
    inside = pd.DataFrame(True, t["close"].index, t["close"].columns)
    assert data.unexplained_gaps(t, inside, actions())[0]["ticker"] == "A"
    assert not data.unexplained_gaps(t, ~inside, actions())
    assert not data.unexplained_gaps(t, inside, actions(["2024-01-03", "A", "real", np.nan]))


def test_every_listed_action_has_a_kind_we_handle():
    listed = pd.read_csv(data.ACTIONS)
    assert set(listed.kind) <= {"demerger", "wrong date", "unverified", "real", "bad price", "missing split"}
    assert listed.ratio[listed.kind.isin(["wrong date", "missing split"])].notna().all()


def test_quoted_price_undoes_every_kind_of_split():
    """Real prices were 1000, 1000, 100, 100: a split and a bonus on day 3, 10 shares for 1.
    Yahoo divided the old prices by 10 but lists only a split of 5."""
    close = tables([100, 100, 100, 100])["close"]
    split = pd.DataFrame({"date": [pd.Timestamp("2024-01-03")], "ticker": ["A"], "ratio": [5.0]})
    listed = actions(["2024-01-03", "A", "missing split", 2.0])
    assert (close * data.undo_splits(close, split, listed))["A"].tolist() == [1000, 1000, 100, 100]

    # Yahoo knows the split date but starts dividing a day too early, so day 1 is still the real price.
    wrong = tables([1000, 200, 200, 200])["close"]
    listed = actions(["2024-01-02", "A", "wrong date", 5.0])
    assert (wrong * data.undo_splits(wrong, split, listed))["A"].tolist() == [1000, 1000, 200, 200]


def test_fake_holiday_sessions_are_removed():
    t, dropped = data.drop_fake_sessions(tables([100, 100, 101], volume=[1000, 0, 1000]))
    assert dropped == ["2024-01-02"] and len(t["close"]) == 2


def test_universe_has_the_right_size_and_needs_history(market, cfg):
    assert market.universe.iloc[-1].sum() == cfg.universe_size
    assert market.universe.iloc[:cfg.year - 10].to_numpy().sum() == 0
