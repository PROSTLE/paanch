# 2005 to 2014, with the 2008 crash

Our main data starts in 2015, so it holds no crash as deep as 2008. This folder runs the same frozen rules (`833d0398b406`) and the same brain on ten earlier years that nothing in this project had ever used. What we would run and report was [written down first](../PLAN.md). It was run once.

![Growth of Rs 10 lakh from 2005 to 2014. In 2008 the average stock and the NIFTY fall far more than Paanch](../docs/img/crash.svg)

| | January 2008 to March 2009 | A year, 2005 to 2014 | Sharpe ratio | Worst fall |
| --- | --- | --- | --- | --- |
| Paanch | −29.9% | 22.3% | 1.57 | 33.6% |
| The brain alone | −23.7% | 20.6% | 1.48 | 27.4% |
| Both, by vote | −29.7% | 22.1% | 1.57 | 28.4% |
| All 200 stocks equally | −64.5% | 16.0% | 0.70 | 71.1% |
| NIFTY 50 index | −50.8% | | | |

The first column is the main run, at 0.10% slippage. The other three are medians over 11 slippage settings, so the two do not always fit together. The NIFTY index starts on 17 September 2007 in our data and leaves out dividends.

**What helped.** In January 2008 the stops cut the money at work from 65% to 39%. The 20% limit sold the rest after 11 February. A 13-week wait, low market health and more stops then kept most of it in cash: 13% was invested on average until March 2009.

**What it cost.** The market came back fast in 2009. The average stock made 131%, Paanch 45%.

**What the limit cannot do.** It is meant to stop at 20%. The worst fall was 34%, because some money goes back to work after 13 weeks and lost again.

## Read it with care

- **The companies that 2008 killed are missing.** Only stocks that are still listed can be downloaded. Satyam, for example, is not here. Every line looks better than it was, the rivals too. So the gap between the lines says more than their height.
- **The old prices had faults**, such as a rise of 5,502% in one night. [The rule for repairing them](../PLAN.md) was fixed before the run. [`results/corrected.csv`](results/corrected.csv) lists every repair. To see that a price is wrong, the rule looks at later prices too. No trading decision does.
- **One repair looks wrong.** The rule took the fall of HUBTOWN on 26 March 2009 for a split into two. No split is on record, so it was probably a real crash. Paanch held 22 shares. With the real loss, its −29.9% would be about −30.5%. We left the result as it came out.
- **Costs are today's.** Trading was dearer then.
- **It is one crash.** The next one may look different.

## We tried to break it

- **Is it luck?** We gave the same engine random scores 100 times. Paanch beat all 100 on return and on Sharpe ratio, and 68 of them on worst fall. The middle one made 11.2% a year with a worst fall of 35%. So much of the protection in 2008 comes from the stops, the 20% limit and market health, which the random versions have too. The better return comes from which stocks it picks.
- **Is the lead over equal weight real?** The 90% range for its lead in Sharpe ratio is 0.33 to 1.38. Here zero is outside the range. In 2023 to 2026 it was inside.
- **Did the repaired prices do it?** We threw out every stock that ever needed a repair, 157 of 517. Paanch then makes 16.2% a year, Sharpe 1.26, worst fall 36%, and all stocks 14.0%, 0.65 and 74%. The return shrinks a lot. The smaller fall and the better Sharpe ratio stay.

- **A second pair of eyes.** Another Claude, which had not seen the work, compared the 15 most profitable trades with the raw prices and found no made-up profit. It also worked out the average stock itself: −64.7% in the crash, against our −64.5%.

These checks were added after the result was known. Nothing was changed because of them.

## Run it

```bash
python -m before2015.study fetch     # prices from 2003, about 10 minutes
python -m before2015.study run       # refuses, because result.json exists
python -m before2015.study check
```
