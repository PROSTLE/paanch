# Paanch: one page

**What it does.** Every week it looks at the 200 most traded NSE stocks and says BUY, SELL or STAY OUT, with a reason. Product: stocks. Market: NSE. Data: daily prices, 2015 to 27 November 2026.

**Design.** Four factors score each stock from 0 to 100 against the others: 12-month momentum, closeness to its 52-week high, smoothness of the climb, and money flowing in. The plain average is the score. Buy at 75, sell below 50. The fifth factor, market health, is our own: a check-up for the whole market from breadth, steadiness and independence, borrowed from engine monitoring. When health is low the system invests half, or stops buying.

**Limits.** Planned risk of 1% of money per stock, 8% in one stock, stop at 5 average daily ranges. A 20% fall from the peak triggers selling everything. Target: 1% a month.

**Result, 2023 to 2026, held back while designing, after costs.** 19.2% a year, Sharpe 1.32, worst fall 21.9%. This is a lucky run: among 11 near-identical copies the middle one made 17.8%, 1.25 and 23.7%, so expect that. All 200 stocks equally: 18.1%, 1.07, 22.7%. NIFTY 50 fund: 10.3%, 0.92, 15.2%. We hit the monthly target in 55% of months. Our first run passed two of three tests fixed beforehand and failed "smaller fall than equal weight". That first run gave 18.1%, 1.26 and 24.2%. The numbers above come after fixing errors, with no rule changed.

**What went against us.** Momentum alone did better in 2023 to 2026 (25.7% a year, Sharpe 1.39, but a 30.1% fall), though worse in 2016 to 2022. Volume conviction hurt in 2023 to 2026.

**What this does not prove.** The lead over equal weight is within the range of luck. Failed companies are missing from the data; one hidden wipe-out a year would cut our return to about 15%. The 20% trigger was overshot.

**Left out, and why.** News: no reliable history. Company accounts: no record of when each number became public. Machine learning: harder to explain and easier to overfit. Short selling: a delivery trade cannot hold a short overnight. Live trading: outside the rules.

**AI log.** Claude wrote most of the code, tests and dashboard, did the research and suggested the market health factor. A second AI rebuilt the engine independently and got the same result. ChatGPT reviewed our summary, then the code.

| What AI got wrong | What we changed |
| --- | --- |
| First design sold winners after 22 days: Sharpe 0.43 | Fixed stop, slower decisions |
| "Any overnight jump above 25% is fake." This erased a real 32% crash | A checked list of events, each with its evidence |
| Missed a fake 20% fall: Yahoo dates some bonuses 1 January | Added to the list, plus an alarm for unexplained jumps |
| Threw away a real trading day, 18 March 2025 | Rebuilt from hourly prices |
| Later splits and dividends leaked into the past: into which stocks looked large, and into how many shares we bought | Both now use the price quoted that day. Deleting the future changes the result by Rs 0 |
| Rival and luck tests were too easy on us | Made both harder |

Rejected: low volatility, short-term reversal and rising volume.
