"""The events page finds things by rule. Checked on prices small enough to work out by hand."""
import json
import pathlib
from types import SimpleNamespace

import numpy as np
import pandas as pd

from before2015.study import forgotten_splits
from paanch import events
from paanch.config import Config

HOME = pathlib.Path(__file__).parents[1]


def daily(levels):
    s = pd.Series(levels, index=pd.bdate_range("2020-01-01", periods=len(levels)), dtype=float)
    return s.pct_change()


def test_a_fall_runs_from_the_peak_to_the_bottom_and_ends_when_made_good():
    d = daily([100, 110, 99, 88, 95, 109, 111, 105, 112, 90, 95])
    first, second = events.falls(d)
    days = d.index
    assert (first["top"], first["bottom"], first["over"]) == (days[1], days[3], days[6])
    assert np.isclose(first["average"], 88 / 110 - 1)
    assert (second["top"], second["bottom"], second["over"]) == (days[8], days[9], None)      # not made good yet


def test_a_small_fall_is_not_an_event():
    assert events.falls(daily([100, 91, 100, 92, 101])) == []


def test_the_average_uses_the_list_known_the_evening_before():
    days = pd.bdate_range("2020-01-01", periods=3)
    close = pd.DataFrame({"A": [100, 110, 121], "B": [100, 50, 100]}, index=days, dtype=float)
    inside = pd.DataFrame({"A": [True, True, True], "B": [False, False, True]}, index=days)     # B joins on the last evening
    r = events.average_stock(SimpleNamespace(close=close, universe=inside), days[0], days[-1])
    assert np.allclose(r.iloc[1:], [0.1, 0.1])


def test_every_named_event_has_a_source_and_every_worst_day_a_name():
    named = pd.read_csv(HOME / "data" / "events.csv", parse_dates=["first", "last"])
    assert named.source.str.startswith("https://").all() and (named["first"] <= named["last"]).all()
    page = (HOME / "site" / "index.html").read_text(encoding="utf-8")
    shown = json.JSONDecoder().raw_decode(page.split('"events": ', 1)[1])[0]
    assert len(shown["days"]) == events.DAYS and all(d["what"] for d in shown["days"] + shown["falls"])


def test_a_forgotten_split_is_put_right_and_a_crash_is_not():
    days, rng = pd.bdate_range("2004-01-01", periods=700), np.random.default_rng(0)
    frames = []
    for name in ("SPLIT", "CRASH", "PLAIN"):
        close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(days))))
        open_ = close.copy()
        if name == "SPLIT":
            close[500:], open_[500:] = close[500:] / 5, open_[500:] / 5      # a split into five
        if name == "CRASH":
            close[500:], open_[500:] = close[500:] * 0.58, open_[500:] * 0.58      # bad news: no simple ratio
        frames.append(pd.DataFrame({"date": days, "ticker": name, "open": open_, "high": np.maximum(open_, close) * 1.001,
                                    "low": np.minimum(open_, close) * 0.999, "close": close, "adj_close": close, "volume": 1e6}))
    found = forgotten_splits(pd.concat(frames, ignore_index=True), Config())
    assert found.ticker.tolist() == ["SPLIT"] and found.ratio.tolist() == [5.0]
