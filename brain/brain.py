"""A brain that starts empty and learns only from what happened next.

Paanch's rules were written by hand from research. The brain gets none of them. It
sees the same four numbers for each stock, and every week it does three things:

  remember   store all 200 stocks of the week that just finished: their four scores
             and whether they beat the average stock over the next 20 sessions
  expect     for each stock today, find the most similar memories and expect the
             same again, on average
  grade      check its old expectations against what happened, and earn a share of
             the vote next to Paanch, in line with its record over the last year
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import rankdata

STEP = 600          # scores are kept in steps of 1/600, exactly as in the dashboard


@dataclass(frozen=True)
class Rules:
    sessions: int = 20        # how far ahead it looks: until the same money is reviewed again
    similar: float = 0.02     # it recalls this share of its memories, the most similar ones
    at_least: int = 100
    cap: float = 0.30         # one wild stock counts as 30% at most
    first: int = 4            # weeks it must have seen before it says anything
    report: int = 52          # it is graded on this many finished weeks


class Situation:
    """What there is to see: each review's scores, and what each stock did afterwards."""

    def __init__(self, market, scores, cfg, rules=Rules()):
        self.days, self.names = market.close.index, list(market.close.columns)
        raw = np.stack([scores[f].to_numpy() for f in cfg.factors], axis=-1)
        self.paanch = sum(raw[..., k] for k in range(raw.shape[-1])) / raw.shape[-1]      # Paanch's own score
        self.scores = np.round(raw * STEP)                                                # day, stock, factor
        week = self.days.to_period("W").astype("int64")
        last_in_week = np.append(week[1:] != week[:-1], False)
        self.reviews = np.flatnonzero(last_in_week & (self.days >= cfg.dev_start))
        self.rules, self.edges = rules, {}
        self.open, self.close = market.open.to_numpy(), market.close.to_numpy()

    def there(self, d):
        return np.isfinite(self.paanch[d])

    def edge(self, d):
        """Return over the next 20 sessions, from the next open, minus the average of all 200."""
        if d not in self.edges:
            last = d + self.rules.sessions
            if last >= len(self.days):
                return None                                   # not finished yet
            r = np.where(self.there(d), self.close[last] / self.open[d + 1] - 1, np.nan)
            self.edges[d] = np.round(r - np.nanmean(r), 4)
        return self.edges[d]


class Brain:
    def __init__(self, seen, scramble=None):
        self.seen, self.rules = seen, seen.rules
        self.scores, self.outcomes, self.where = [], [], []
        self.waiting, self.weeks = list(seen.reviews), 0
        self.shuffle = None if scramble is None else np.random.default_rng(scramble)

    def remember(self, d):
        """Take in every week whose outcome is known by the close of day d."""
        while self.waiting and self.waiting[0] < d and self.waiting[0] + self.rules.sessions <= d:
            past = self.waiting.pop(0)
            edge = self.seen.edge(past)
            ok = np.isfinite(edge)
            result = np.clip(edge[ok], -self.rules.cap, self.rules.cap)
            self.scores.append(self.seen.scores[past][ok])
            # The control: the same memories with the outcomes handed out at random.
            self.outcomes.append(result if self.shuffle is None else self.shuffle.permutation(result))
            self.where.append(np.column_stack([np.full(ok.sum(), past), np.flatnonzero(ok)]))
            self.weeks += 1

    def recall(self, scores):
        """For each row of scores: the memories within reach. As many as the rule says, ties included."""
        everything = np.concatenate(self.scores)
        count = max(self.rules.at_least, int(self.rules.similar * len(everything)))
        tree = cKDTree(everything)
        reach = np.round(tree.query(scores, [count])[0][:, 0] ** 2)       # squared distances are whole numbers
        return tree.query_ball_point(scores, np.sqrt(reach + 0.5))

    def expect(self, d):
        """How much each stock of day d should beat the average, going by similar memories."""
        out, ok = np.full(len(self.seen.names), np.nan), self.seen.there(d)
        if self.weeks < self.rules.first:
            out[ok] = 0
            return out
        results = np.concatenate(self.outcomes)
        out[ok] = [results[found].mean() for found in self.recall(self.seen.scores[d][ok])]
        return out


def grade(expected, edge):
    """Did it rank the stocks in the right order? 1 is perfect, 0 is guessing."""
    ok = np.isfinite(expected) & np.isfinite(edge)
    if np.ptp(expected[ok]) == 0:
        return 0.0
    return float(np.corrcoef(rankdata(expected[ok]), rankdata(edge[ok]))[0, 1])


def on_our_scale(order, paanch):
    """The brain's best stock gets Paanch's best score, and so on down. So both say BUY to the same number of stocks."""
    ok = np.isfinite(paanch)
    out, best_first = np.full(len(paanch), np.nan), np.lexsort((-paanch[ok], -order[ok]))
    out[np.flatnonzero(ok)[best_first]] = np.sort(paanch[ok])[::-1]
    return out


def live(seen, scramble=None):
    """Live through every week in order. Returns the brain's scores, the team's scores and a diary."""
    brain = Brain(seen, scramble)
    alone, team = (np.full(seen.paanch.shape, np.nan) for _ in range(2))
    guesses, record, diary = {}, [], []
    for d in seen.reviews:
        brain.remember(d)
        for past in [p for p in guesses if p + seen.rules.sessions <= d]:
            record.append((past, grade(guesses.pop(past), seen.edge(past)), grade(seen.paanch[past], seen.edge(past))))
        guesses[d] = expected = brain.expect(d)
        share = vote(record[-seen.rules.report:])
        ok = seen.there(d)
        both = np.full(len(ok), np.nan)
        both[ok] = share * rankdata(expected[ok]) + (1 - share) * rankdata(seen.paanch[d][ok])
        alone[d], team[d] = on_our_scale(expected, seen.paanch[d]), on_our_scale(both, seen.paanch[d])
        diary.append({"day": d, "memories": sum(map(len, brain.outcomes)), "vote": share, "expected": expected})
    return alone, team, diary, record


def vote(record):
    """The brain's share of the decision: its average grade against Paanch's. Nothing before half a year of grades."""
    if len(record) < 26:
        return 0.0
    ours, paanch = (max(np.mean([r[k] for r in record]), 0) for k in (1, 2))
    return float(ours / (ours + paanch)) if ours > 0 else 0.0
