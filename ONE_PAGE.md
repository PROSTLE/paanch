# Paanch: one page

**What it does.** Every week it looks at the 200 most traded NSE stocks and says BUY, SELL or STAY OUT, with a reason. Data: daily prices, 2015 to 27 November 2026.

**Design.** Four factors score each stock from 0 to 100 against the others: 12-month momentum, closeness to its 52-week high, smoothness of the climb, and money flowing in. The plain average is the score. Buy at 75, sell below 50. The fifth factor, market health, is our own: a check-up of the whole market from breadth, steadiness and independence, borrowed from engine monitoring. When health is low, each quarter of the money is cut to half at its own review. Below 25, nothing new is bought.

**Limits.** When buying: 1% planned risk per stock, at most 8% in one stock, stop at 5 average daily ranges. A 20% fall from the peak sells everything and waits 13 weeks. Target: 1% a month.

**Result, 2023 to 2026, held back while designing, after costs.**

| | A year | Sharpe | Worst fall |
| --- | --- | --- | --- |
| Paanch | 19.2% | 1.32 | 21.9% |
| Paanch, medians over 11 almost identical slippage settings | 17.8% | 1.25 | 23.7% |
| All 200 stocks equally | 18.1% | 1.07 | 22.7% |
| NIFTY 50 fund | 10.3% | 0.92 | 15.2% |

Our first run (18.1%, 1.26, 24.2%) passed two of three tests fixed beforehand and failed "smaller fall than equal weight". We then fixed errors and ran again. No factor, weight, threshold or limit changed, and the score stays 2 of 3.

**The 2008 crash.** The same frozen rules on 2005 to 2014, years we had never touched, run once. From January 2008 to March 2009 Paanch lost 30%, the average stock 65%, the NIFTY 51%. Worst fall in the ten years: 34%, against 71% for all 200 stocks. It missed much of the 2009 rebound. Companies that died are missing, and old prices needed repairs.

**What went against us.** Momentum with market health beat all five factors at 11 of 11 settings in 2023 to 2026, after losing at 11 of 11 in 2016 to 2022. Switching after seeing the held-back years would be cheating. Volume conviction is our weakest factor.

**What this does not prove.** The lead over equal weight is within the range of luck. Failed companies are missing from the data; one hidden wipe-out a year would cut our return to about 15%.

**Left out.** News: exchange filings exist, but NSE's terms restrict automated collection and use in simulations. Company accounts: no record of when each number became public. XGBoost and weights that learn: tested on 2016 to 2022 only. XGBoost lost at every setting. The learned weights did no better than the same weights given to the wrong factors. Low volatility, short-term reversal and rising volume: tested and rejected.

**A brain beside it.** It starts empty, stores how every stock turned out, recalls similar cases and grades itself. It beat 20 of 20 copies with scrambled memories on return, so it learned something. In 2023 to 2026, run once, it earned less than the rules at all 11 settings (medians 16.6% and 17.8%). The rules stay in charge.

**AI log.** Claude wrote most of the code, tests and dashboard, did the research and suggested the market health factor. A second AI rebuilt the engine and got the same result. ChatGPT and Codex reviewed the work four times.

| What AI got wrong | What we changed |
| --- | --- |
| First design sold winners after 22 days: Sharpe 0.43 | Fixed stop, slower decisions |
| "Any overnight jump above 25% is fake." It erased a real 32% crash | A checked list of events |
| Later splits and dividends leaked into past decisions | Uses the price quoted that day. Deleting the future now changes nothing |
| The dashboard rounded scores: 475 wrong answers in 210,000 | Exact scores, tested on every week |
| Rival and luck tests were too easy on us | Made both harder |
