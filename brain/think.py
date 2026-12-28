"""Hear the brain think about one stock on one day.

  python -m brain.think ADANIENT 2023-01-06
"""
import sys

import numpy as np
import pandas as pd

from brain.brain import Brain
from brain.study import load
from paanch.config import Config


def think(name, date):
    cfg, market, scores, seen = load(Config().locked_end)
    before = np.searchsorted(seen.days[seen.reviews], pd.Timestamp(date), side="right")
    if before == 0:
        raise SystemExit(f"The brain was born on {seen.days[seen.reviews[0]].date()}. Choose a later day.")
    d = seen.reviews[before - 1]
    n = seen.names.index(name)
    if not seen.there(d)[n]:
        raise SystemExit(f"{name} was not among the {cfg.universe_size} most traded stocks on {seen.days[d].date()}.")
    brain = Brain(seen)
    brain.remember(d)
    looks = ", ".join(f"{f.replace('_', ' ')} {seen.scores[d, n, k] / 600:.0f}" for k, f in enumerate(cfg.factors))
    print(f"{name}, week ending {seen.days[d].date()}\n1. It looks:      {looks}")
    if brain.weeks < seen.rules.first:
        return print(f"2. It has seen only {brain.weeks} weeks turn out. Too few to say anything.")
    results, where = np.concatenate(brain.outcomes), np.concatenate(brain.where)
    found = np.array(brain.recall(seen.scores[d, n][None])[0])
    far = ((np.concatenate(brain.scores)[found] - seen.scores[d, n]) ** 2).sum(axis=1)
    print(f"2. It remembers:  {len(found):,} of {len(results):,} memories look most like this. The closest:")
    for i in found[np.argsort(far, kind="stable")[:4]]:
        print(f"                    {seen.names[where[i, 1]]:12}{seen.days[where[i, 0]].date()}   {results[i]:+.1%} against the average stock")
    expected = brain.expect(d)
    place = int((expected > expected[n]).sum()) + 1
    print(f"3. It expects:    {results[found].mean():+.2%}. {np.mean(results[found] > 0):.0%} of those beat the average. Place {place} of {np.isfinite(expected).sum()}")
    buys = int((seen.paanch[d] >= cfg.buy_score).sum())
    health = scores["health"]["health"].iloc[d]
    answer = "BUY" if place <= buys and health >= cfg.health_stop else "STAY OUT"
    print(f"4. It decides:    {answer}. It may pick {buys} stocks, as many as Paanch. Market health is {health:.0f}")
    print(f"5. Paanch says:   score {seen.paanch[d, n]:.0f}")
    edge = seen.edge(d)
    print("6. What happened: " + ("not finished yet" if edge is None else f"{edge[n]:+.1%} against the average stock in {seen.rules.sessions} sessions"))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    think(sys.argv[1], sys.argv[2])
