# Backtest report

All numbers are after costs and come from the files in `results/`. Rebuild with `python run.py report`.


## Did it pass? 2 of 3

We set the first two tests before the first backtest. The third was made stricter later, before the locked run (Change 4 in PLAN.md). All were judged once, on the locked years.

| Test | Result | Numbers |
| --- | --- | --- |
| Better Sharpe ratio than all 200 stocks equally | passed | 1.26 against 1.07 |
| Smaller largest drawdown than all 200 stocks equally | **failed** | -24.2% against -22.9% |
| Better Sharpe ratio than 95% of random-score runs | passed | better than 97% |


## Locked years, never looked at while designing: 2023-01-02 to 2026-11-27

|  | Return a year | Sharpe | Sharpe above 6% cash | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- | --- |
| Paanch | 18.1% | 1.26 | 0.84 | -24.2% | 57% |
| NIFTY 50 fund, buy and hold | 10.3% | 0.92 | 0.40 | -15.2% | 54% |
| All 200 stocks, equal weight | 18.1% | 1.07 | 0.72 | -22.9% | 57% |

- Win rate: 49% of 494 trades. Average win 34.8%, average loss -12.6%, average holding time 83 sessions.
- Money invested on average: 71%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 97% of 200 runs with random scores (average 0.81, best 1.55).
- Our Sharpe minus All 200 stocks, equal weight: 90% range -0.39 to +0.69. The range includes zero, so this lead is not proven.
- Our Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.31 to +1.06. The range includes zero, so this lead is not proven.
- Best stock: CUPID made 14% of the profit. Never trading it: 15.8% a year, Sharpe 1.12.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 57% of months, average month 1.55% |
| Largest loss on one lot | 1% of its sleeve's money | worst was 1.5%; 6 of 494 lots lost more than 1.1%, from price gaps past the stop |
| Largest total loss | 20% from the peak | worst was 24.2%; circuit breaker fired on: 2025-04-04 |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- |
| 2023 | 48.2% | 42.5% | 20.2% |
| 2024 | 22.8% | 20.7% | 10.4% |
| 2025 | -5.2% | 6.6% | 11.7% |
| 2026 | 10.9% | 4.4% | -1.1% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.26 | +0.00 | 18.1% | -24.2% |  |
| momentum | 1.01 | -0.25 | 13.8% | -23.9% | helped |
| near high | 1.26 | -0.00 | 19.0% | -27.4% | made no real difference |
| smoothness | 1.14 | -0.12 | 17.1% | -23.9% | helped |
| conviction | 1.28 | +0.02 | 18.0% | -22.3% | hurt |
| market health | 1.32 | +0.06 | 22.9% | -24.2% | hurt |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.16 | 16.3% | -24.3% |
| slippage 0.10% each side | 1.26 | 18.1% | -24.2% |
| slippage 0.20% each side | 1.17 | 16.4% | -24.7% |
| slippage 0.30% each side | 1.06 | 14.5% | -25.3% |
| slippage 0.50% each side | 1.11 | 15.3% | -24.8% |
| as chosen | 1.26 | 18.1% | -24.2% |
| stop_atr = 4 | 1.03 | 13.9% | -24.8% |
| stop_atr = 6 | 1.14 | 14.9% | -24.8% |
| buy_score = 70 | 1.26 | 18.1% | -24.2% |
| buy_score = 80 | 1.32 | 19.0% | -22.2% |
| sell_score = 45 | 1.16 | 15.9% | -24.5% |
| sell_score = 55 | 1.27 | 18.5% | -24.4% |
| health_half = 40 | 1.24 | 19.5% | -25.2% |
| health_half = 60 | 1.51 | 19.7% | -15.0% |
| max_weight = 0.06 | 1.08 | 13.6% | -24.9% |
| max_weight = 0.1 | 1.34 | 20.0% | -21.6% |

The costs table is not smooth: tiny changes shift which trades happen. Treat any single number here as good to about 2 to 4 points a year.


Companies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:

| Wipe-outs a year | Return a year |
| --- | --- |
| 0 | 18.1% |
| 0.5 | 15.9% |
| 1 | 13.4% |
| 2 | 8.2% |
| 4 | -5.3% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023 | -2.0% | -1.8% | 1.4% | 5.7% | 8.2% | 5.8% | 2.7% | -0.4% | 3.6% | -3.8% | 12.1% | 10.0% |
| 2024 | 5.0% | 4.2% | 2.0% | 3.1% | 6.1% | 4.2% | 1.5% | 2.7% | 0.6% | -6.8% | -2.1% | 1.0% |
| 2025 | -9.1% | -3.1% | 0.4% | -2.4% | 0.0% | 0.0% | -1.7% | -2.0% | 3.0% | 5.2% | 3.0% | 2.1% |
| 2026 | -2.4% | 0.7% | -6.6% | 4.0% | 2.9% | 0.5% | 2.9% | 5.9% | -4.3% | 1.4% | 6.4% |  |

## Years we designed on: 2016-11-01 to 2022-12-30

|  | Return a year | Sharpe | Sharpe above 6% cash | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- | --- |
| Paanch | 13.7% | 1.08 | 0.61 | -20.7% | 52% |
| NIFTY 50 fund, buy and hold | 14.0% | 0.90 | 0.53 | -36.3% | 51% |
| All 200 stocks, equal weight | 11.2% | 0.63 | 0.34 | -50.8% | 52% |

- Win rate: 46% of 647 trades. Average win 40.9%, average loss -12.1%, average holding time 100 sessions.
- Money invested on average: 66%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 100% of 200 runs with random scores (average 0.51, best 1.04).
- Our Sharpe minus All 200 stocks, equal weight: 90% range -0.11 to +0.92. The range includes zero, so this lead is not proven.
- Our Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.47 to +0.74. The range includes zero, so this lead is not proven.
- After allowing for how many versions we tried, the chance that this Sharpe is more than luck: 94% if we count 30 tries, 92% if we count 60 tries, 91% if we count 100 tries.
- Best stock: ADANIENT made 22% of the profit. Never trading it: 11.9% a year, Sharpe 0.97.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 52% of months, average month 1.18% |
| Largest loss on one lot | 1% of its sleeve's money | worst was 2.7%; 8 of 647 lots lost more than 1.1%, from price gaps past the stop |
| Largest total loss | 20% from the peak | worst was 20.7%; circuit breaker fired on: 2020-03-16 |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- |
| 2016 | -1.2% | -9.8% | -5.3% |
| 2017 | 33.1% | 47.0% | 29.9% |
| 2018 | -6.8% | -14.3% | 4.8% |
| 2019 | 3.3% | -3.9% | 13.1% |
| 2020 | 16.9% | 21.8% | 15.4% |
| 2021 | 58.7% | 43.2% | 26.0% |
| 2022 | -6.0% | 1.1% | 5.5% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.08 | +0.00 | 13.7% | -20.7% |  |
| momentum | 0.96 | -0.12 | 11.7% | -24.5% | helped |
| near high | 0.99 | -0.09 | 12.3% | -31.6% | helped |
| smoothness | 0.98 | -0.10 | 12.4% | -23.4% | helped |
| conviction | 1.13 | +0.05 | 14.1% | -21.4% | hurt |
| market health | 0.85 | -0.23 | 12.3% | -24.9% | helped |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.18 | 15.1% | -20.2% |
| slippage 0.10% each side | 1.08 | 13.7% | -20.7% |
| slippage 0.20% each side | 1.15 | 14.7% | -21.4% |
| slippage 0.30% each side | 1.07 | 13.6% | -23.9% |
| slippage 0.50% each side | 1.09 | 13.7% | -22.3% |
| as chosen | 1.08 | 13.7% | -20.7% |
| stop_atr = 4 | 1.07 | 13.8% | -32.5% |
| stop_atr = 6 | 1.11 | 13.1% | -20.1% |
| buy_score = 70 | 1.08 | 13.7% | -20.7% |
| buy_score = 80 | 1.19 | 15.2% | -20.2% |
| sell_score = 45 | 1.00 | 12.2% | -32.5% |
| sell_score = 55 | 1.09 | 13.8% | -21.7% |
| health_half = 40 | 0.89 | 11.5% | -31.2% |
| health_half = 60 | 1.07 | 12.6% | -21.6% |
| max_weight = 0.06 | 1.01 | 11.6% | -21.3% |
| max_weight = 0.1 | 1.13 | 14.7% | -24.1% |

The costs table is not smooth: tiny changes shift which trades happen. Treat any single number here as good to about 2 to 4 points a year.


Companies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:

| Wipe-outs a year | Return a year |
| --- | --- |
| 0 | 13.7% |
| 0.5 | 12.0% |
| 1 | 10.2% |
| 2 | 5.8% |
| 4 | -9.4% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2016 |  |  |  |  |  |  |  |  |  |  | -0.9% | -0.3% |
| 2017 | 3.8% | 2.8% | 2.9% | 4.3% | 0.3% | -1.0% | 6.2% | 3.2% | -0.7% | 2.2% | 0.1% | 5.2% |
| 2018 | 2.7% | -4.2% | -2.6% | 4.5% | 0.9% | -0.6% | 3.6% | 1.8% | -10.0% | -1.1% | -0.1% | -1.0% |
| 2019 | -0.1% | -1.4% | 2.0% | 2.0% | -0.9% | -0.6% | -4.0% | 0.4% | 2.7% | 2.6% | -0.9% | 1.7% |
| 2020 | 3.6% | -3.3% | -11.6% | 0.0% | 0.0% | -0.0% | 2.8% | 2.2% | 8.6% | 1.3% | 7.9% | 6.0% |
| 2021 | 1.2% | 9.8% | 6.4% | 8.4% | 5.2% | 2.9% | 4.5% | 5.0% | 1.8% | 0.4% | -0.4% | 2.4% |
| 2022 | -1.9% | -2.4% | 2.4% | 0.0% | -5.8% | -4.0% | 3.5% | 7.0% | -1.7% | 1.9% | 0.5% | -4.7% |
