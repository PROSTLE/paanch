# Paanch: one page

**What it does.** Every week it looks at the 200 most traded NSE stocks and says BUY, SELL or STAY OUT, with a reason. Product: stocks. Market: NSE. Data: daily prices, 2015 to 27 November 2026.

**Design.** Four factors score each stock from 0 to 100 against the others: 12-month momentum, closeness to its 52-week high, smoothness of the climb, and money flowing in. The plain average is the score. Buy at 75, sell below 50. The fifth factor, market health, is our own: a check-up for the whole market from breadth, steadiness and independence, borrowed from engine monitoring. When health is low the system invests half, or stops buying.

**Limits.** 1% of money at risk per stock, 8% in one stock, stop at 5 average daily ranges, everything sold if the portfolio falls 20%. Target: 1% a month.

**Result on locked years (2023 to 2026, run once).** 18.1% a year after costs, Sharpe 1.26, worst fall 24.2%. All 200 stocks equally: 18.1%, 1.07, 22.9%. NIFTY 50 fund: 10.3%, 0.92, 15.2%. We fixed three tests before this run and passed two. We failed "smaller fall than equal weight". Market health helped from 2016 to 2022 but hurt from 2023 to 2026.

**What this does not prove.** The lead over equal weight is within the range of luck. Failed companies are missing from the data, so all returns are too high; one hidden wipe-out a year would cut ours to about 13%. The 20% limit was overshot because prices gap. Small changes to settings move the return by 2 to 4 points.

**Left out, and why.** News and sentiment: no reliable history. Company accounts: we had no data showing when each number became public. Machine learning: equal weights are easier to explain and harder to overfit. Short selling: ordinary delivery trades cannot hold a short overnight. Live trading: outside the rules.

**AI log.** Claude (Anthropic) wrote most of the code, tests and dashboard, did the research and suggested the market health factor. A second AI reviewer rebuilt the engine without seeing the first one's reasoning.

| What AI got wrong | What we changed |
| --- | --- |
| First design sold winners after 22 days: Sharpe 0.43, worse than doing nothing clever | Fixed stop, slower decisions |
| Repairing a later demerger changed which stocks looked large earlier (look-ahead) | Measure size before repairs, with a test |
| Rival portfolio was charged unfair fees, which flattered us | Removed the fees |
| First luck test was too easy, and so was the second | Random scores that overlap like real ones |
| "3 of 4 factors must agree" could never matter | Deleted |
| Blamed our old data file for a wrong Trent price; the error is in Yahoo's data | A rule that removes overnight jumps above 25% |

Rejected: a low-volatility factor that published studies support but our test did not, plus short-term reversal and rising volume.
