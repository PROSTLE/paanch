# Paanch

A system that looks at 200 large NSE stocks and says BUY, SELL or STAY OUT, with a reason for every answer. "Paanch" is Hindi for five: it uses five factors.

- **Results:** [REPORT.md](REPORT.md)
- **Dashboard:** open `site/index.html` in a browser. It is one file and works offline. The look follows UpCrest, an earlier project of mine. The code was written for this one.
- **What we decided, and when:** [PLAN.md](PLAN.md), written before the first backtest and only added to since.

## Run it

Needs Python 3.11 or newer.

```bash
pip install -r requirements.txt
python run.py demo          # the whole system on a made-up market, no download
```

With real prices (about 5 minutes to download, 160 MB):

```bash
python fetch_data.py        # daily NSE prices from Yahoo Finance
python run.py dev           # 2016 to 2022, the years we designed on
python run.py explain TITAN 2022-06-24
python run.py report        # rebuild REPORT.md and the dashboard
python -m pytest            # tests
```

`python run.py final` uses the locked years, 2023 to 2026. It refuses to run on uncommitted code and records every run in `results/final_runs.json`. We have used it three times: once with the frozen rules, once after fixing errors in the price data, and once after fixing how share counts were worked out. No trading rule changed in between. All three results are in the report. The first is kept in `results/original/` and decides whether we passed our own tests.

Prices are not in this repository because Yahoo's terms restrict sharing them. Yahoo sometimes revises old prices, so a fresh download can change results slightly. One session, 18 March 2025, is rebuilt from hourly prices that Yahoo keeps for only two years.

`data/splits.csv` holds every split and bonus up to the day of download. Yahoo divides old prices by later splits, so without this list we could not know how many whole shares our money really bought on a past day.

`data/corporate_actions.csv` lists every demerger, bonus and price error we correct, with a source for each. The program warns you about any large overnight jump that is not on the list.

## The five factors

| Factor | Question | Why it might work |
| --- | --- | --- |
| Momentum | Has it been rising for a year, given its risk? | Winners in India have tended to keep winning for months |
| Near high | Is it close to its 52-week high? | Buyers hesitate near old highs, so good news is priced in slowly |
| Smoothness | Has it climbed in many small steps? | Small gains get less attention than one big jump |
| Volume conviction | Is money flowing in on up days? | A rise with heavy trading is harder to fake |
| Market health (our own) | Is the whole market behaving normally? | Decides when to stay out |

The first four are ranked from 0 to 100 against the other 199 stocks and averaged with equal weights. Market health is built from breadth, steadiness and independence, an idea borrowed from engine monitoring.

## The rules

| Step | Rule |
| --- | --- |
| Buy | Score 75 or more, and market health 25 or more |
| Sell | Score below 50, stop hit, out of the top 200, grown past 8% of the money, or circuit breaker |
| Size | Smallest of: 1% of money at risk, 8% of money in one stock, 1% of the stock's daily trading |
| Stop | 5 average daily ranges below the buying price |
| Sick market | Health below 50: at most half invested. Below 25: no new buys |
| Drawdown trigger | Whole portfolio 20% below its peak: sell everything at the next open, wait 13 weeks. Losses can go past 20% before the sales happen |
| Timing | The money is in four sleeves. One sleeve is reviewed each week, in turn. Trades happen at the next open |

Every number lives in `paanch/config.py`.

Market health compares today with the last 756 sessions. Prices start in January 2015, so before early 2019 it uses the history available, at least 126 sessions. It never looks forward.

Costs are NSE delivery rates for December 2026 plus 0.10% slippage, which is our estimate. The depository fee is Rs 20 plus GST per sale. Some brokers charge less, so this is on the high side.

## Where things are

```
run.py                 commands
paanch/config.py       every number
paanch/data.py         loading, cleaning, choosing the 200 stocks
paanch/factors.py      the five factors, plus three we tested and rejected
paanch/decision.py     one stock in, one decision and reason out
paanch/engine.py       day-by-day simulation
paanch/costs.py        NSE delivery charges
paanch/baselines.py    rivals and the luck test
paanch/evaluate.py     Sharpe, drawdown and ranges
paanch/experiments.py  removing factors, higher costs, hidden failures
```

Not investment advice. No real money was used.
