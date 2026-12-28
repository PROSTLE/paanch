# Backtest report

All numbers are after costs and come from the files in `results/`. Rebuild with `python run.py report`.


## Did it pass? 2 of 3

We set the first two tests before the first backtest. The third was made stricter later, before the locked run (Change 4 in PLAN.md). The score comes from the first locked run only. After the errors were fixed, the second test would pass by a hair. We do not count that: it is a second look at the same years, and the gap is far smaller than the noise.

| Test | First run | Numbers | After corrections |
| --- | --- | --- | --- |
| Better Sharpe ratio than all 200 stocks equally | passed | 1.26 against 1.07 | 1.32 against 1.07 |
| Smaller largest drawdown than all 200 stocks equally | **failed** | -24.2% against -22.9% | -21.9% against -22.7% |
| Better Sharpe ratio than 95% of random-score runs | passed | better than 97% of 200 | better than 98% of 1000 |


## First run and corrected results

The locked years were run once with the frozen rules. Outside reviews then led us to errors in the price data and the order rules (Change 6 in PLAN.md) and in how share counts were worked out (Change 7). A last fix to the order rules changed nothing (Change 8). No factor, weight, threshold or limit changed at any point. We ran again each time, so Paanch has used the locked years four times. The brain in `brain/` used them once more. The differences between the versions are no larger than the noise described below.

| Years | Version | Paanch a year | Sharpe | Largest drawdown | Equal weight a year | Sharpe | Largest drawdown |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023 to 2026 | 1. first run | 18.1% | 1.26 | -24.2% | 18.1% | 1.07 | -22.9% |
| 2023 to 2026 | 2. price data corrected | 18.2% | 1.26 | -22.3% | 18.1% | 1.07 | -22.7% |
| 2023 to 2026 | 3. whole shares at real prices | 19.2% | 1.32 | -21.9% | 18.1% | 1.07 | -22.7% |
| 2023 to 2026 | 4. unfilled orders keep their money | 19.2% | 1.32 | -21.9% | 18.1% | 1.07 | -22.7% |
| 2016 to 2022 | 1. first run | 13.7% | 1.08 | -20.7% | 11.2% | 0.63 | -50.8% |
| 2016 to 2022 | 2. price data corrected | 14.7% | 1.15 | -23.8% | 11.1% | 0.63 | -50.8% |
| 2016 to 2022 | 3. whole shares at real prices | 14.5% | 1.13 | -25.1% | 11.1% | 0.63 | -50.8% |
| 2016 to 2022 | 4. unfilled orders keep their money | 14.5% | 1.13 | -25.1% | 11.1% | 0.63 | -50.8% |


## Locked years, held back while designing: 2023-01-02 to 2026-11-27

|  | Return a year | Sharpe | Sharpe above 6% cash | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- | --- |
| Paanch | 19.2% | 1.32 | 0.90 | -21.9% | 55% |
| NIFTY 50 fund, buy and hold | 10.3% | 0.92 | 0.40 | -15.2% | 53% |
| All 200 stocks, equal weight | 18.1% | 1.07 | 0.73 | -22.7% | 55% |
| Equal weight, with our cash level | 12.4% | 1.03 | 0.54 | -18.5% | 45% |

**Read our row with care.** We ran the system at 11 slippage settings, 0.01% apart. The return went from 15.0% to 19.2% a year. The median return is 17.8%, the median Sharpe 1.25 and the median largest drawdown -23.7%. Our setting, 19.2%, came out above 10 of the other 10. The medians say more about the rules than that one run. They are not a forecast.


### Do we need all five?

Medians over the same 11 slippage settings, and how often each version did better than all five. The 11 settings share the same prices, so they are not 11 independent tests.

|  | Return a year | Sharpe | Largest drawdown | Better return | Better Sharpe | Smaller drawdown |
| --- | --- | --- | --- | --- | --- | --- |
| All five factors | 17.8% | 1.25 | -23.7% |  |  |  |
| Momentum only | 25.7% | 1.39 | -30.1% | 11 of 11 | 11 of 11 | 0 of 11 |
| Momentum and market health | 22.7% | 1.44 | -22.3% | 11 of 11 | 11 of 11 | 6 of 11 |
| Without volume conviction | 20.5% | 1.43 | -19.9% | 11 of 11 | 11 of 11 | 11 of 11 |
| Without market health | 20.5% | 1.20 | -26.3% | 11 of 11 | 1 of 11 | 0 of 11 |

The answer flips between the two periods. Momentum with market health lost to all five on return and Sharpe at every setting in 2016 to 2022, and won at every setting in 2023 to 2026. We saw the second half only after the rules were frozen, so we did not switch. Volume conviction is our weakest factor: it did not clearly help even in the years we designed on.


- Win rate: 49% of 483 trades. Average win 36.6%, average loss -13.0%, average holding time 85 sessions.
- 57 of those trades were still open when the test ended. They are valued at the last close, after selling costs, and hold Rs 321,014 of the profit.
- Money invested on average: 70%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 98.0% of 1000 runs with random scores (average 0.85, best 1.61). p-value 0.021. The random runs were 70% invested with 558 trades on average. This says random scores rarely do as well. It is not the probability that the system has skill.
- Our Sharpe minus All 200 stocks, equal weight: 90% range -0.31 to +0.74. The range includes zero, so this lead is not proven.
- Our Sharpe minus Equal weight, with our cash level: 90% range -0.14 to +0.74. The range includes zero, so this lead is not proven.
- Our Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.24 to +1.13. The range includes zero, so this lead is not proven.
- Best stock: CUPID made 13% of the profit. Never trading it: 17.0% a year, Sharpe 1.19.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 55% of months, average month 1.55% |
| Planned loss on one lot if its stop is hit | 1% of its sleeve's money, worked out the evening before | a cheaper open took 14 of 483 lots above it, 1.05% at most |
| Real loss on one lot | no limit, a price can jump past the stop | worst was 1.3%; 6 of 483 lots lost more than 1.1%, from price gaps past the stop |
| Drawdown that triggers selling everything | 20% from the peak | worst was 21.9%; circuit breaker fired on: 2025-04-07. It sells at the next open. After the 13-week wait it counts from the new level, so the fall from the old peak can go past 20% |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | Equal weight, with our cash level | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- | --- |
| 2023 | 49.6% | 41.9% | 44.9% | 20.2% |
| 2024 | 19.6% | 20.9% | 11.9% | 10.4% |
| 2025 | -3.2% | 7.3% | -1.9% | 11.7% |
| 2026 | 14.4% | 4.1% | -0.9% | -1.1% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.32 | +0.00 | 19.2% | -21.9% |  |
| momentum | 0.99 | -0.33 | 13.7% | -23.5% | helped |
| near high | 1.20 | -0.11 | 18.0% | -25.5% | helped |
| smoothness | 1.20 | -0.11 | 18.2% | -22.1% | helped |
| conviction | 1.43 | +0.11 | 20.8% | -19.9% | hurt |
| market health | 1.18 | -0.14 | 20.3% | -27.1% | helped |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.08 | 14.5% | -25.9% |
| slippage 0.10% each side | 1.32 | 19.2% | -21.9% |
| slippage 0.20% each side | 1.24 | 17.9% | -23.8% |
| slippage 0.30% each side | 1.12 | 15.8% | -23.9% |
| slippage 0.50% each side | 0.99 | 13.3% | -26.3% |
| as chosen | 1.32 | 19.2% | -21.9% |
| stop_atr = 4 | 1.18 | 16.7% | -19.3% |
| stop_atr = 6 | 1.25 | 17.0% | -18.6% |
| buy_score = 70 | 1.32 | 19.2% | -21.9% |
| buy_score = 80 | 1.09 | 14.8% | -25.0% |
| sell_score = 45 | 1.18 | 16.5% | -24.5% |
| sell_score = 55 | 1.29 | 18.6% | -21.8% |
| health_half = 40 | 1.15 | 18.1% | -24.9% |
| health_half = 60 | 1.45 | 18.9% | -16.3% |
| max_weight = 0.06 | 1.22 | 15.7% | -19.5% |
| max_weight = 0.1 | 1.19 | 16.8% | -23.6% |

Higher costs do not always look worse in that table. Tiny changes in price change share counts and which stops are hit, and from there the portfolios drift apart. Two checks:

| Slippage each side, exactly the same trades | Total profit |
| --- | --- |
| 0.00% | Rs 1,005,171 |
| 0.10% | Rs 981,754 |
| 0.20% | Rs 958,337 |
| 0.30% | Rs 934,919 |
| 0.50% | Rs 888,084 |

With the trades held fixed, more slippage always costs more. With trades free to change, moving slippage in steps of 0.01% between 0.05% and 0.15% gives returns anywhere from 15.0% to 19.2% a year. So a difference of that size between two versions means nothing.


### Are these really five different factors?

Average correlation between scores on the same day:

|  | momentum | near high | smoothness | conviction |
| --- | --- | --- | --- | --- |
| momentum | 1.00 | 0.43 | 0.56 | 0.29 |
| near high | 0.43 | 1.00 | 0.35 | 0.35 |
| smoothness | 0.56 | 0.35 | 1.00 | 0.16 |
| conviction | 0.29 | 0.35 | 0.16 | 1.00 |

Of the stocks that qualify with all factors, the share that would not have qualified without this one:

| Factor | Share |
| --- | --- |
| momentum | 18% |
| near high | 16% |
| smoothness | 16% |
| conviction | 15% |
| market health | 12% |

Companies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:

| Wipe-outs a year | Return a year |
| --- | --- |
| 0 | 19.2% |
| 0.5 | 17.0% |
| 1 | 14.6% |
| 2 | 9.8% |
| 4 | -3.3% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023 | -2.0% | -1.9% | 1.2% | 5.8% | 7.9% | 5.5% | 2.7% | 0.5% | 4.7% | -4.2% | 12.5% | 9.7% |
| 2024 | 5.1% | 3.0% | 1.7% | 2.8% | 5.8% | 3.5% | 1.0% | 2.7% | 0.7% | -7.4% | -1.2% | 1.0% |
| 2025 | -9.0% | -2.9% | 0.7% | -1.9% | 0.0% | 0.0% | -1.0% | -1.1% | 2.6% | 5.1% | 3.2% | 1.7% |
| 2026 | -2.3% | 1.7% | -6.8% | 5.3% | 2.8% | 0.8% | 3.4% | 6.2% | -4.5% | 1.5% | 6.4% |  |

## Years we designed on: 2016-11-01 to 2022-12-30

|  | Return a year | Sharpe | Sharpe above 6% cash | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- | --- |
| Paanch | 14.5% | 1.13 | 0.67 | -25.1% | 49% |
| NIFTY 50 fund, buy and hold | 14.0% | 0.90 | 0.53 | -36.3% | 50% |
| All 200 stocks, equal weight | 11.1% | 0.63 | 0.33 | -50.8% | 51% |
| Equal weight, with our cash level | 7.5% | 0.65 | 0.17 | -30.5% | 46% |

**Read our row with care.** We ran the system at 11 slippage settings, 0.01% apart. The return went from 11.2% to 15.5% a year. The median return is 14.4%, the median Sharpe 1.13 and the median largest drawdown -24.8%. Our setting, 14.5%, came out above 7 of the other 10. The medians say more about the rules than that one run. They are not a forecast.


### Do we need all five?

Medians over the same 11 slippage settings, and how often each version did better than all five. The 11 settings share the same prices, so they are not 11 independent tests.

|  | Return a year | Sharpe | Largest drawdown | Better return | Better Sharpe | Smaller drawdown |
| --- | --- | --- | --- | --- | --- | --- |
| All five factors | 14.4% | 1.13 | -24.8% |  |  |  |
| Momentum only | 13.4% | 0.92 | -23.2% | 3 of 11 | 0 of 11 | 7 of 11 |
| Momentum and market health | 10.7% | 0.88 | -27.8% | 0 of 11 | 0 of 11 | 3 of 11 |
| Without volume conviction | 14.0% | 1.12 | -21.2% | 3 of 11 | 7 of 11 | 11 of 11 |
| Without market health | 12.4% | 0.86 | -25.0% | 3 of 11 | 0 of 11 | 5 of 11 |

The answer flips between the two periods. Momentum with market health lost to all five on return and Sharpe at every setting in 2016 to 2022, and won at every setting in 2023 to 2026. We saw the second half only after the rules were frozen, so we did not switch. Volume conviction is our weakest factor: it did not clearly help even in the years we designed on.


- Win rate: 47% of 631 trades. Average win 43.7%, average loss -12.4%, average holding time 102 sessions.
- 45 of those trades were still open when the test ended. They are valued at the last close, after selling costs, and hold Rs 103,779 of the profit.
- Money invested on average: 66%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 100.0% of 1000 runs with random scores (average 0.52, best 1.06). p-value 0.001. The random runs were 60% invested with 754 trades on average. This says random scores rarely do as well. It is not the probability that the system has skill.
- Our Sharpe minus All 200 stocks, equal weight: 90% range -0.07 to +0.98. The range includes zero, so this lead is not proven.
- Our Sharpe minus Equal weight, with our cash level: 90% range +0.07 to +0.93. 
- Our Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.46 to +0.79. The range includes zero, so this lead is not proven.
- Deflated Sharpe ratio, which allows for how many versions we tried: 0.95 counting 30 tries, 0.94 counting 60 tries, 0.92 counting 100 tries. The usual bar is 0.95. It depends on our estimate of how different the tries were.
- Best stock: ADANIENT made 20% of the profit. Never trading it: 11.7% a year, Sharpe 0.96.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 49% of months, average month 1.20% |
| Planned loss on one lot if its stop is hit | 1% of its sleeve's money, worked out the evening before | a cheaper open took 28 of 631 lots above it, 1.04% at most |
| Real loss on one lot | no limit, a price can jump past the stop | worst was 2.7%; 9 of 631 lots lost more than 1.1%, from price gaps past the stop |
| Drawdown that triggers selling everything | 20% from the peak | worst was 25.1%; circuit breaker fired on: 2020-03-12. It sells at the next open. After the 13-week wait it counts from the new level, so the fall from the old peak can go past 20% |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | Equal weight, with our cash level | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- | --- |
| 2016 | -0.8% | -9.5% | 0.6% | -5.3% |
| 2017 | 37.9% | 47.4% | 30.6% | 29.9% |
| 2018 | -10.5% | -14.4% | -13.0% | 4.8% |
| 2019 | 1.8% | -4.4% | -0.9% | 13.1% |
| 2020 | 16.3% | 21.6% | 5.7% | 15.4% |
| 2021 | 64.3% | 42.2% | 33.0% | 26.0% |
| 2022 | -3.4% | 1.1% | -2.0% | 5.5% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.13 | +0.00 | 14.5% | -25.1% |  |
| momentum | 0.83 | -0.30 | 9.9% | -30.3% | helped |
| near high | 1.11 | -0.02 | 14.3% | -24.4% | helped |
| smoothness | 0.90 | -0.23 | 11.2% | -32.5% | helped |
| conviction | 1.07 | -0.07 | 13.3% | -21.2% | helped |
| market health | 0.84 | -0.29 | 12.2% | -25.0% | helped |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.20 | 15.3% | -21.3% |
| slippage 0.10% each side | 1.13 | 14.5% | -25.1% |
| slippage 0.20% each side | 0.85 | 10.2% | -33.6% |
| slippage 0.30% each side | 0.91 | 11.1% | -30.0% |
| slippage 0.50% each side | 0.81 | 9.7% | -33.9% |
| as chosen | 1.13 | 14.5% | -25.1% |
| stop_atr = 4 | 0.85 | 10.6% | -33.2% |
| stop_atr = 6 | 1.11 | 13.0% | -23.6% |
| buy_score = 70 | 1.13 | 14.5% | -25.1% |
| buy_score = 80 | 1.11 | 14.0% | -22.5% |
| sell_score = 45 | 0.89 | 10.7% | -33.6% |
| sell_score = 55 | 1.14 | 14.8% | -21.1% |
| health_half = 40 | 1.00 | 13.2% | -29.7% |
| health_half = 60 | 1.06 | 12.5% | -20.8% |
| max_weight = 0.06 | 1.06 | 12.5% | -21.2% |
| max_weight = 0.1 | 1.26 | 16.6% | -23.2% |

Higher costs do not always look worse in that table. Tiny changes in price change share counts and which stops are hit, and from there the portfolios drift apart. Two checks:

| Slippage each side, exactly the same trades | Total profit |
| --- | --- |
| 0.00% | Rs 1,329,903 |
| 0.10% | Rs 1,301,105 |
| 0.20% | Rs 1,272,307 |
| 0.30% | Rs 1,243,508 |
| 0.50% | Rs 1,185,912 |

With the trades held fixed, more slippage always costs more. With trades free to change, moving slippage in steps of 0.01% between 0.05% and 0.15% gives returns anywhere from 11.2% to 15.5% a year. So a difference of that size between two versions means nothing.


### Are these really five different factors?

Average correlation between scores on the same day:

|  | momentum | near high | smoothness | conviction |
| --- | --- | --- | --- | --- |
| momentum | 1.00 | 0.54 | 0.58 | 0.25 |
| near high | 0.54 | 1.00 | 0.39 | 0.38 |
| smoothness | 0.58 | 0.39 | 1.00 | 0.20 |
| conviction | 0.25 | 0.38 | 0.20 | 1.00 |

Of the stocks that qualify with all factors, the share that would not have qualified without this one:

| Factor | Share |
| --- | --- |
| momentum | 17% |
| near high | 16% |
| smoothness | 16% |
| conviction | 14% |
| market health | 13% |

Companies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:

| Wipe-outs a year | Return a year |
| --- | --- |
| 0 | 14.5% |
| 0.5 | 12.8% |
| 1 | 10.9% |
| 2 | 6.6% |
| 4 | -8.0% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2016 |  |  |  |  |  |  |  |  |  |  | -0.2% | -0.6% |
| 2017 | 4.1% | 3.0% | 3.2% | 4.1% | 0.3% | -0.1% | 7.1% | 3.1% | -0.2% | 2.4% | 0.7% | 5.0% |
| 2018 | 0.9% | -5.1% | -2.6% | 3.8% | 0.6% | -0.9% | 3.1% | 1.6% | -8.8% | -1.0% | -0.9% | -1.0% |
| 2019 | -0.4% | -1.2% | 2.7% | 2.0% | -1.8% | -1.1% | -3.2% | 0.4% | 2.8% | 1.5% | -1.3% | 1.7% |
| 2020 | 3.6% | -3.5% | -11.8% | 0.0% | 0.0% | -0.1% | 2.7% | 2.2% | 8.4% | 1.4% | 8.1% | 5.9% |
| 2021 | 0.8% | 10.5% | 5.5% | 9.4% | 5.5% | 3.8% | 5.1% | 4.8% | 2.1% | 0.7% | -0.3% | 3.5% |
| 2022 | -0.6% | -3.6% | 4.6% | -1.7% | -4.6% | -3.7% | 3.2% | 7.3% | -1.5% | 1.9% | 0.1% | -4.2% |
