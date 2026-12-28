<p align="center"><img src="docs/img/banner.svg" alt="Paanch: buy, sell, or stay out" width="100%"></p>

[![tests](https://github.com/PROSTLE/paanch/actions/workflows/tests.yml/badge.svg)](https://github.com/PROSTLE/paanch/actions/workflows/tests.yml)

Every week Paanch looks at the 200 most traded stocks on the National Stock Exchange of India and says **BUY**, **SELL** or **STAY OUT**, with a reason for every answer. "Paanch" is Hindi for five: it uses five factors.

**[Open the live dashboard](https://paanch-live.vercel.app)**: this week's answers, an interactive graph for every stock, latest prices and news.

It is tested on past prices, with no real money and no orders. The rules are fixed and written in plain Python. Next to them sits [a brain that starts empty and learns from what happened](brain/README.md). It gives its own answers and is graded against the rules, but it does not trade in the official results.

**Read more:** [proposal, one page](docs/Paanch-proposal.pdf) · [full report](REPORT.md) · [what we decided, and when](PLAN.md) · [AI log](docs/ai-log.md) · [words we use](docs/glossary.md)

<img src="docs/img/dashboard-today.png" alt="Dashboard, Today page: 31 stocks to buy this week with latest prices, the indices, and what the BUYs did since the test ended" width="100%">

<img src="docs/img/dashboard-stock.png" alt="Dashboard, Stock page: Laurus Labs with its price graph, the weeks Paanch bought and sold, and its score" width="100%">

## What the brief asks, and where it is

| The brief | Here |
| --- | --- |
| Five factors, and why | [Factors](#the-five-factors), with [formulas and tests](docs/factors.md) |
| Buy, sell or stay out, with a reason | [`paanch/decision.py`](paanch/decision.py), or `python run.py explain TITAN 2022-06-24` |
| Risk and limits | [Limits](#limits) and [market health](#market-health) |
| Two years of daily data or more | 200 stocks a week from November 2016 to November 2026, and [2005 to 2014](before2015/README.md) as a stress test |
| Profit by period, win rate, largest fall, targets | [REPORT.md](REPORT.md) |
| Setup | [Run it](#run-it). `python run.py demo` needs no download |
| Design, limits, what we left out | [One page](ONE_PAGE.md) |
| What AI did and got wrong | [AI log](docs/ai-log.md) |

## In one minute

Results for 2023 to 2026, after all costs. We held these years back while designing.

| | Return a year | Sharpe ratio | Worst fall |
| --- | --- | --- | --- |
| Paanch | 19.2% | 1.32 | 21.9% |
| Paanch, medians over 11 slippage settings | 17.8% | 1.25 | 23.7% |
| All 200 stocks equally | 18.1% | 1.07 | 22.7% |
| NIFTY 50 fund | 10.3% | 0.92 | 15.2% |

- **Since the test ended.** Our data stopped at 27 November 2026. We fetched December only after every rule was fixed. The 25 stocks marked BUY that day rose 3.1% on average by 24 December. All 200 stocks fell 1.5% and the NIFTY 50 fell 2.0%. This is before costs, 13 of the 25 rose, and it is only four weeks: a good sign, not proof.
- **What went well.** A better Sharpe ratio than holding all 200 stocks, and better than 98% of 1,000 runs with random scores.
- **What did not.** The return is about the same as holding all 200 stocks. The lead in Sharpe ratio is within the range of luck. In these years a simpler version with two factors did better.
- **In the 2008 crash.** A stress test of the same frozen rules on old prices: from January 2008 to March 2009 the average stock lost 65%. Paanch lost 25%, and between 23% and 30% over all runs. [How far to trust that](#a-stress-test-the-2008-crash).
- **Score.** We fixed three tests before opening these years. The first run passed two of them. We kept that score after every later correction.

## See it

**Live dashboard: [paanch-live.vercel.app](https://paanch-live.vercel.app)**, or `python run.py live` on your own computer.

- **Today:** what to buy, stay out of or sell this week, with latest prices, market health and market news.
- **Stock:** search any NSE stock. Interactive price graph with volume, 200-day average, 52-week high, its Paanch score over the years and every trade Paanch made in it. Beside it, the reason for the answer and news about the company.
- **The test:** go to any week since 2016, see the answer for all 200 stocks, and change the rules to ask "what if?".

Prices and news are for reading. The answers come only from the five factors and closing prices. `python run.py today` fetches new prices and applies the same frozen rules. The backtest files stay as they are.

<table>
<tr>
<td width="50%"><img src="docs/img/dashboard-results.png" alt="Results page: 19.2% a year against 18.1% for all stocks and 10.3% for the NIFTY fund"><br><b>Results.</b> Against holding all 200 stocks and the NIFTY fund.</td>
<td width="50%"><img src="docs/img/dashboard-health.png" alt="March 2020: market health is 5 out of 100, 32 good stocks are refused"><br><b>March 2020.</b> Market health is 5 of 100. 32 good stocks are refused.</td>
</tr>
<tr>
<td><img src="docs/img/dashboard-factors.png" alt="Factors page: how much each factor changed the Sharpe ratio in both periods"><br><b>Factors.</b> Did each one help? Volume conviction did not in 2023 to 2026.</td>
<td><img src="docs/img/dashboard-luck.png" alt="Luck test: the Sharpe ratio beats 98% of 1,000 runs with random scores"><br><b>Luck test.</b> The same engine with random scores, 1,000 times.</td>
</tr>
<tr>
<td><img src="docs/img/dashboard-events.png" alt="Events page: the stress test on 2005 to 2014 with the 2008 crash"><br><b>Events.</b> The 2008 crash, every big fall and every new stock.</td>
<td><img src="docs/img/dashboard-trades.png" alt="Trades page: 483 trades, average win 36.6%, average loss 13.0%"><br><b>Trades.</b> Every trade with its reason. The average win is 36.6% and the average loss 13.0%.</td>
</tr>
</table>

And a brain that starts empty and fills up with what really happened:

<img src="docs/img/brain-learns.gif" alt="The brain's memory growing from November 2016 to January 2023. A flat surface turns into a landscape with a hill" width="100%">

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
python run.py today         # newest prices, same rules: this week's answers
python run.py live          # the dashboard with latest prices, graphs and news
python -m brain.think ADANIENT 2023-01-06    # hear the brain think
python -m brain.study dev   # test the brain on 2016 to 2022
```

Want to try your own idea? [Change it and see](docs/change-it.md).

## How a week works

<img src="docs/img/week.svg" alt="How a week works: score 200 stocks, check market health, decide, trade at the next open" width="100%">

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

<img src="docs/img/rule.svg" alt="The decision rule as a tree: STAY OUT, BUY, SELL or HOLD" width="100%">

The gap between 75 and 50 is on purpose. With one line for both, a stock hovering around it would be bought and sold again and again, and every trade costs money. This is the whole of [`paanch/decision.py`](paanch/decision.py).

## Market health

Our own factor, borrowed from engine monitoring: you do not need to know which part will fail to notice that the machine sounds wrong.

<img src="docs/img/signs.svg" alt="Market health is the average of breadth, steadiness and independence" width="100%">

<img src="docs/img/health.svg" alt="Market health from 2016 to 2026, with its lowest point in March 2020" width="100%">

In the week ending 20 March 2020, health was 5. The system refused 32 stocks whose scores were good enough to buy.

## Four sleeves

<img src="docs/img/sleeves.svg" alt="Four sleeves, each reviewed once in four weeks" width="100%">

A system that decides on one day a month can be lucky or unlucky with that day. Splitting the money into four parts averages this out.

## Limits

<img src="docs/img/size.svg" alt="Five limits on the size of an order, the smallest one wins" width="100%">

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

## A stress test: the 2008 crash

Our main data starts in 2015. So we downloaded real NSE prices from 2003 and ran the frozen rules on 2005 to 2014.

<img src="docs/img/crash.svg" alt="What Rs 10 lakh became from 2005 to 2014. In 2008 the average stock and the NIFTY fall far more than Paanch" width="100%">

| | January 2008 to March 2009 | A year, 2005 to 2014 | Sharpe ratio | Worst fall |
| --- | --- | --- | --- | --- |
| Paanch | −24.9% | 22.8% | 1.60 | 28.4% |
| The brain alone | −23.3% | 19.9% | 1.43 | 27.1% |
| All 200 stocks equally | −64.8% | 15.8% | 0.70 | 71.2% |
| NIFTY 50 index | −50.8% | | | |
| Paanch, first run | −29.9% | 22.3% | 1.57 | 33.6% |

In January 2008 the stops cut the money at work from 66% to 38%. The 20% limit sold the rest after 4 March. A 13-week wait, low market health and more stops then kept most of it in cash: 9% was invested on average until March 2009. The price: in 2009 the average stock came back 131% and Paanch 47%.

**How far to trust it.** Less than the results above. Our first run repaired old prices with the help of later ones and erased three real crashes. Codex found that. The second run uses only what was known each evening and keeps those crashes. Its loss in the crash is smaller mostly by chance: the 20% limit was reached on another day. Over all 22 runs the loss was between 23% and 30%. Companies that left the exchange are missing, and we do not know how much that changes. [Both runs, and how we tried to break them](before2015/README.md).

## Every crash and every new stock

The dashboard is not about a few chosen events. A rule finds them: each time during our two tests that the average stock fell 10% or more, the 12 worst days of each test, and all 116 stocks that first appeared in our prices after June 2015 and grew big enough to trade: IPOs, companies split off from a parent, and a few that came over from the BSE. We go by the first price in our data, not by the official listing date. News headlines are only the labels, with a source for each in [`data/events.csv`](data/events.csv).

<details>
<summary><b>All 12 big falls, 2005 to 2026</b></summary>

| Peak to bottom | What was in the news | Average stock | Paanch | NIFTY 50 |
| --- | --- | --- | --- | --- |
| March 2005 | No clear headline found | −11% | −4% |  |
| Sep to Oct 2005 | Crackdown on manipulated small stocks | −16% | −7% |  |
| May to Jun 2006 | Worldwide sell-off | −38% | −20% |  |
| Feb to Mar 2007 | China sell-off, disappointing Budget | −18% | −13% |  |
| Jul to Aug 2007 | US home-loan crisis begins | −13% | −11% |  |
| Jan 2008 to Mar 2009 | World financial crisis; Satyam fraud | −71% | −28% | −59% |
| Nov 2010 to Dec 2011 | Rising interest rates, scams, Europe's debt crisis | −41% | −21% | −28% |
| Nov to Dec 2016 | Demonetisation | −14% | −2% | −8% |
| Jan 2018 to Mar 2020 | Budget: tax on long-term share gains; IL&FS defaults, lenders squeezed; Covid-19 | −51% | −25% | −24% |
| Oct 2021 to Jun 2022 | War in Ukraine | −22% | −16% | −16% |
| Sep 2024 to Feb 2025 | Foreign selling, weak earnings | −22% | −19% | −15% |
| Aug to Oct 2026 | Foreign selling, costly oil | −12% | −8% | −8% |

</details>

Paanch never buys at an IPO. A new stock needs about a year of prices first. It bought 53 of the 116 later on, in 221 orders. 51% made money, against 47% for all other stocks, a difference that can be chance.

## Can it learn from its mistakes?

A little. The [brain](brain/README.md) starts with no memories. We chose what it looks at, the same four scores as the rules. Every week it stores how all 200 stocks turned out, bought or not, its own mistakes included. For a new stock it recalls the 2% most similar cases and expects the same again. Then it grades itself.

<img src="docs/img/brain-grows.png" alt="What the brain expects, on day one, at the end of 2018 and in January 2023. The surface starts flat and grows a hill where momentum and near high are both strong" width="100%">

The surface shows what its memories say about two of the scores. That high momentum is better than low momentum, it found out by itself. The dashboard shows it thinking, step by step, for any stock in any week:

<img src="docs/img/dashboard-brain.png" alt="Brain page: a three-dimensional view of its memories next to its reasoning about Adani Enterprises in January 2023" width="100%">

| Medians over 11 slippage settings | 2016 to 2022 | 2023 to 2026, run once |
| --- | --- | --- |
| The rules | 14.4% a year, Sharpe 1.13, worst fall 24.8% | 17.8%, 1.25, 23.7% |
| The brain alone | 9.2%, 0.77, 26.4% | 16.6%, 1.19, 19.8% |
| Both, by vote | 13.1%, 1.06, 21.7% | 16.5%, 1.13, 24.3% |

It learned something. In both periods it beat all 20 brains that got the same memories with the outcomes mixed up on return, and 19 of them on Sharpe ratio. In the first period it was close. It did not beat the rules: in 2023 to 2026 it earned less at all 11 settings, by 0.3 to 5.0 points a year, with a smaller worst fall. So the rules stay in charge.

### Learning the weights instead

A second experiment keeps the rules and moves the four weights every week towards the factors that picked winners lately. It runs on 2016 to 2022 only.

<img src="docs/img/learning.svg" alt="The learning version among 23 versions that gave its weights to the wrong factors" width="100%">

It returned 14.5% a year against 14.4% for equal weights. But giving the same weights to the wrong factors worked just as well, so it had learned nothing useful. XGBoost lost at every setting. [Everything we tried](learning/README.md).

## How we stop it from seeing the future

The most common way to fool yourself in a backtest is to use something nobody knew yet. Our check is simple: delete the future and see whether the past changes.

<img src="docs/img/peek.svg" alt="Run with and without the future, then compare every trade" width="100%">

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

<img src="docs/img/runs.svg" alt="Four runs on 2023 to 2026, with what was corrected before each and the result" width="100%">

No factor, weight, threshold or limit changed in between. All four results are in the [report](REPORT.md). The brain used these years once more, a fifth time, after it was frozen and committed. `python run.py final` refuses to run on uncommitted code and writes down each of its runs in [`results/final_runs.json`](results/final_runs.json). The brain's run is in [`brain/results/final.json`](brain/results/final.json).

## Where things are

<img src="docs/img/modules.svg" alt="Map of the code files" width="100%">

The two learning experiments and the 2008 test live in their own folders, [`brain/`](brain/README.md), [`learning/`](learning/README.md) and [`before2015/`](before2015/README.md). No decision in `paanch/` uses them.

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
| `test_brain.py` | The brain remembers only what is over, really learns, and thinks the same in Python and in the browser |
| `test_events.py` | Falls and worst days are found by rule, and a fault in old prices is repaired while a crash is not |
| `test_learning.py` | The learning experiment uses finished outcomes only, and Paanch never uses it |

## What this cannot tell you

- **Companies that failed are missing** from the data. That probably flatters every result here, including the rivals. If one of our holdings a year had been wiped out, the return would drop from 19.2% to about 15%.
- **Daily prices only.** Whether an order filled at the open is judged from the whole day.
- **Slippage is a guess**, 0.10% each way. Tiny changes in it moved the yearly return between 15.0% and 19.2%.
- **Some old prices are approximate.** For 38 stocks Yahoo gives no exact ratio for a spin-off or rights issue.
- **Spin-offs are simplified.** We assume the new companies' shares were put back into the old one. In the trade files `sell_price` is what one share bought then had become worth, not the price on the screen that day.
- **Fees are on the high side.** We charge the depository fee for each sleeve's sale. A broker charges it once per stock per day.

## How AI was used

AI wrote most of the code and got several things wrong. [The log](docs/ai-log.md) says who did what, what was wrong, how it was found, and which AI suggestions we turned down. No AI makes a trading decision in the official results.

---

Not investment advice. No real money was used.
