# A stress test on old prices: 2005 to 2014, with the 2008 crash

Our main data starts in 2015, so it holds no crash as deep as 2008. This folder runs the same frozen rules (`833d0398b406`) and the same brain on ten earlier years. **It is a stress test, not a clean unseen test.** We have now seen these years, dead companies are missing, and the prices needed repairs. The official result of this project stays the first one on 2023 to 2026.

![Growth of Rs 10 lakh from 2005 to 2014. In 2008 the average stock and the NIFTY fall far more than Paanch](../docs/img/crash.svg)

| | January 2008 to March 2009 | A year, 2005 to 2014 | Sharpe ratio | Worst fall |
| --- | --- | --- | --- | --- |
| Paanch | −24.9% | 22.8% | 1.60 | 28.4% |
| The brain alone | −23.3% | 19.9% | 1.43 | 27.1% |
| Both, by vote | −30.5% | 21.8% | 1.58 | 26.8% |
| All 200 stocks equally | −64.8% | 15.8% | 0.70 | 71.2% |
| NIFTY 50 index | −50.8% | | | |
| Paanch, first run | −29.9% | 22.3% | 1.57 | 33.6% |

The first column is one run, at 0.10% slippage. The other three are medians over 11 slippage settings, so the two do not always fit together. The NIFTY index starts on 17 September 2007 in our data and leaves out dividends.

In January 2008 the stops cut the money at work from 66% to 38%. The 20% limit sold the rest after 4 March. A 13-week wait, low market health and more stops then kept most of it in cash: 9% was invested on average until March 2009. The price: in 2009 the average stock came back 131% and Paanch 47%.

## Why there are two runs

We ran it once at 12:54 PM on 28 December 2026. Then Codex reviewed it and found two real faults:

- **The repairs of old prices looked ahead.** A stock on 8 April 2005 could be bought or not, depending on prices from two weeks later. We had written that no trading decision uses later prices. That was wrong.
- **The repairs erased three real crashes**: HUBTOWN in March 2009, GTL in June 2011 and 63MOONS (then Financial Technologies) in August 2013.

The second run judges every day with the prices up to that evening, and leaves crashes alone that a newspaper confirms ([list with sources](confirmed_crashes.csv)). [We wrote down first](../PLAN.md) that we would quote it whatever it showed. The first run is still here, untouched: [`results/`](results/). The second: [`results/again/`](results/again/).

**Do not make much of the difference between −30% and −25%.** It comes from the day the 20% limit was reached: 11 February 2008 in one run, 4 March in the other. Over all 22 runs, with tiny changes in slippage, the loss was between 23% and 30%. That range is the honest answer.

## Does deleting the future change the past?

`python -m before2015.study cut` deletes all prices after a date, prepares everything again and compares.

| Repairs | Dates tried | Scores that changed | Trades that changed |
| --- | --- | --- | --- |
| First version | 5 | 791, by up to 0.5 points or from "no score" to a score | at 1 date |
| Second version | 5 | 134, by up to 0.2 points | none |

The 134 that are left are three Bajaj tickers. Yahoo gives all three the same prices before their split-up in 2008, so rounding decides which one ranks first. It also means Bajaj counts more than once in those years.

One thing still comes from later: Yahoo itself divides old prices by later splits. That does not change returns or scores, and we undo it to know the price really quoted that day.

## What else is wrong with it

- **Companies that left the exchange are missing.** Only stocks that are still listed can be downloaded. Satyam, for example, is not here. That can change both the level of every line and the gap between them, and we do not know by how much.
- **Other repairs may be wrong too.** [`results/again/corrected.csv`](results/again/corrected.csv) lists every one.
- **Costs are today's.** Trading was dearer then.
- **It is one crash.** The next one may look different.

## We tried to break it

- **Is it luck?** We gave the same engine random scores 100 times. Paanch beat 100 of them on return, 100 on Sharpe ratio and 93 on worst fall. The middle one made 11.1% a year with a worst fall of 35%. So much of the protection comes from the stops, the 20% limit and market health, which the random versions have too.
- **Is the lead over equal weight real?** The 90% range for its lead in Sharpe ratio is 0.31 to 1.44. In 2023 to 2026 that range included zero.
- **Did the repaired prices do it?** Without the 96 of 517 stocks that needed a repair, Paanch makes 17.4% a year, Sharpe 1.29, worst fall 38%, and all stocks 14.5%, 0.66 and 72%.
- **A second pair of eyes.** Another Claude compared the 15 most profitable trades of the first run with the raw prices and found no made-up profit. Codex found the two faults above.

These checks were added after the first result was known. The trading rules and the brain were never changed because of them.

## Run it

```bash
python -m before2015.study fetch     # prices from 2003, about 10 minutes
python -m before2015.study cut       # delete the future, compare the past
python -m before2015.study check
```
