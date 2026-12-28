# Plan, written before any backtest was run

Date: 27 Dec 2026. This file is committed before the first result exists. Later changes are added at the bottom, never edited in place.

## Question
Each week, for each large NSE stock: BUY, SELL or STAY OUT, and why?

## Data
- Daily NSE prices, Jan 2015 to 27 Nov 2026, adjusted for splits, bonuses and dividends.
- Universe on any date: the 200 stocks with the highest median traded value over the previous 126 sessions. Uses only past data.
- Known flaw: the source lists only companies that still trade. Failed companies are missing, so raw returns are too high. We compare against baselines that share the same flaw and never quote raw return alone.

## Split
- Development: first valid date in 2016 to 31 Dec 2022. We may look at this as often as we like, and every variant is counted.
- Locked: 1 Jan 2023 to 27 Nov 2026. Run once, after the rules are frozen.

## Five factors (each 0 to 100)
1. Momentum: return from 12 months ago to 1 month ago, divided by volatility.
2. Near high: price divided by its 52-week high.
3. Calm: low 6-month volatility.
4. Volume conviction: over 3 months, share of traded money on up days minus down days.
5. Market health (our own): how healthy the whole market looks from breadth, calm and independence of stocks. This one decides when to stay out.

Factors 1 to 4 are ranked against the other 199 stocks that day. Their plain average is the stock score. Equal weights, because fitting weights is an easy way to fool ourselves.

## Decision
- BUY: score at least 75, at least 3 of the 4 stock factors at 50 or more, and market health at 25 or more.
- SELL: score below 50, stop hit, stock left the universe, or circuit breaker.
- Otherwise STAY OUT (or HOLD if already owned).
- Market health 25 to 50: at most half the money invested. Below 25: no new buys.

## Trading
- Decide at the last close of the week, trade at the next open. Stops are checked every day.
- Capital Rs 10 lakh, at most 15 stocks, at most 8% in one stock, at most 1% of a stock's daily traded value.
- Stop: 3 x ATR below the highest close since entry. Size so that hitting the first stop costs at most 1% of capital.
- Circuit breaker: 20% below peak, sell everything and stop for 13 weeks.
- Target: 1% a month after costs.
- Costs: real delivery charges plus 0.10% slippage on each side.

## What would count as success
On the locked data, after costs: a better Sharpe ratio and a smaller drawdown than an equal-weight portfolio of the same universe, and better than 95% of portfolios that buy random stocks on the same dates. If it fails, we report that it failed.

## Checks for each factor
Remove one factor at a time and rerun. A factor helped only if removing it makes the Sharpe ratio worse.

---
## Change 1 (27 Dec 2026, after the first development run)
First result, Nov 2016 to Dec 2022: 3.9% a year, Sharpe 0.43, worst fall 22%. The equal-weight portfolio: 8.7%, 0.52, 54%. So the first design lost on Sharpe.

Diagnosis: 459 of 536 exits were the 3 x ATR trailing stop, after about 22 days. That is too short for a 12-month trend signal.

Grid to try on development data only. All 24 are counted as trials, plus the first run:
- stop distance 3, 5 or 7 x ATR
- stop trails the price, or stays fixed at entry
- decide weekly or monthly
- market health on or off

How we choose: highest Sharpe ratio on average over its neighbours in the grid, not the single best cell, so that we do not pick a lucky spike.

---
## Change 2 (27 Dec 2026, after the grid)
Chosen by the neighbour rule: 5 x ATR, fixed stop, monthly, market health on.

Two problems found on development data:
1. Timing luck. Moving the decision day by a few sessions moved the Sharpe ratio between 0.49 and 1.10. Fix: four sleeves with a quarter of the money each. Each sleeve decides every fourth week, on a different week. We report the combined result.
2. The Calm factor hurts. Without it the average Sharpe over six start days went from 0.90 to 1.12. Likely reason: position size already shrinks for jumpy stocks, so risk was counted twice.

Calm is rejected. Three candidates to take its place, declared before testing (3 more trials, plus 1 for the version with Calm on sleeves):
- pullback: low return over the last 21 days (short-term reversal)
- smoothness: more up days than down days over 12 months, skipping the last month (small steady gains get noticed late)
- busier: money traded in the last 21 days against the last 126 days (high-volume premium)

Rule: keep the candidate with the highest development Sharpe on sleeves. After that the rules are frozen.

---
## Change 3 (27 Dec 2026): frozen
Development results on sleeves (Sharpe): Calm 0.87, pullback 0.86, smoothness 1.12, busier 0.75. Smoothness takes the fourth slot.

Frozen rules: momentum, near high, smoothness, volume conviction, market health. 5 x ATR fixed stop, four sleeves, each deciding every fourth week.
Development total: 14.7% a year, Sharpe 1.12, worst fall 27%. NIFTY 50 fund: 14.0%, 0.90, 36%.
Portfolio variants tried so far: 29 (1 first run, which is also a grid cell, 24 grid cells, 4 on sleeves, 1 rounding up for safety). Diagnostic runs on start days and factor removal are not counted because nothing was picked by them except rejecting Calm.

Success on the locked data is judged by the three tests written at the top of this file.

---
## Change 4 (27 Dec 2026): a fairer luck test, still before the locked run
The random-stock test in the original plan kept our dates and holding times. That is unfair in our favour: a stock we held for 200 days was held that long because it did not fall. Replaced by random scores run through the full engine, with the same stops, costs and market health. The third success test now reads: the Sharpe ratio beats 95% of 200 random-score runs.

---
## Change 5 (27 Dec 2026): fixes from an independent review, still before the locked run
A reviewer who had not seen our reasoning rebuilt the engine and matched it to the rupee. It also found these problems, all fixed here:
1. Look-ahead: repairing a later demerger changed how large a stock looked in the past, so about 2 of the 200 stocks a day were wrong. Traded value is now measured before repairs.
2. The limits were per sleeve, not for the whole portfolio as this plan says. One stock (ADANIENT) reached 22% of the money. Now one shared book: the 8% limit and the 20% circuit breaker apply to everything. If a stock grows past 8%, the sleeve under review sells its lot. "At most 15 stocks" stays per sleeve, so up to 60 lots.
3. The equal-weight rival paid a flat fee on about 100 tiny trims a month. Removed, which makes that rival harder to beat.
4. The luck test used unrelated random factors. Real ones overlap, so the random ones now overlap as much.
5. The hidden-failure test hit one sleeve only. Now it hits every lot of the dead stock.
6. The rule "3 of 4 factors must agree" could never matter when the average must be 75. Removed.
7. The count of 29 trials left out the runs that led us to reject Calm. We now report the deflated Sharpe ratio for 30, 60 and 100 tries.

Disclosure: we know from the news that ADANIENT fell hard in early 2023, inside the locked years. The 8% limit was already in this plan before any result, and it is a limit for every stock.
Another weakness the reviewer found: with other decision weeks, the first grid would have picked "health off, 7 x ATR" three times out of four. The choice of settings is therefore less certain than Change 2 made it sound.
The recorded variants are in `results/trials.csv`. They were run on the earlier per-sleeve engine.

---
## Change 6 (27 Dec 2026, 10:30 PM): data and accounting corrections AFTER the locked run
The locked run of commit deb0cb6 stands as the original result and is kept in `results/original/`. A second outside review (ChatGPT, working from our summary) raised data questions. Checking them against the data showed real errors. We fix them and rerun both periods. The run is recorded as a second use of the locked years, and both results are reported side by side.

No trading rule, threshold or factor definition is changed. In particular we do not use the better settings visible in the "nearby settings" table.

Corrections:
1. Gap rule. The blanket "over 25% is not real" rule erased a real crash (CG Power, February 2019) and a real rise (IFCI, January 2024). It also missed a fake 20% fall (CONCOR, 1 January 2025). Replaced by a checked list, `data/corporate_actions.csv`. A gap that is not on the list is treated as real.
2. Cause of several fake gaps: Yahoo applies some bonuses and splits from 1 January of the year instead of the real date (Trent, Motilal Oswal, CONCOR, Paras Defence).
3. 18 March 2025 was a real session. Yahoo's daily file holds copies of the previous close, so we had dropped it. Rebuilt from Yahoo's hourly prices. Its volume is left empty.
4. Rupees traded now use prices without dividends taken out, so future dividends cannot change which stocks were large.
5. Circuit limits. We used to block every order when a stock was locked at one price all day. Now a stock locked at the lower limit can be bought but not sold, and one locked at the upper limit can be sold but not bought. The old rule spared us purchases of falling stocks.
6. Monthly statistics left out the first month of each period.

Added, for information only: a momentum-only version, an equal-weight portfolio with our exact cash level, a fixed-trades cost test, factor overlap, and 1,000 random runs instead of 200.

### Result of the corrected runs
Locked years: 18.2% a year, Sharpe 1.26, worst fall 22.3% (first run: 18.1%, 1.26, 24.2%). Development years: 14.7%, 1.15, 23.8% (before: 13.7%, 1.08, 20.7%).

The failed test (smaller fall than equal weight) would now pass by 0.4 points. We keep the score of the first run, 2 of 3.

New information: momentum alone beat the five-factor system in the locked years on return and Sharpe ratio (26.7%, 1.43, worst fall 29.1%) and lost to it in the development years (13.9%, 0.94). We do not switch, because that would be choosing a rule by looking at the locked years.

---
## Change 7 (27 Dec 2026, 11:55 PM): share counts used prices rewritten by the future
Found by a third outside review (ChatGPT Codex, working on the code). It removed all prices after December 2024 and ran 2023 to 2024 again. Every factor score was the same, but the portfolio ended Rs 5,266 apart. We reproduced this to the rupee.

Cause: we buy whole shares, and the number was worked out from corrected prices. Corrected prices carry later splits, dividends and spin-offs back into the past. Example: on 23 January 2023 the engine bought 239 Vedanta shares at Rs 83. The real price that morning was Rs 331, so the same money buys 59. Later dividends and a spin-off in April 2026 had pulled the old price down. Scores, stops and limits are ratios, so they were not affected. Only the rounding to whole shares was.

Fix: the number of shares now comes from the price quoted on the exchange that day.
- Splits up to today, not up to the end of the test, are saved in `data/splits.csv`. Bosch (December 2026) and Tech Mahindra (30 November 2026) split after our test ends, but had already changed every old price in our file.
- Yahoo lists only one of two events when a split and a bonus fall on the same day. Real NSE prices move in fixed steps of Rs 0.05, so a wrong ratio is easy to see. Ten missing ratios were found this way and added to `data/corporate_actions.csv`.
- Check: from November 2016 to May 2024, 92% of the rebuilt prices of top-200 stocks sit on the Rs 0.05 steps.
- Limit: for 38 stocks Yahoo also mixed spin-offs or rights issues into old prices without giving a ratio, so their quoted price is approximate. Moving those prices by up to 25% changes the development return by less than 1 point a year.
- Side effect: a stock that costs more than about Rs 20,000 a share, such as Bosch, cannot be bought with Rs 10 lakh split this many ways. That is true in real life as well.

New test: rewrite the past with later splits and dividends, and require every order to stay the same, share for share. The old engine fails it. On the real data, cutting the future off at six different dates now changes the portfolio by Rs 0.

No trading rule, threshold or factor changes. Both periods are run again, and the run is recorded as a third use of the locked years. The score stays the one from the first run, 2 of 3.

The same review asked whether the assumptions behind the rivals change the comparison. They do not. Trading the equal-weight rival at the next open instead of the close moves it by 0.1 points a year. Charging it the flat fee, or paying us 6% on idle cash, would both help us, so we leave them out.

### Result of the third run
Locked years: 19.2% a year, Sharpe 1.32, worst fall 21.9% (second run: 18.2%, 1.26, 22.3%; first run: 18.1%, 1.26, 24.2%). Development years: 14.5%, 1.13, 25.1% (before: 14.7%, 1.15, 23.8%).

This is not an improvement. Eleven copies of the system that differ by 0.01% in slippage made from 15.0% to 19.2% a year in the locked years. Our run is the highest of them. The middle one made 17.8%, Sharpe 1.25, worst fall 23.7%, which is where the first run was. The middle numbers are now shown next to ours everywhere.

Momentum alone still beats the five factors in the locked years (25.7%, 1.39, worst fall 30.1%) and still loses in the development years (13.4%, 0.92). The rules stay as they are, and so does the score: 2 of 3.

---
## Change 8 (28 Dec 2026, 8:25 AM): corrections from the second Codex review
We checked every number in the review ourselves. All of those we could test were right.

One fix in the engine:
- **Money tied up by an order that cannot fill.** All orders are sent before the open. If a stock was stuck at its upper limit all day, the engine skipped that order and gave its money to the next one at the same open. It knew this only from the rest of the day. Now that money stays tied up for the morning. Before rerunning we checked the effect: the daily portfolio value does not change by a single rupee in either period. We only have daily prices, so whether an order filled is still judged from the whole day. It no longer decides anything else.

Fixes outside the engine:
- **The dashboard disagreed with the engine 475 times out of 210,000**, because it rounded scores to whole numbers before deciding. It now keeps scores exact and rounds only what it shows. A new test compares every real week with the engine: no disagreements.
- Reasons such as "score fell to 50, below 50" now say 49.8.
- We called the middle values of 11 runs "the middle run". The return and the fall came from two different runs. They are now called median values, and we no longer tell anyone what to expect.

Wording that was stronger than the code:
- **Market health.** We said that below 50 at most half the money is invested. In fact each quarter is cut to half at its own review, so the whole portfolio comes down over up to four weeks. On 23 January 2026 health was 46 and 95% was invested. After 20 of 72 low-health reviews, more than half was still invested the next day.
- **8% in one stock** is a limit when buying, and a stock above it is sold at its next review. In between it can grow: the highest was 9.05%, and it was above 8% on 140 days.
- **1% planned risk** is worked out from the evening's closing price. When the open is cheaper we get more shares, so 14 of 483 lots risked slightly more, 1.05% at most. We leave this as it is: enforcing it at the open would change the trades and mean another set of locked results, for a twentieth of a percent.
- **20% trigger.** After the 13-week wait the count starts again from the new level. The system sold everything on 8 April 2025, 20.2% down, started buying again on 21 July and reached 21.9% below the old peak on 8 August.
- "No trading rule changed" was too broad. No factor, weight, threshold or limit has changed since the first locked run. How prices, turnover and orders are handled has.

Kept, and now stated: the depository fee is charged for each sleeve's sale, while a broker such as Zerodha charges once per stock per day, so ours is too high by about Rs 4,800 in 2023 to 2026. The equal-weight return is measured after its first purchase costs, which flatters it by 0.07 points a year.

New question for both periods, chosen by the reviewer: do simpler versions beat us at all 11 slippage settings, or only at one? This can no longer change the rules.

Both periods are run again. The run is recorded as the fourth use of the locked years. The score stays 2 of 3.

### Result of the fourth run
Nothing moved: 19.2% a year, Sharpe 1.32, worst fall 21.9% in the locked years, 14.5%, 1.13 and 25.1% in the development years, the same as the third run.

Simpler versions, at 11 slippage settings each. "Better" means better than all five at the same setting.

| | 2016 to 2022: better return, better Sharpe | 2023 to 2026: better return, better Sharpe |
| --- | --- | --- |
| Momentum only | 3 of 11, 0 of 11 | 11 of 11, 11 of 11 |
| Momentum and market health | 0 of 11, 0 of 11 | 11 of 11, 11 of 11 |
| Without volume conviction | 3 of 11, 7 of 11 | 11 of 11, 11 of 11 |
| Without market health | 3 of 11, 0 of 11 | 11 of 11, 1 of 11 |

Market health is the factor with the clearest case: without it the return is higher in the locked years, but the Sharpe is worse and the fall is deeper. Volume conviction has the weakest: it did not clearly help even in the years we designed on. In a next version it would be the first to go, tested on years nobody has seen.

---
## Experiment (28 Dec 2026, 10:30 AM): weights that learn. No change to the rules
ChatGPT proposed letting the factor weights learn from past outcomes. Codex and Claude each tried it on 2016 to 2022. The locked years were not used, and this is not a fifth run.

Codex's best version returned 14.5% a year against 14.4% for equal weights, better at 7 of 11 slippage settings. Claude's returned 9.2%. We then gave Codex's learned weights to the wrong factors in all 23 possible ways, and 9 of those did better than the real one. So the small win is not learning. XGBoost lost at every setting.

Nothing in Paanch changes. The code, every run and the reasons are in [`learning/`](learning/README.md).

---
## The brain (28 Dec 2026, 11:20 AM): written before it saw the held-back years
Harshit asked for a part that learns from its own mistakes. This is what we built, how it did on 2016 to 2022, and what we will report from 2023 to 2026. It is an addition. The official system, its rules and its score of 2 of 3 do not change, whatever comes out.

**What it is.** A brain that starts empty. It gets none of Paanch's rules, only the same four scores. Every week it stores all 200 stocks whose next 20 sessions have finished, bought or not. To judge a stock today it recalls the 2% most similar memories and expects the same again. It says BUY to as many stocks as Paanch does, so only the choice of stocks differs. It grades its own old guesses every week. Next to Paanch it gets a share of the vote in line with its grades over the last year.

**What we tried first, all on 2016 to 2022.** About 75 versions of eight ideas. None of the first seven found anything that beat Paanch:
1. Remember past BUYs and warn when a new one looks like the bad ones: no better than scrambled memories.
2. The same with market conditions instead of stocks.
3. Learn a list of 17 simple lessons, such as "jumpy stocks" or "too many from one sector".
4. Predict which stocks will hit their stop.
5. Boosted trees on 52 inputs from UpCrest: slightly better ranking, smaller falls, lower return.
6. Cut the money invested when recent swings are large.
7. Learn how wide the range of outcomes is. It did learn that our BUYs fall less and rise more than the textbook says, but the gain was tiny.
8. Start empty and learn from every stock. This one learns, so we kept it. We tried recalling 200, 400 and 1,000 memories, then 1%, 2% and 5% of them. They gave 7.5% to 10.4% a year. We took 2%, the middle one.

**Result on 2016 to 2022**, medians over 11 slippage settings: brain alone 9.2% a year, Sharpe 0.77, worst fall 26.4%. Team 13.1%, 1.06, 21.7%. Paanch 14.4%, 1.13, 24.8%. The brain beats 20 of 20 brains with scrambled memories on return and 19 of 20 on Sharpe. So it does learn, and it does not beat rules built on decades of research.

**What happens next.** This text and the code are committed first. Then `python -m brain.study final` runs once on 2023 to 2026, the fifth use of those years. We report the brain and the team against Paanch at 11 settings and against 20 scrambled brains, and change nothing afterwards. We already know how Paanch and its simpler versions did in these years, so this is not a clean test. We expect the brain to stay behind Paanch and the team to end close to it.

### Result of the brain's one run on 2023 to 2026
Medians over 11 slippage settings: brain alone 16.6% a year, Sharpe 1.19, worst fall 19.8%. Team 16.5%, 1.13, 24.3%. Paanch 17.8%, 1.25, 23.7%. The brain was behind on return at all 11 settings, ahead on Sharpe at 2, and had the smaller worst fall at all 11. Its average grade was 0.023 against 0.020 for Paanch.

Against 20 scrambled brains it won 20 on return and 19 on Sharpe. Their best made 13.2%, ours 14.2% in the main run. In 2016 to 2022 that was much closer: 9.1% against 9.2%.

We expected the brain to stay behind, and it did, by less than before. We expected the team to end close to Paanch. It was 1.3 points behind, so the vote did not help. Adding the later years changed none of the 317 grades from before 2023. Nothing was changed after this run.

An independent check afterwards found no look-ahead and no wrong number, but claims in our documents that were too strong, and three deliberate bugs that our tests let through. We rewrote the claims and added tests. The brain itself did not change.

One line above was also too neat. We wrote that none of the first seven ideas beat Paanch. One version of idea 6 did on two of three measures: with market health taken out and the money cut when swings are large, it made 16.3% a year on 2016 to 2022, with a better return and a smaller worst fall at 11 of 11 settings, and a better Sharpe ratio at 4. We did not keep it. It was one of eight versions, the seven others did worse, and it would have replaced our own fifth factor. (The heading above says 11:20 AM. The commit that froze the brain is from 11:14, before the run.)

---
## The 2008 test (28 Dec 2026, 12:40 PM): written before the old prices were looked at
Harshit asked why the project shows only recent events, and what about 2008. Our data starts in 2015, so we could not answer. Yahoo has NSE prices from 2003. Nothing in this project has used any price from before 2015, so the years 2005 to 2014 are new to the rules, to their numbers and to the brain. That makes this the cleanest test we have, and also the harshest: it holds the worst crash in modern Indian history.

**What runs.** The same frozen code: rules `833d0398b406`, and the brain as committed. Start 1 January 2005, two years after the first price, because the factors need that much history. End 31 December 2014. The brain starts empty again in 2005.

**What we report, whatever it is.** Paanch, the brain and all 200 stocks equally, at 11 slippage settings, and what happened from January 2008 to March 2009. The NIFTY index for comparison, from the day Yahoo has it.

**What we know is wrong with it.**
- Only companies that are still listed today can be downloaded. The ones that died are missing, and 2008 killed many. This flatters every line, the rivals too. So the comparison between lines means more than the level.
- Old prices on Yahoo are less clean. Overnight jumps of more than 25% in stocks we could trade will be listed. A fall that matches a simple split or bonus ratio, such as 1/2, 1/5 or 1/10, is treated as one. Everything else is left alone, crashes included. This rule is fixed now, before we see a result.
- We use today's costs. Trading was dearer then.

Nothing will be changed because of the result.

**Changed at 12:51 PM, before anything was run.** The old prices are here: 1,137 stocks, 528 of them ever in the top 200, none missing that our 2015 file has. We looked at the prices only, not at any result, and they are dirtier than we thought. Hindustan Zinc "rises" 5,502% in one night, HCC 833% and then falls 90%. Leaving those alone would hand out profits that never existed, so the plan above is not good enough. The full rule is now:
1. A row whose price is more than 50% away from the middle price of the days around it, or that moves more than half within one day, is removed.
2. A fall of more than 25% overnight that matches a simple split ratio and is still there a week later is a split, as planned.
3. Any other overnight move above 50%, up or down, is a demerger or a fault. Nobody gains or loses from it. One exception, because the newspapers confirm it: Unitech, down 51% on 24 October 2008.
4. A fall that such a move undoes within two weeks belongs to the same fault.
5. Four Saturdays with special trading (one in 2010, three in 2012) are removed: Yahoo has 27 stocks or fewer for them. We found these at 12:52, because the first attempt stopped with an error on one of them before it had worked out any result.

Everything else stays, crashes included. After this, every daily move above 30% that is left was read through once. The big ones we recognised are real: the crash days of January and October 2008, IGL in April 2012, United Spirits in November 2012.

**What came out (12:54 PM, run once).** Medians over 11 slippage settings, 2005 to 2014:

| | A year | Sharpe | Worst fall | January 2008 to March 2009 |
| --- | --- | --- | --- | --- |
| Paanch | 22.3% | 1.57 | 33.6% | −29.9% |
| The brain | 20.6% | 1.48 | 27.4% | −23.7% |
| All 200 stocks equally | 16.0% | 0.70 | 71.1% | −64.5% |
| NIFTY 50 index | | | | −50.8% |

Afterwards we tried to break it. 100 runs with random scores: none did as well on return or Sharpe. Without the 157 stocks that needed a repair: 16.2% a year, Sharpe 1.26, worst fall 36%, against 14.0%, 0.65 and 74% for all stocks. So part of the high return hangs on stocks with repaired prices, and we do not use 22.3% as our headline. The headline stays the first result on 2023 to 2026, two tests of three. Nothing was changed. [Details](before2015/README.md).

**A second run, planned at 1:43 PM, before it was run.** Codex reviewed the 2008 test and found two real faults. We reproduced both.
- **The repairs looked ahead.** With prices up to 11 April 2005, MFSL on 8 April counts as a broken price and cannot be traded. With prices up to 29 April it is a split, scores 88.9 and is a BUY. A later price changed an earlier decision. That is look-ahead, and we had written that no trading decision does this. We were wrong.
- **The repairs erased real crashes.** HUBTOWN in March 2009, GTL in June 2011 and 63MOONS (then Financial Technologies) in August 2013. Newspapers of the day confirm all three.

The new rule judges every day with the prices up to that evening: a price that moves more than half in a day is left out, an overnight fall that matches a simple split ratio is a split, any other overnight move of more than half counts as no move. Crashes that a newspaper confirms are listed in `before2015/confirmed_crashes.csv` and stay. `python -m before2015.study cut` deletes the future at five dates and compares.

The first result stays in `before2015/results/`, untouched. The second goes to `before2015/results/again/`. Whatever it shows, better or worse, the documents quote the second from now on and name the first next to it. The trading rules and the brain are the same frozen ones. From now on we call these years a stress test on old prices, not a clean unseen test: we have seen them once, dead companies are missing, and prices needed repairs.

**What came out (1:45 PM).** Medians over 11 slippage settings, 2005 to 2014:

| | A year | Sharpe | Worst fall | January 2008 to March 2009 |
| --- | --- | --- | --- | --- |
| Paanch | 22.8% | 1.60 | 28.4% | −24.9% |
| The brain | 19.9% | 1.43 | 27.1% | −23.3% |
| All 200 stocks equally | 15.8% | 0.70 | 71.2% | −64.8% |

It came out better than the first run, and we do not trust that part. The 20% limit was reached on 4 March 2008 instead of 11 February, and that alone moves the loss by five points. Over the 11 settings of both runs the loss in the crash was between 23% and 30%. That is what we say. Deleting the future now changes no trade at any of five dates. The first version failed at one.
