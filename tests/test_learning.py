"""The learning experiment: honest about time, matches the other AI's numbers, and never touches Paanch."""
import pathlib
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from learning.learner import Learner, Material, learn, weights_from
from paanch import data, factors
from paanch.config import Config
from paanch.simulate import fake_actions, fake_market, fake_splits

HOME = pathlib.Path(__file__).parents[1]


def material(change_after=None):
    long = fake_market()
    if change_after is not None:
        later = long["date"] > change_after
        long.loc[later, ["open", "high", "low", "close"]] *= np.random.default_rng(1).uniform(0.5, 2, (later.sum(), 1))
    cfg = replace(Config(), dev_start="2020-09-01", dev_end="2030-01-01")
    market = data.build(long, cfg, fake_actions(long), fake_splits(long))
    return Material(market, factors.compute_all(market, cfg), cfg)


@pytest.fixture(scope="module")
def seen():
    return material()


def test_it_only_learns_from_outcomes_that_are_already_known(seen):
    _, diary = learn(seen)
    learned = [p for p in diary if p["weeks_used"]]
    assert len(learned) > 50 and all(p["newest"] <= p["day"] for p in learned)


def test_changing_the_future_does_not_change_earlier_scores(seen):
    cut = seen.reviews[-40]
    changed = material(change_after=seen.days[cut])
    a, b = (pd.DataFrame(learn(s)[0], columns=s.names) for s in (seen, changed))
    both = a.columns.intersection(b.columns)              # a stock that never makes the top 200 has no column
    assert a.drop(columns=both)[:cut + 1].isna().all(axis=None) and b.drop(columns=both)[:cut + 1].isna().all(axis=None)
    pd.testing.assert_frame_equal(a[both][:cut + 1], b[both][:cut + 1])
    assert not a[both][cut + 1:].equals(b[both][cut + 1:])


def test_weights_add_up_and_lean_towards_what_worked():
    w = weights_from([[0.10, 0.0, 0.0, -0.10]], Learner())
    assert w.sum() == pytest.approx(1) and w[0] > w[1] == w[2] > w[3]
    assert w.min() > 0.125                                # half of every weight is fixed at 25%


def test_wrong_order_hands_the_same_weights_to_other_factors():
    results = [[0.10, 0.05, 0.0, -0.10]]
    right, wrong = weights_from(results, Learner()), weights_from(results, Learner(wrong_order=(3, 2, 1, 0)))
    np.testing.assert_allclose(wrong, right[::-1])


def test_same_buys_keeps_the_number_of_buys(seen):
    table, _ = learn(seen, Learner(same_buys=True))
    for d in seen.reviews[seen.reviews >= seen.start]:
        assert (table[d] >= 75).sum() == (seen.plain[d] >= 75).sum()


def test_prices_from_the_held_back_years_are_refused(seen):
    long = fake_market()
    cfg = Config()                                        # its design years end in 2022, the fake market goes on
    market = data.build(long, cfg, fake_actions(long), fake_splits(long))
    with pytest.raises(AssertionError, match="held-back"):
        Material(market, factors.compute_all(market, cfg), cfg)


def test_our_code_gives_the_numbers_codex_published():
    runs = pd.read_csv(HOME / "learning" / "results" / "runs.csv")
    codex = pd.read_csv(HOME / "learning" / "first_tries" / "codex_runs.csv")
    names = {"plain": "Plain average", "by regime 20": "Learns by market condition, 20 sessions", "by regime 60": "Learns by market condition, 60 sessions",
             "adapt 20": "Learns from all weeks, 20 sessions", "adapt 60": "Learns from all weeks, 60 sessions"}
    for theirs, ours in names.items():
        a = codex[codex.model == theirs]
        b = runs[(runs.version == ours) & runs.group.isin(["Codex", "Paanch"])]
        np.testing.assert_allclose(b.return_per_year * 100, a.cagr_pct, rtol=1e-9)
        np.testing.assert_allclose(b.sharpe, a.sharpe, rtol=1e-9)


def test_paanch_itself_never_uses_the_learner():
    code = [HOME / "run.py", *(HOME / "paanch").glob("*.py")]
    assert not any("import learning" in f.read_text(encoding="utf-8") or "from learning" in f.read_text(encoding="utf-8") for f in code)
