"""This week's answers and the live data service. Nothing here uses the internet."""
import datetime as dt
import pathlib
import runpy

import pandas as pd
import pytest

from paanch import today
from paanch.decision import decide

HOME = pathlib.Path(__file__).parents[1]


@pytest.fixture
def live():
    return runpy.run_path(str(HOME / "site" / "api" / "live.py"))


@pytest.mark.parametrize("now, expected", [
    ("2026-12-28 15:00", "2026-12-24"),      # Monday: last week ended on Thursday, because of Christmas
    ("2026-12-18 15:00", "2026-12-11"),      # Friday, market still open
    ("2026-12-18 16:30", "2026-12-18"),      # Friday evening
    ("2026-12-20 10:00", "2026-12-18"),      # Sunday
])
def test_only_finished_weeks_get_an_answer(now, expected):
    days = pd.bdate_range("2026-12-01", now[:10]).drop("2026-12-25", errors="ignore")
    assert str(today.last_finished_week(days, dt.datetime.fromisoformat(now)).date()) == expected


def test_answers_are_the_engines_answers(market, scores, cfg):
    day = market.close.index[700]
    out = today.answers(market, scores, cfg, day)
    assert len(out["stocks"]) == int(market.universe.loc[day].sum())
    for r in out["stocks"]:
        s = {f: float(scores[f].at[day, r["t"]]) for f in cfg.factors}
        assert r["new"] == decide(s, scores["health"].at[day, "health"], False, cfg).action
        assert r["owned"] == decide(s, scores["health"].at[day, "health"], True, cfg).action


def test_tomorrow_does_not_change_todays_answers(market, scores, cfg):
    """The bars after the answer day are in the file when we fetch on a Monday. They must not matter."""
    from paanch import data, factors
    from paanch.simulate import fake_actions, fake_market, fake_splits
    long = fake_market()
    day = market.close.index[700]
    cut = data.build(long[long.date <= day], cfg, fake_actions(long), fake_splits(long))
    assert today.answers(cut, factors.compute_all(cut, cfg), cfg, day) == today.answers(market, scores, cfg, day)


@pytest.mark.parametrize("name", ["../etc/passwd", "TITAN.NS?x=1", "titan", "http://a.b", "A" * 21, ""])
def test_only_exchange_symbols_are_looked_up(live, name):
    with pytest.raises(ValueError):
        live["symbol"](name)


def test_news_keeps_only_safe_links_and_drops_repeats(live):
    item = "<item><title>{}</title><link>{}</link><pubDate>{}</pubDate><source>{}</source></item>"
    now = dt.datetime.now(dt.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    feed = "<rss><channel>" + "".join([
        item.format("Titan rises - Mint", "https://a.in/1", now, "Mint"), item.format("Titan rises - Mint", "https://a.in/2", now, "Mint"),
        item.format("Bad link", "javascript:alert(1)", now, "X"), item.format("No date", "https://a.in/3", "", "X")]) + "</channel></rss>"
    live["read_feed"].__globals__["get"] = lambda url, timeout=8: feed.encode()
    rows = live["newest_first"](live["read_feed"]("Feed", "https://a.in"), 7)
    assert [(r["title"], r["source"], r["link"]) for r in rows] == [("Titan rises", "Mint", "https://a.in/1")]


def test_quotes_show_the_change_since_yesterday(live):
    live["quotes"].__globals__["yahoo"] = lambda path: {"TITAN.NS": {"close": [101.0, None, 110.0], "chartPreviousClose": 100.0, "timestamp": [1, 2, 3]}}
    q = live["quotes"](["TITAN"])["TITAN"]
    assert q["price"] == 110 and abs(q["change"] - .10) < 1e-9
