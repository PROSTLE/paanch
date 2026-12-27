# Backtest report

All numbers are after costs and come from the files in `results/`. Rebuild with `python run.py report`.


## Years we designed on: 2016-11-01 to 2022-12-30

|  | Return a year | Sharpe | Largest drawdown | Months at or above +1% |
| --- | --- | --- | --- | --- |
| Paanch | 14.7% | 1.12 | -26.7% | 56% |
| NIFTY 50 fund, buy and hold | 14.0% | 0.90 | -36.3% | 51% |
| All 200 stocks, equal weight | 8.7% | 0.52 | -53.5% | 51% |

- Win rate: 45% of 612 trades. Average win 50.3%, average loss -12.2%, average holding time 102 sessions.
- Money invested on average: 66%. The rest sat in cash and earned nothing.
- Luck test: Sharpe beats 100% of 200 runs with random scores (average 0.54, best 0.96).
- Sharpe minus All 200 stocks, equal weight: 90% range +0.01 to +1.08.
- Sharpe minus NIFTY 50 fund, buy and hold: 90% range -0.47 to +0.78.

### Against the targets

| Limit or target | Set at | What happened |
| --- | --- | --- |
| Monthly profit target | 1.0% | hit in 56% of months, average month 1.25% |
| Largest loss on one trade | 1% of its sleeve | worst was 3.1%, from price gaps past the stop |
| Largest total loss | 20% from the peak, per sleeve | whole portfolio fell 26.7% at worst; breaker fired 5 times |

### Profit by year

| Year | Paanch | All 200 stocks, equal weight | NIFTY 50 fund, buy and hold |
| --- | --- | --- | --- |
| 2016 | -1.2% | -10.0% | -5.3% |
| 2017 | 35.4% | 42.9% | 29.9% |
| 2018 | -13.0% | -16.4% | 4.8% |
| 2019 | 3.9% | -6.8% | 13.1% |
| 2020 | 13.8% | 19.0% | 15.4% |
| 2021 | 64.3% | 42.0% | 26.0% |
| 2022 | 2.8% | -1.2% | 5.5% |

### Did each factor help?

Each row removes one factor and reruns everything.

| Removed | Sharpe | Change | Return a year | Largest drawdown | So it |
| --- | --- | --- | --- | --- | --- |
| all five | 1.12 | +0.00 | 14.7% | -26.7% |  |
| momentum | 0.97 | -0.15 | 12.1% | -25.0% | helped |
| near high | 1.15 | +0.03 | 15.4% | -29.4% | hurt |
| smoothness | 0.91 | -0.21 | 11.6% | -33.5% | helped |
| conviction | 1.18 | +0.06 | 15.9% | -28.4% | hurt |
| market health | 0.81 | -0.31 | 11.9% | -28.0% | helped |

### Trying to break it

| Change | Sharpe | Return a year | Largest drawdown |
| --- | --- | --- | --- |
| slippage 0.00% each side | 1.13 | 14.8% | -27.3% |
| slippage 0.10% each side | 1.12 | 14.7% | -26.7% |
| slippage 0.20% each side | 1.08 | 14.2% | -27.6% |
| slippage 0.30% each side | 1.07 | 14.0% | -27.7% |
| slippage 0.50% each side | 1.01 | 13.1% | -30.3% |
| as chosen | 1.12 | 14.7% | -26.7% |
| stop_atr = 4 | 1.16 | 16.1% | -30.3% |
| stop_atr = 6 | 1.10 | 13.6% | -27.9% |
| buy_score = 70 | 1.12 | 14.7% | -26.7% |
| buy_score = 80 | 1.14 | 15.0% | -26.5% |
| sell_score = 45 | 1.12 | 14.5% | -28.4% |
| sell_score = 55 | 1.12 | 15.1% | -27.1% |
| health_half = 40 | 0.99 | 13.4% | -31.8% |
| health_half = 60 | 1.04 | 12.5% | -25.6% |

Companies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:

| Wipe-outs a year | Return a year |
| --- | --- |
| 0 | 14.7% |
| 0.5 | 14.2% |
| 1 | 13.7% |
| 2 | 12.7% |
| 4 | 10.6% |

### Profit by month

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2016 |  |  |  |  |  |  |  |  |  |  | -0.9% | -0.3% |
| 2017 | 3.8% | 2.7% | 2.7% | 4.3% | 0.6% | -1.1% | 5.8% | 3.5% | -0.5% | 2.6% | 1.4% | 5.1% |
| 2018 | 0.4% | -6.7% | -2.5% | 3.4% | 0.0% | -0.6% | 2.8% | 1.6% | -8.9% | -2.3% | -0.2% | -0.1% |
| 2019 | 1.0% | -1.7% | 1.9% | 1.7% | -2.0% | -0.4% | -3.7% | 1.5% | 3.4% | 2.3% | -1.0% | 1.0% |
| 2020 | 4.7% | -3.6% | -13.2% | 0.7% | -0.1% | -0.0% | 1.8% | 2.3% | 8.4% | 1.0% | 7.1% | 5.9% |
| 2021 | 1.4% | 9.6% | 6.7% | 9.6% | 4.2% | 4.1% | 3.7% | 5.9% | 1.5% | 0.3% | 1.4% | 2.9% |
| 2022 | -0.5% | -3.5% | 6.6% | -0.5% | -5.2% | -2.5% | 4.3% | 8.5% | -1.3% | 0.7% | 1.3% | -4.2% |
