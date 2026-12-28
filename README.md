<p align="center"><img src="docs/img/banner.svg" alt="Paanch: buy, sell, or stay out" width="100%"></p>

[![tests](https://github.com/PROSTLE/paanch/actions/workflows/tests.yml/badge.svg)](https://github.com/PROSTLE/paanch/actions/workflows/tests.yml)

Every week Paanch looks at the 200 most traded stocks on the National Stock Exchange of India and says **BUY**, **SELL** or **STAY OUT**, with a reason for every answer. "Paanch" is Hindi for five: it uses five factors.

It is a backtest on past prices. No real money, no live orders, no AI making decisions. The rules are fixed and written in plain Python.

**Read more:** [one page](ONE_PAGE.md) · [full report](REPORT.md) · [what we decided, and when](PLAN.md) · [AI log](docs/ai-log.md)

## In one minute

Results for 2023 to 2026, after all costs. We held these years back while designing.

| | Return a year | Sharpe ratio | Worst fall |
| --- | --- | --- | --- |
| Paanch | 19.2% | 1.32 | 21.9% |
| Paanch, medians over 11 slippage settings | 17.8% | 1.25 | 23.7% |
| All 200 stocks equally | 18.1% | 1.07 | 22.7% |
| NIFTY 50 fund | 10.3% | 0.92 | 15.2% |

- **What went well.** A better Sharpe ratio than holding all 200 stocks, and better than 98% of 1,000 runs with random scores.
- **What did not.** The return is about the same as holding all 200 stocks. The lead in Sharpe ratio is within the range of luck. In these years a simpler version with two factors did better.
- **Score.** We fixed three tests before opening these years. The first run passed two of them. We kept that score after every later correction.

## How a week works

```mermaid
flowchart LR
    A["Last close<br>of the week"] --> B["Pick the 200<br>most traded stocks"]
    B --> C["Score each stock<br>on 4 factors, 0 to 100"]
    B --> D["Check the health of<br>the whole market"]
    C --> E{"Decide"}
    D --> E
    E -->|BUY| F["Size the order, buy at<br>the next open, then watch<br>its stop every day"]
    E -->|SELL| G["Sell at the next open"]
    E -->|STAY OUT| H["Do nothing"]
```

Decisions use the evening's closing prices. Trades happen at the next morning's open, never at a price we already knew. [One day in the engine, step by step](docs/engine.md).

## One real decision

This one lost money. We show it because a system that only shows its winners is hiding something.

<img src="docs/img/example.svg" alt="Adani Enterprises on 6 January 2023: scores 98, 80, 100 and 80, average 90, BUY" width="100%">

The scores were right about the past and knew nothing about the report. The small order and the stop did their job: the loss stayed inside the 1% we had planned for.

## The five factors

| Factor | Question | Why it might work |
| --- | --- | --- |
| Momentum | Has it been rising for a year, given its risk? | Winners have tended to keep winning for months |
| Near high | Is it close to its 52-week high? | Buyers hesitate near old highs, so good news is priced in slowly |
| Smoothness | Has it climbed in many small steps? | Small gains get less attention than one big jump |
| Volume conviction | Is money flowing in on up days? | A rise with heavy trading is harder to fake |
| Market health (our own) | Is the whole market behaving normally? | Decides when to stay out |

The first four rank each stock from 0 to 100 against the other 199, and the plain average is its score. [Formulas, research and what our tests say about each one](docs/factors.md).

## How it decides

```mermaid
flowchart TD
    S["Average of the 4 scores"] --> O{"Do we own it?"}
    O -->|no| B{"Score 75 or more?"}
    B -->|no| X["STAY OUT"]
    B -->|yes| H{"Market health<br>25 or more?"}
    H -->|no| Y["STAY OUT<br>good stock, unhealthy market"]
    H -->|yes| BUY["BUY"]
    O -->|yes| K{"Score below 50?"}
    K -->|yes| SELL["SELL"]
    K -->|no| HOLD["HOLD"]
```

The gap between 75 and 50 is on purpose. With one line for both, a stock hovering around it would be bought and sold again and again, and every trade costs money. This is the whole of [`paanch/decision.py`](paanch/decision.py).

## Market health

Our own factor, borrowed from engine monitoring: you do not need to know which part will fail to notice that the machine sounds wrong.

```mermaid
flowchart LR
    A["Breadth<br>How many stocks are above<br>their 200-day average?"] --> M["Average<br>0 to 100"]
    B["Steadiness<br>How quiet is the market,<br>against its own past?"] --> M
    C["Independence<br>Do stocks move on their<br>own news, or together?"] --> M
    M -->|"below 50"| P["Each sleeve is cut to half<br>at its own review"]
    M -->|"below 25"| Q["Nothing new is bought"]
```

<img src="docs/img/health.svg" alt="Market health from 2016 to 2026, with its lowest point in March 2020" width="100%">

In the week ending 20 March 2020, health was 5. The system refused 32 stocks whose scores were good enough to buy.

## Four sleeves

<img src="docs/img/sleeves.svg" alt="Four sleeves, each reviewed once in four weeks" width="100%">

A system that decides on one day a month can be lucky or unlucky with that day. Splitting the money into four parts averages this out.

## Limits

```mermaid
flowchart LR
    A["1% of the sleeve<br>if the stop is hit"] --> S(("smallest<br>wins"))
    B["8% of the sleeve"] --> S
    C["8% of all our money<br>in one stock"] --> S
    D["1% of the stock's<br>daily trading"] --> S
    E["Money left<br>in the sleeve"] --> S
    S --> F["Size of the order"]
```

| Step | Rule |
| --- | --- |
| Stop | 5 average daily ranges below the buying price. It does not move |
| Sell | Score below 50, stop hit, out of the top 200, above 8% of our money at its review, or circuit breaker |
| Circuit breaker | The portfolio falls 20% below its peak: sell everything at the next open, wait 13 weeks, then count from the new level |
| Target | 1% a month. Reached in 55% of months in 2023 to 2026 |

These are limits when buying, not promises. Between reviews a stock grew to 9.05% of the money. A cheaper open took the planned risk to 1.05%. After the breaker sold everything in April 2025, 20.2% down, buying started again in July and the fall reached 21.9% in August.

## Results

<img src="docs/img/growth.svg" alt="Growth of Rs 10 lakh from 2023 to 2026 for Paanch, all 200 stocks equally and the NIFTY 50 fund" width="100%">

| 2016 to 2022, the years we designed on | Return a year | Sharpe ratio | Worst fall |
| --- | --- | --- | --- |
| Paanch, design years | 14.5% | 1.13 | 25.1% |
| All 200 equally, design years | 11.1% | 0.63 | 50.8% |
| NIFTY 50, design years | 14.0% | 0.90 | 36.3% |

Design years always look good, because the rules were chosen on them. The held-back years are the ones that count.

<img src="docs/img/years.svg" alt="Profit by year for Paanch and its rivals" width="100%">

<img src="docs/img/falls.svg" alt="Drawdown of Paanch and its rivals in both periods" width="100%">

The clearest gain is here. At the bottom in March 2020, holding all 200 stocks was down by half from its peak. Paanch was down by a quarter: the circuit breaker had sold everything.

## What went against us

<img src="docs/img/settings.svg" alt="Sharpe ratio of five versions of the system at 11 slippage settings, in both periods" width="100%">

In 2016 to 2022 all five factors beat momentum with market health at 11 of 11 settings. In 2023 to 2026 it lost at 11 of 11. We saw the second half only after the rules were frozen. Switching then would mean choosing a rule by looking at the answers, so we did not.

<img src="docs/img/factors.svg" alt="Change in Sharpe ratio from each factor in both periods" width="100%">

Momentum does most of the work. Market health lowers the risk. Volume conviction is our weakest factor and would be the first to go in a next version, tested on years nobody has seen.

## Skill or luck?

<img src="docs/img/luck.svg" alt="Sharpe ratio of Paanch among 1,000 runs with random scores" width="100%">

We gave the same engine random scores 1,000 times. Few did as well. That is encouraging, not proof: our lead over simply holding all 200 stocks could be anywhere from 0.31 worse to 0.74 better in Sharpe ratio, and that range includes zero.

## How we stop it from seeing the future

The most common way to fool yourself in a backtest is to use something nobody knew yet. Our check is simple: delete the future and see whether the past changes.

```mermaid
flowchart LR
    A["All prices<br>2015 to 2026"] --> B["Run until<br>31 Dec 2024"]
    C["Prices after<br>31 Dec 2024 deleted"] --> D["Run until<br>31 Dec 2024"]
    B --> E{"Same trades?<br>Same money?"}
    D --> E
    E -->|"no"| F["Something is<br>peeking"]
    E -->|"yes, to the rupee"| G["Good"]
```

`python run.py check` does this at six dates. All six match share for share, with a difference of Rs 0: [`results/future_check.csv`](results/future_check.csv). An earlier version failed it by Rs 5,266, because later stock splits had changed how many whole shares it thought it could buy.

## The data, and what was wrong with it

```mermaid
flowchart TD
    A["Daily prices from Yahoo Finance<br>2,084 stocks"] --> B["Drop fake holiday sessions"]
    B --> C["Work out the price<br>really quoted each day"]
    C --> D["Correct dividends, bonuses,<br>splits and demergers"]
    D --> E["Pick the 200 most traded,<br>using only the past"]
    E --> F["Alarm for any jump above 25%<br>that is not explained"]
```

- [`data/corporate_actions.csv`](data/corporate_actions.csv) lists every event we corrected by hand, with a source or the evidence for each.
- [`data/splits.csv`](data/splits.csv) holds every split and bonus up to the day of download. Yahoo divides old prices by later splits, so without it we could not know how many whole shares our money really bought.
- Real NSE prices move in steps of Rs 0.05. That let us find ten splits that Yahoo had left out: with the wrong ratio, prices fall between the steps.
- Prices are not in this repository, because Yahoo's terms restrict sharing them. `fetch_data.py` downloads them. Yahoo sometimes revises old prices, so a fresh download can change results slightly.

## Every use of the held-back years

```mermaid
timeline
    title Rules frozen on 27 December 2026, results of 2023 to 2026
    First run : 18.1% a year, Sharpe 1.26 : passed 2 of 3 tests
    Second run : price data corrected : 18.2%, 1.26
    Third run : whole shares at real prices : 19.2%, 1.32
    Fourth run : unfilled orders keep their money : nothing changed
```

No factor, weight, threshold or limit changed in between. All four results are in the [report](REPORT.md). `python run.py final` refuses to run on uncommitted code and writes down every use in [`results/final_runs.json`](results/final_runs.json).

## Dashboard

Open `site/index.html` in a browser. It is one file and works offline. Go to any week since 2016, see the answer for all 200 stocks, and change the rules to ask "what if?".

<img src="docs/img/dashboard-decisions.png" alt="Decisions page: Adani Enterprises in January 2023" width="100%">

<table><tr>
<td width="70%"><img src="docs/img/dashboard-results.png" alt="Results page"></td>
<td width="30%"><img src="docs/img/dashboard-phone.png" alt="Decisions page on a phone, March 2020"></td>
</tr></table>

The look follows UpCrest, an earlier project of mine. The code was written for this one. The page has its own copy of the decision rule, and a test compares it with the engine for every stock in every week.

## Run it

Needs Python 3.11 or newer.

```bash
pip install -r requirements.txt
python run.py demo          # the whole system on a made-up market, no download
python -m pytest            # tests, also without a download
```

With real prices (about 5 minutes to download, 160 MB):

```bash
python fetch_data.py        # daily NSE prices from Yahoo Finance
python run.py explain TITAN 2022-06-24
python run.py dev           # 2016 to 2022, the years we designed on
python run.py check         # delete the future, see that the past stays the same
python run.py report        # rebuild the report, the pictures and the dashboard
```

Want to try your own idea? [Change it and see](docs/change-it.md).

## Where things are

```mermaid
flowchart LR
    data["data.py<br>clean prices"] --> factors["factors.py<br>five factors"]
    factors --> decision["decision.py<br>one answer, one reason"]
    decision --> engine["engine.py<br>day by day"]
    costs["costs.py<br>NSE charges"] --> engine
    config["config.py<br>every number"] --> engine
    engine --> evaluate["evaluate.py<br>Sharpe, falls"]
    baselines["baselines.py<br>rivals, luck test"] --> evaluate
    engine --> experiments["experiments.py<br>try to break it"]
    evaluate --> report["report.py, figures.py<br>report, pictures, dashboard"]
    experiments --> report
```

Reading it for the first time? Start with `decision.py`, then `factors.py`, then `engine.py`. [Words we use](docs/glossary.md).

## Tests

| File | Protects |
| --- | --- |
| `test_no_lookahead.py`, `test_future_check.py` | Tomorrow's prices never change today's answer |
| `test_engine.py` | Money adds up, limits hold, gaps and circuit limits are handled |
| `test_factors.py` | Each factor gives the obvious answer on a tiny market |
| `test_decision.py` | Exact limits, missing data, reasons that make sense |
| `test_data.py` | Splits, bonuses, demergers and fake holidays |
| `test_costs.py`, `test_evaluate.py`, `test_baselines.py` | Charges, measures and rivals, against hand calculations |
| `test_dashboard.py`, `test_documents.py` | The page and these documents say what the engine says |

## What this cannot tell you

- **Companies that failed are missing** from the data. That probably flatters every result here, including the rivals. If one of our holdings a year had been wiped out, the return would drop from 19.2% to about 15%.
- **Daily prices only.** Whether an order filled at the open is judged from the whole day.
- **Slippage is a guess**, 0.10% each way. Tiny changes in it moved the yearly return between 15.0% and 19.2%.
- **Some old prices are approximate.** For 38 stocks Yahoo gives no exact ratio for a spin-off or rights issue.
- **Spin-offs are simplified.** We assume the new companies' shares were put back into the old one. In the trade files `sell_price` is what one share bought then had become worth, not the price on the screen that day.
- **Fees are on the high side.** We charge the depository fee for each sleeve's sale. A broker charges it once per stock per day.

## How AI was used

AI wrote most of the code and got several things wrong. [The log](docs/ai-log.md) says who did what, what was wrong, how it was found, and which AI suggestions we turned down. No AI makes a trading decision.

---

Not investment advice. No real money was used.
