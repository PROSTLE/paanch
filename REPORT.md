# Backtest report

All numbers are after costs and come from the files in `results/`. Rebuild with `python run.py report`.


## Did it pass? 2 of 3

We set the first two tests before the first backtest. The third was made stricter later, before the locked run (Change 4 in PLAN.md). The score comes from the first locked run only. After the data errors were fixed, the second test would pass by a hair. We do not count that: it is a second look at the same years, and the gap is far smaller than the noise.

| Test | First run | Numbers | After corrections |
| --- | --- | --- | --- |
| Better Sharpe ratio than all 200 stocks equally | passed | 1.26 against 1.07 | 1.26 against 1.07 |
| Smaller largest drawdown than all 200 stocks equally | **failed** | -24.2% against -22.9% | -22.3% against -22.7% |
| Better Sharpe ratio than 95% of random-score runs | passed | better than 97% of 200 | better than 96% of 1000 |


## Original and corrected results

The locked years were run once with the frozen rules. An outside review then led us to real errors in the price data and one in the order rules. We fixed those, changed no trading rule, and ran again. That makes the corrected run a second use of the locked years. See Change 6 in PLAN.md.

| Years | Version | Paanch a year | Sharpe | Largest drawdown | Equal weight a year | Sharpe | Largest drawdown |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2023 to 2026 | original | 18.1% | 1.26 | -24.2% | 18.1% | 1.07 | -22.9% |
| 2023 to 2026 | corrected | 18.2% | 1.26 | -22.3% | 18.1% | 1.07 | -22.7% |
| 2016 to 2022 | original | 13.7% | 1.08 | -20.7% | 11.2% | 0.63 | -50.8% |
| 2016 to 2022 | corrected | 14.7% | 1.15 | -23.8% | 11.1% | 0.63 | -50.8% |


## Locked years, held back while designing: 2023-01-02 to 2026-11-27

|  | Return a year | Sharpe | Sharpe above 6% cash | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- | --- |
| Paanch | 18.2% | 1.26 | 0.84 | -22.3% | 55% |
| NIFTY 50 fund, buy and hold | 10.3% | 0.92 | 0.40 | -15.2% | 53% |
| All 200 stocks, equal weight | 18.1% | 1.07 | 0.73 | -22.7% | 55% |
| Equal weight, with our cash level | 12.4% | 1.02 | 0.54 | -18.5% | 45% |

Simpler versions of our own system:

|  | Return a year | Sharpe | Largest drawdown |
| --- | --- | --- | --- |
| All five factors | 18.2% | 1.26 | -22.3% |
| Momentum only | 26.7% | 1.43 | -29.1% |
| Momentum and market health | 21.9% | 1.41 | -23.7% |

In these years momentum alone did better than our five-factor system on return and Sharpe ratio, with a deeper fall. The other factors did not earn their place here. We learned this after the rules were frozen and did not switch.


- Win rate: 49% of 490 trades. Average win 35.3%, average loss -12.9%, average holding time 84 sessions.
- Money invested on average: 70%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 95.9% of 1000 runs with random scores (average 0.85, best 1.55). p-value 0.042. The random runs were 70% invested with 560 trades on average. This says random scores rarely do as well. It is not the probability that the system has skill.
- Our Sharpe minus All 200 stocks, equal weight: 90% range -0.39 to +0.69. The range includes zero, so this lead is not proven.
- Our Sharpe minus Equal weight, with our cash level: 90% range -0.20 to +0.68. The range includes zero, so this lead is not proven.
- Our Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.30 to +1.09. The range includes zero, so this lead is not proven.
- Best stock: CUPID made 14% of the profit. Never trading it: 15.9% a year, Sharpe 1.12.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 55% of months, average month 1.48% |
| Planned loss on one lot if its stop is hit | 1% of its sleeve's money | worst was 1.3%; 4 of 490 lots lost more than 1.1%, from price gaps past the stop |
| Drawdown that triggers selling everything | 20% from the peak | worst was 22.3%; circuit breaker fired on: 2025-04-07 |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | Equal weight, with our cash level | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- | --- |
| 2023 | 50.1% | 41.9% | 44.9% | 20.2% |
| 2024 | 19.0% | 20.9% | 11.7% | 10.4% |
| 2025 | -3.1% | 7.3% | -2.1% | 11.7% |
| 2026 | 10.8% | 4.1% | -0.5% | -1.1% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.26 | +0.00 | 18.2% | -22.3% |  |
| momentum | 1.00 | -0.26 | 13.8% | -23.5% | helped |
| near high | 1.25 | -0.01 | 18.8% | -25.5% | made no real difference |
| smoothness | 1.12 | -0.14 | 16.6% | -24.2% | helped |
| conviction | 1.35 | +0.09 | 19.4% | -22.2% | hurt |
| market health | 1.25 | -0.01 | 21.6% | -25.4% | made no real difference |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.19 | 16.8% | -24.1% |
| slippage 0.10% each side | 1.26 | 18.2% | -22.3% |
| slippage 0.20% each side | 1.24 | 17.7% | -22.1% |
| slippage 0.30% each side | 1.15 | 16.2% | -24.5% |
| slippage 0.50% each side | 1.10 | 15.4% | -25.0% |
| as chosen | 1.26 | 18.2% | -22.3% |
| stop_atr = 4 | 1.24 | 17.8% | -19.6% |
| stop_atr = 6 | 1.08 | 14.2% | -25.3% |
| buy_score = 70 | 1.26 | 18.2% | -22.3% |
| buy_score = 80 | 1.30 | 18.7% | -22.0% |
| sell_score = 45 | 1.26 | 17.9% | -24.5% |
| sell_score = 55 | 1.23 | 17.6% | -24.6% |
| health_half = 40 | 1.19 | 18.8% | -24.8% |
| health_half = 60 | 1.37 | 17.9% | -15.4% |
| max_weight = 0.06 | 1.19 | 15.5% | -21.6% |
| max_weight = 0.1 | 1.29 | 18.8% | -22.0% |

Higher costs do not always look worse in that table. Tiny changes in price change share counts and which stops are hit, and from there the portfolios drift apart. Two checks:

| Slippage each side, exactly the same trades | Total profit |
| --- | --- |
| 0.00% | Rs 940,913 |
| 0.10% | Rs 917,490 |
| 0.20% | Rs 894,067 |
| 0.30% | Rs 870,644 |
| 0.50% | Rs 823,798 |

With the trades held fixed, more slippage always costs more. With trades free to change, moving slippage in steps of 0.01% between 0.05% and 0.15% gives returns anywhere from 16.6% to 18.5% a year. So a difference of that size between two versions means nothing.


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
| 0 | 18.2% |
| 0.5 | 16.0% |
| 1 | 13.5% |
| 2 | 8.5% |
| 4 | -4.8% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023 | -2.0% | -1.9% | 1.2% | 5.8% | 8.0% | 5.5% | 2.8% | 0.6% | 4.6% | -4.2% | 12.7% | 9.7% |
| 2024 | 5.1% | 3.4% | 1.6% | 2.9% | 5.9% | 3.9% | 0.7% | 2.6% | 0.4% | -7.2% | -2.1% | 1.0% |
| 2025 | -8.6% | -3.2% | 1.0% | -2.0% | 0.0% | 0.0% | -1.0% | -1.1% | 2.7% | 4.8% | 3.6% | 1.5% |
| 2026 | -2.0% | 1.0% | -6.8% | 4.7% | 1.5% | 0.8% | 3.9% | 5.2% | -3.7% | 1.0% | 5.4% |  |

## Years we designed on: 2016-11-01 to 2022-12-30

|  | Return a year | Sharpe | Sharpe above 6% cash | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- | --- |
| Paanch | 14.7% | 1.15 | 0.68 | -23.8% | 50% |
| NIFTY 50 fund, buy and hold | 14.0% | 0.90 | 0.53 | -36.3% | 50% |
| All 200 stocks, equal weight | 11.1% | 0.63 | 0.33 | -50.8% | 51% |
| Equal weight, with our cash level | 7.5% | 0.65 | 0.17 | -30.7% | 46% |

Simpler versions of our own system:

|  | Return a year | Sharpe | Largest drawdown |
| --- | --- | --- | --- |
| All five factors | 14.7% | 1.15 | -23.8% |
| Momentum only | 13.9% | 0.94 | -23.6% |
| Momentum and market health | 10.6% | 0.87 | -29.3% |

- Win rate: 47% of 631 trades. Average win 44.3%, average loss -12.6%, average holding time 102 sessions.
- Money invested on average: 66%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 100.0% of 1000 runs with random scores (average 0.52, best 1.12). p-value 0.001. The random runs were 61% invested with 758 trades on average. This says random scores rarely do as well. It is not the probability that the system has skill.
- Our Sharpe minus All 200 stocks, equal weight: 90% range -0.06 to +1.00. The range includes zero, so this lead is not proven.
- Our Sharpe minus Equal weight, with our cash level: 90% range +0.08 to +0.94. 
- Our Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.45 to +0.82. The range includes zero, so this lead is not proven.
- Deflated Sharpe ratio, which allows for how many versions we tried: 0.96 counting 30 tries, 0.94 counting 60 tries, 0.93 counting 100 tries. The usual bar is 0.95. It depends on our estimate of how different the tries were.
- Best stock: TATAELXSI made 19% of the profit. Never trading it: 14.5% a year, Sharpe 1.12.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 50% of months, average month 1.22% |
| Planned loss on one lot if its stop is hit | 1% of its sleeve's money | worst was 2.7%; 10 of 631 lots lost more than 1.1%, from price gaps past the stop |
| Drawdown that triggers selling everything | 20% from the peak | worst was 23.8%; circuit breaker fired on: 2020-03-12 |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | Equal weight, with our cash level | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- | --- |
| 2016 | -0.8% | -9.5% | 0.6% | -5.3% |
| 2017 | 40.6% | 47.4% | 30.9% | 29.9% |
| 2018 | -9.8% | -14.4% | -13.3% | 4.8% |
| 2019 | 3.5% | -4.4% | -1.1% | 13.1% |
| 2020 | 16.2% | 21.6% | 6.0% | 15.4% |
| 2021 | 61.4% | 42.2% | 32.8% | 26.0% |
| 2022 | -4.6% | 1.1% | -1.9% | 5.5% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.15 | +0.00 | 14.7% | -23.8% |  |
| momentum | 1.01 | -0.14 | 12.7% | -25.3% | helped |
| near high | 1.12 | -0.03 | 14.2% | -21.7% | helped |
| smoothness | 0.89 | -0.25 | 11.2% | -32.0% | helped |
| conviction | 1.18 | +0.03 | 14.9% | -21.4% | hurt |
| market health | 0.87 | -0.28 | 12.6% | -25.1% | helped |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.19 | 15.3% | -20.8% |
| slippage 0.10% each side | 1.15 | 14.7% | -23.8% |
| slippage 0.20% each side | 1.16 | 15.1% | -23.6% |
| slippage 0.30% each side | 1.00 | 12.5% | -29.4% |
| slippage 0.50% each side | 0.92 | 11.5% | -34.2% |
| as chosen | 1.15 | 14.7% | -23.8% |
| stop_atr = 4 | 1.03 | 13.6% | -25.2% |
| stop_atr = 6 | 1.18 | 14.2% | -22.2% |
| buy_score = 70 | 1.15 | 14.7% | -23.8% |
| buy_score = 80 | 1.10 | 13.9% | -21.5% |
| sell_score = 45 | 0.93 | 11.4% | -33.8% |
| sell_score = 55 | 1.10 | 14.3% | -21.9% |
| health_half = 40 | 0.99 | 13.0% | -29.6% |
| health_half = 60 | 1.05 | 12.4% | -20.3% |
| max_weight = 0.06 | 1.06 | 12.3% | -20.9% |
| max_weight = 0.1 | 1.18 | 15.3% | -21.9% |

Higher costs do not always look worse in that table. Tiny changes in price change share counts and which stops are hit, and from there the portfolios drift apart. Two checks:

| Slippage each side, exactly the same trades | Total profit |
| --- | --- |
| 0.00% | Rs 1,358,701 |
| 0.10% | Rs 1,329,004 |
| 0.20% | Rs 1,299,308 |
| 0.30% | Rs 1,269,611 |
| 0.50% | Rs 1,210,218 |

With the trades held fixed, more slippage always costs more. With trades free to change, moving slippage in steps of 0.01% between 0.05% and 0.15% gives returns anywhere from 13.9% to 15.9% a year. So a difference of that size between two versions means nothing.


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
| 0 | 14.7% |
| 0.5 | 12.9% |
| 1 | 11.1% |
| 2 | 6.6% |
| 4 | -9.2% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2016 |  |  |  |  |  |  |  |  |  |  | -0.3% | -0.6% |
| 2017 | 4.1% | 2.9% | 3.2% | 4.1% | 0.4% | -0.2% | 6.8% | 3.2% | 0.4% | 3.3% | 1.4% | 5.2% |
| 2018 | 1.0% | -4.7% | -3.1% | 4.7% | -0.1% | -0.8% | 2.9% | 1.9% | -8.7% | -1.0% | -0.9% | -0.6% |
| 2019 | 0.1% | -1.4% | 2.7% | 1.9% | -1.7% | -0.7% | -3.4% | 0.6% | 3.3% | 1.7% | -1.4% | 2.0% |
| 2020 | 3.2% | -3.5% | -11.7% | 0.0% | 0.0% | -0.1% | 2.7% | 2.3% | 8.6% | 1.3% | 8.1% | 5.9% |
| 2021 | 0.6% | 10.6% | 5.8% | 9.3% | 5.8% | 3.1% | 5.0% | 4.5% | 2.4% | 0.4% | -1.0% | 3.0% |
| 2022 | -0.7% | -3.3% | 4.5% | -1.1% | -4.5% | -3.8% | 2.7% | 7.3% | -2.3% | 2.2% | -0.1% | -4.6% |
