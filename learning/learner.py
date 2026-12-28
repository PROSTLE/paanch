"""Can the four factor weights learn from what happened next?

This is an experiment. Paanch does not use it. Every week the learner looks at past
weekly reviews whose outcome is already known, measures how well each factor ranked
the stocks that went on to do well, and moves its weights a little that way.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import rankdata


@dataclass(frozen=True)
class Learner:
    sessions: int = 20             # judge a factor by the return over this many sessions
    split_health: float = 50       # learn separately above and below this market health; None means do not split
    look_back: int = 104           # finished weeks to look at; None means all of them
    most: int = 52                 # use at most this many of them; None means all of them
    least: int = 13                # with fewer matching weeks, keep equal weights
    strength: float = 6            # how hard good results pull on the weights
    keep_equal: float = 0.5        # this much of the answer always stays at 25% each
    wrong_order: tuple = None      # give the learned weights to the wrong factors, to see if learning matters
    # What Claude's first version did differently
    from_open: bool = True         # returns start at the next open, not at the review's close
    plain_share: bool = False      # weights in proportion to the results, instead of a softmax
    same_buys: bool = False        # force as many BUYs as the plain average gives
    early_weeks: bool = False      # also learn from weeks before the design years start
    borrow: bool = False           # with under 26 matching weeks, learn from all weeks instead


class Material:
    """Everything the learner may look at, up to the last design day."""

    def __init__(self, market, scores, cfg):
        self.days = market.close.index
        assert self.days[-1] <= pd.Timestamp(cfg.dev_end), "the learner must never be handed prices from the held-back years"
        self.open, self.close = market.open.to_numpy(), market.close.to_numpy()
        self.names = list(market.close.columns)
        self.factors = np.stack([scores[f].to_numpy() for f in cfg.factors], axis=-1)       # day, stock, factor
        self.plain = sum(self.factors[..., k] for k in range(len(cfg.factors))) / len(cfg.factors)
        self.health = scores["health"]["health"].to_numpy()
        week = self.days.to_period("W").astype("int64")
        last_in_week = np.flatnonzero(np.append(week[1:] != week[:-1], False))
        self.reviews = np.array([d for d in last_in_week if np.isfinite(self.plain[d]).sum() >= 100])
        self.start = self.days.searchsorted(pd.Timestamp(cfg.dev_start))


def usefulness(seen, d, rule):
    """How well did each factor rank the stocks reviewed on day d, now that we know what followed? -1 to 1."""
    first = seen.open[d + 1] if rule.from_open else seen.close[d]
    last = seen.close[d + rule.sessions]
    ok = np.isfinite(seen.plain[d]) & (first > 0) & (last > 0)
    if ok.sum() < 100:
        return None
    ranks = np.column_stack([rankdata(seen.factors[d, ok], axis=0), rankdata(last[ok] / first[ok])])
    return np.nan_to_num(np.corrcoef(ranks, rowvar=False)[-1, :-1])


def weights_from(results, rule):
    average = np.mean(results, axis=0)
    pull = np.maximum(average, 0) if rule.plain_share else np.exp(rule.strength * average)
    equal = np.full(len(average), 1 / len(average))
    learned = pull / pull.sum() if pull.sum() > 0 else equal
    w = rule.keep_equal * equal + (1 - rule.keep_equal) * learned
    return w if rule.wrong_order is None else w[list(rule.wrong_order)]


def learn(seen, rule=Learner()):
    """Scores for every review, and a diary of what the learner knew each week."""
    weeks = seen.reviews if rule.early_weeks else seen.reviews[seen.reviews >= seen.start]
    table = np.full(seen.plain.shape, np.nan)
    finished, waiting, diary = [], list(weeks), []
    for d in weeks:
        while waiting[0] < d and waiting[0] + rule.sessions <= d:        # its outcome is known by tonight
            past = waiting.pop(0)
            result = usefulness(seen, past, rule)
            if result is not None:
                finished.append((past + rule.sessions, side(seen, past, rule), result))
        if d < seen.start:
            continue
        table[d] = seen.plain[d]
        used = choose(finished, side(seen, d, rule), rule) if len(finished) >= 26 else []
        page = {"day": d, "weeks_used": len(used), "weights": np.full(seen.factors.shape[-1], 1 / seen.factors.shape[-1])}
        if used:
            page |= {"newest": used[-1][0], "useful": np.mean([r for _, _, r in used], axis=0),
                     "weights": weights_from([r for _, _, r in used], rule)}
            ok = np.isfinite(seen.plain[d])
            table[d, ok] = seen.factors[d, ok] @ page["weights"]
            if rule.same_buys:
                best_first = np.argsort(-table[d, ok], kind="stable")
                table[d, np.flatnonzero(ok)[best_first]] = np.sort(seen.plain[d, ok])[::-1]
        diary.append(page)
    return table, diary


def side(seen, d, rule):
    return rule.split_health is None or bool(seen.health[d] >= rule.split_health)


def choose(finished, now, rule):
    """The finished weeks to learn from: recent ones, in the same kind of market as today."""
    recent = finished[-rule.look_back:] if rule.look_back else finished
    same = [f for f in recent if f[1] == now]
    if rule.borrow and len(same) < 26:
        same = recent
    same = same[-rule.most:] if rule.most else same
    return same if len(same) >= rule.least else []
