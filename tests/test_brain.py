"""The brain: it only learns from what is over, it really learns, and the page thinks the same as the code."""
import json
import pathlib
import shutil
import subprocess
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from brain.brain import Brain, Rules, Situation, grade, live, on_our_scale, vote
from brain.page import memory
from paanch import data, factors
from paanch.config import Config
from paanch.report import weekly_scores
from paanch.simulate import fake_actions, fake_market, fake_splits

HOME = pathlib.Path(__file__).parents[1]
CFG = replace(Config(), dev_start="2020-06-01")


def world(change_after=None):
    long = fake_market()
    if change_after is not None:
        later = long["date"] > change_after
        long.loc[later, ["open", "high", "low", "close"]] *= np.random.default_rng(1).uniform(0.7, 1.4, (later.sum(), 1))
    market = data.build(long, CFG, fake_actions(long), fake_splits(long))
    scores = factors.compute_all(market, CFG)
    return market, scores, Situation(market, scores, CFG)


@pytest.fixture(scope="module")
def made_up():
    return world()


def test_it_remembers_only_weeks_that_are_over(made_up):
    seen = made_up[2]
    brain, d = Brain(seen), seen.reviews[40]
    brain.remember(d)
    weeks = np.unique(np.concatenate(brain.where)[:, 0])
    assert weeks.max() + seen.rules.sessions <= d
    assert len(weeks) == (seen.reviews + seen.rules.sessions <= d).sum()


def test_it_remembers_stocks_nobody_bought(made_up):
    seen = made_up[2]
    brain = Brain(seen)
    brain.remember(seen.reviews[10])
    first = np.concatenate(brain.where)[:, 0] == seen.reviews[0]
    assert first.sum() == seen.there(seen.reviews[0]).sum() > (seen.paanch[seen.reviews[0]] >= CFG.buy_score).sum()


def test_changing_the_future_does_not_change_what_it_thought(made_up):
    seen = made_up[2]
    cut = seen.reviews[-30]
    other = world(change_after=seen.days[cut])[2]
    both = [n for n in seen.names if n in other.names]
    for a, b in zip(live(seen)[:2], live(other)[:2]):
        a, b = (pd.DataFrame(t, columns=s.names)[both] for t, s in ((a, seen), (b, other)))
        pd.testing.assert_frame_equal(a[:cut + 1], b[:cut + 1])
        assert not a[cut + 1:].equals(b[cut + 1:])


def test_it_finds_a_pattern_that_is_there_and_none_in_scrambled_memories(made_up):
    seen = Situation(*made_up[:2], CFG)
    rng = np.random.default_rng(5)
    for d in seen.reviews:                                  # from now on, stocks with a high first score do well
        if seen.edge(d) is not None:
            seen.edges[d] = np.round((seen.scores[d, :, 0] / 60000 - 0.5) * 0.04 + rng.normal(0, 0.05, len(seen.names)), 4)
    late = lambda record: np.mean([g for _, g, _ in record[-40:]])
    assert late(live(seen)[3]) > 0.12
    assert abs(late(live(seen, scramble=1)[3])) < 0.06


def test_it_buys_as_many_stocks_as_paanch(made_up):
    seen = made_up[2]
    alone, team, _, _ = live(seen)
    for d in seen.reviews:
        ours = (seen.paanch[d] >= CFG.buy_score).sum()
        assert (alone[d] >= CFG.buy_score).sum() == (team[d] >= CFG.buy_score).sum() == ours


def test_edge_worked_out_by_hand():
    """Bought at the next open, sold at the close two sessions later, minus the average of the stocks with data."""
    seen = object.__new__(Situation)
    seen.rules, seen.edges, seen.days = Rules(sessions=2), {}, range(4)
    seen.open = np.array([[1.0, 1, 1], [100, 100, 100], [1, 1, 1], [1, 1, 1]])
    seen.close = np.array([[50.0, 200, 80], [1, 1, 1], [110, 130, 500], [1, 1, 1]])
    seen.paanch = np.array([[60.0, 70, np.nan]] * 4)
    np.testing.assert_allclose(seen.edge(0), [-0.10, 0.10, np.nan])      # +10% and +30%, average +20%
    assert seen.edge(2) is None                                          # not over yet


def test_every_guess_is_graded_against_its_own_week(made_up):
    seen = made_up[2]
    _, _, diary, record = live(seen)
    guessed = {p["day"]: p["expected"] for p in diary}
    assert len(record) > 60
    for d, ours, paanch in record:
        assert ours == grade(guessed[d], seen.edge(d)) and paanch == grade(seen.paanch[d], seen.edge(d))


def test_the_vote_has_to_be_earned():
    good, bad = [(0, 0.10, 0.10)] * 60, [(0, -0.05, 0.10)] * 60
    assert vote(good[:25]) == 0 and vote(good) == 0.5 and vote(bad) == 0


def test_grade_and_scale():
    assert grade(np.array([1.0, 2, 3]), np.array([0.1, 0.2, 0.3])) == pytest.approx(1)
    assert grade(np.zeros(3), np.array([0.1, 0.2, 0.3])) == 0            # no opinion is guessing
    paanch = np.array([90.0, 50, 70, np.nan])
    np.testing.assert_array_equal(on_our_scale(np.array([1.0, 3, 2, np.nan]), paanch), [50, 90, 70, np.nan])


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_the_page_thinks_the_same(made_up):
    """Recall and judge in the browser's code, for one stock in every week and all stocks' scores."""
    market, scores, seen = made_up
    page = memory(market, seen, CFG.universe_size)
    table = weekly_scores(market, scores, CFG, seen.days[seen.reviews])
    code = ("const {makeBrain}=require('./brain.js');const [D,B]=JSON.parse(require('fs').readFileSync(0));const M=makeBrain(D,B);"
            "console.log(JSON.stringify(B.weeks.map((_,w)=>{const r=M.judge(w),x=r[w*7%r.length],c=M.recall(x.s,w);"
            "return [x.expected,c&&c.expected,r.map(s=>[s.name,s.brain,s.team])]})))")
    answers = json.loads(subprocess.run(["node", "-e", code], cwd=HOME / "site", capture_output=True, text=True, check=True,
                                        input=json.dumps([table, page]).replace("NaN", "null")).stdout)
    alone, team, _, _ = live(seen)
    recalled, wrong = 0, {1: 0, 2: 0}
    for d, (stored, thought, rows) in zip(seen.reviews, answers):
        if thought is not None:
            recalled += 1
            assert thought == pytest.approx(stored, abs=1e-8)
        names = [seen.names.index(r[0]) for r in rows]
        # Two stocks with exactly equal expectations may swap places, so compare answers and not every decimal.
        for column, table in ((1, alone), (2, team)):
            wrong[column] += ((np.array([r[column] for r in rows]) >= CFG.buy_score) != (table[d, names] >= CFG.buy_score)).sum()
    assert recalled > 60 and wrong[1] == 0 and wrong[2] <= 4


def test_the_held_back_run_did_not_change_the_years_before():
    dev, final = (json.loads((HOME / "brain" / "results" / f"{n}.json").read_text()) for n in ("dev", "final"))
    assert len(dev["grades"]) > 300 and all(final["grades"][k] == v for k, v in dev["grades"].items())


def test_paanch_itself_never_uses_the_brain():
    code = [HOME / "run.py", *(HOME / "paanch").glob("*.py")]
    assert not any("import brain" in f.read_text(encoding="utf-8") or "from brain" in f.read_text(encoding="utf-8") for f in code)
