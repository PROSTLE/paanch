# Can Paanch learn from its mistakes?

An experiment, run on 28 December 2026, after the rules were frozen. **Paanch does not use it.** It runs on 2016 to 2022 only. The loader stops at the end of 2022, and the learner refuses prices from later years.

## The idea

Paanch gives its four stock factors 25% each. The learner moves those weights every week:

1. Take past weekly reviews whose outcome is already known: what each stock did in the next 20 sessions.
2. Keep the weeks when the market was like today, healthy or unhealthy.
3. Measure how well each factor ranked the later winners.
4. Lean towards the factors that did well. Half of every weight stays fixed at 25%.

It judges all 200 stocks each week, including the ones Paanch did not buy. Everything after the score is the same engine: stops, costs, order sizes and market health.

## The result

Medians over 11 slippage settings.

| | Return a year | Sharpe ratio | Worst fall | Better return than Paanch |
| --- | --- | --- | --- | --- |
| Paanch, equal weights | 14.4% | 1.13 | 24.8% | |
| Best first try: learns by market condition, 20 sessions | 14.5% | 1.14 | 23.2% | 7 of 11 |
| Same learner, 60 sessions | 13.7% | 1.09 | 21.7% | 2 of 11 |
| Learns from all weeks, 20 sessions | 13.6% | 1.08 | 23.6% | 4 of 11 |
| Learns from all weeks, 60 sessions | 13.7% | 1.08 | 24.6% | 3 of 11 |
| XGBoost, six versions | 3.5% to 8.7% | 0.35 to 0.77 | 20.8% to 30.4% | 0 of 11, each |

The best first try looks like a small win. We do not believe it, for three reasons.

**1. Wrong weights work just as well.** We gave the learned weights to the wrong factors, in all 23 possible ways. If learning mattered, that should ruin it. Nine of the 23 did better than the real learner, and the exact reverse won at 10 of 11 settings.

![Median return of the learner and of 23 versions with the weights given to the wrong factors](../docs/img/learning.svg)

**2. It hardly changes anything.** It agreed with 98% of Paanch's BUYs. The extra stocks it chose beat the average by 0.90% over the next 20 sessions. The ones it dropped beat it by 1.00%.

**3. Its wins and losses come from one event.** After a 20% fall the engine sells everything and waits. All six runs that hit this in 2019 ended behind all sixteen that did not. Paanch hit it at three slippage settings and the learner at three others.

## Two AIs, two answers

Codex and Claude each wrote a learner without seeing the other's code. Codex's best version returned 14.5% a year. Claude's version of the same idea returned 9.2%. Our code reproduces both. This is what each difference does to Codex's version on its own:

| Difference | Codex | Claude | Return a year with only this changed |
| --- | --- | --- | --- |
| Outcome is measured | from the next open | from the close of the review | 13.9% |
| Weights | a gentle lean, 19% to 30% | in proportion to the results, a much stronger lean | 12.5% |
| Weeks to learn from | up to 52 of the last 104 | all past weeks | 15.0% |
| Weeks before November 2016 | left out | used | 13.7% |
| Number of BUYs | can change | forced to match Paanch | 13.5% |

Thirteen more versions with one setting moved gave anything from 11.4% to 15.0%. Some beat Paanch at 10 of 11 settings, and so do some of the wrong-way versions. Picking one of them now would be picking a lucky number.

## What this does not say

It does not prove that learning can never work here. We tried simple learners on four factors that all come from prices. The design years were already well known to us, so none of this counts as a fresh test.

## Files

| File | What it is |
| --- | --- |
| `learner.py` | The learner |
| `experiment.py` | Runs every version. `python -m learning.experiment`, about three minutes, needs the price data |
| `results/runs.csv`, `results/summary.csv` | Every run, and the medians |
| `first_tries/` | The two first scripts as they were run, with their results. They need `pip install xgboost` |

`tests/test_learning.py` checks that the learner never uses an unfinished outcome, that our code gives Codex's numbers, and that nothing in Paanch imports it.
