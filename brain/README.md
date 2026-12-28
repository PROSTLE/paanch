# The brain

A part of Paanch that starts empty and learns from what happened, its own mistakes included. **It does not trade in the official system.** It sits next to it, gives its own answer for every stock, and is graded against it.

![The surface is flat on day one. By 2018 it leans, and by 2023 there is a hill where momentum and near high are both strong](../docs/img/brain-grows.png)

*The same brain on 4 November 2016, at the end of 2018 and in January 2023. The floor holds its memories. The surface is the smoothed average of those memories for two of its four scores: high ground beat the average stock. We chose what it looks at. That high momentum is better than low momentum, it found out by itself.*

## How it learns

Every week it does three things, in [`brain.py`](brain.py):

1. **Remember.** It stores all 200 stocks of the week that has just become 20 sessions old: their four scores, and by how much each beat the average stock. Stocks nobody bought are stored too. Otherwise it would never find out what it missed.
2. **Expect.** For a stock today it finds the 2% of its memories with the most similar scores, and expects the same again, on average.
3. **Grade itself.** It compares its old expectations with what happened. 1 is a perfect order, 0 is guessing. Its share of the vote is its grade over the last year, divided by its own grade plus that of Paanch's rules. No vote for the first half year, and none while its grade is below zero. When both grades are close to zero this share can jump about: for four weeks the brain had all of it.

For its first seven weeks, until four weeks have finished, it has no opinion and copies Paanch's order. After that it says BUY to as many stocks as Paanch does that week. Stops, costs, order sizes and market health are the same. So the only thing tested is which stocks it picks.

Hear it think:

```bash
python -m brain.think ADANIENT 2023-01-06
```

The Brain page of the dashboard does the same in your browser, for any stock in any week. Of 104,918 stock-weeks, every BUY is the same in both. In one week, 5 June 2020, two stocks tie exactly and the browser ranks them the other way round (EXIDEIND and GRASIM). That changes no answer on the page. We left the frozen brain as it is.

## Did it work?

**It learned something.** We raised 20 more brains on the same memories with the outcomes mixed up. Ours beat all 20 on return in both periods, and 19 of 20 on Sharpe ratio. Winning 20 of 20 by luck has a chance of about 1 in 21, so this is good evidence and not proof. In the first years it only just beat the luckiest of them. Of the six versions we tried, at least the weakest, 7.5% a year, would have lost to it.

| Return a year, main run | Our brain | 20 scrambled brains |
| --- | --- | --- |
| 2016 to 2022 | 9.2% | 0.0% to 9.1% |
| 2023 to 2026 | 14.2% | 1.4% to 13.2% |

**Its grades rose after two years, then slipped.** Swings of this size can be chance. Sorting by momentum alone, its own best input, graded higher in every period.

| Average grade | The brain | Paanch's rules | Momentum alone |
| --- | --- | --- | --- |
| 2016 to 2018 | 0.010 | 0.059 | 0.058 |
| 2019 to 2022 | 0.037 | 0.044 | 0.039 |
| 2023 to 2026 | 0.023 | 0.020 | 0.034 |

**It does not beat the rules.** Medians over 11 slippage settings:

| | Return a year | Sharpe ratio | Worst fall |
| --- | --- | --- | --- |
| 2016 to 2022: Paanch's rules | 14.4% | 1.13 | 24.8% |
| 2016 to 2022: the brain alone | 9.2% | 0.77 | 26.4% |
| 2016 to 2022: both, by vote | 13.1% | 1.06 | 21.7% |
| 2023 to 2026: Paanch's rules | 17.8% | 1.25 | 23.7% |
| 2023 to 2026: the brain alone | 16.6% | 1.19 | 19.8% |
| 2023 to 2026: both, by vote | 16.5% | 1.13 | 24.3% |

In 2023 to 2026 it earned less than the rules at all 11 settings, by 0.3 to 5.0 points a year, typically 2.4. In the main run it made 14.2% against 19.2%. Its worst fall was smaller at all 11 settings. Giving it a vote did not help.

So the official system stays as it is. The rules come from decades of other people's research. The brain had ten years of one market. It also had help: four inputs that people had already found useful, and Paanch's number of BUYs, order sizes, stops and market health.

## How we kept it honest

- **The held-back years were used once for the brain.** We wrote down what it is, how it did on 2016 to 2022 and what we expected, committed that, and then ran it. Nothing was changed afterwards. See [PLAN.md](../PLAN.md).
- **It is not a clean test.** We already knew how Paanch did in 2023 to 2026.
- **Deleting the future changes nothing.** All 317 grades of 2016 to 2022 are the same with and without the later years.
- **We tried about 75 versions of eight ideas first**, all on 2016 to 2022. The other seven are listed in PLAN.md with what went wrong. The scripts and what they printed are in [`first_tries/`](first_tries/README.md).
- **An AI that had not seen the work checked it.** It wrote its own brain and got the same answer for all 104,918 decisions. It also found sentences that claimed too much, which we rewrote.

## Where the ideas come from

- **StockSense**, an earlier project of Harshit's: a system that logs its predictions and grades them. Rewritten here, with outcomes counted only when they are really over.
- **UpCrest**, another one: aim at beating the average stock, not at the price itself, and leave a gap between what is learned and what is judged. Its 52 inputs with boosted trees were tried as well. They ranked stocks slightly better and earned less.
- **Judging by similar past cases** is an old idea, called case-based reasoning. Dolphin, Smyth, Xu and Dong used it to pick stocks: *Measuring Financial Time Series Similarity With a View to Identifying Profitable Stock Market Opportunities*, 2021, [arXiv:2107.03926](https://arxiv.org/abs/2107.03926).
- **No language model.** Li, Kim, Cucuringu and Ma tested investing strategies built on them over two decades and more than 100 stocks, and found that the advantage reported in short tests fades: *Can LLM-based Financial Investing Strategies Outperform the Market in Long Run?*, [arXiv:2505.07078](https://arxiv.org/abs/2505.07078).

## Files

| File | What it is |
| --- | --- |
| `brain.py` | The brain: remember, expect, grade, vote |
| `study.py` | Tests it with Paanch's engine. `python -m brain.study dev`. `final` refuses to run twice |
| `think.py` | Prints what it thinks about one stock |
| `page.py` | Writes what the dashboard needs |
| `results/` | Both runs, with every grade and every vote |
| `first_tries/` | The quick scripts for everything we tried first, with their output |

`site/brain.js` is the same brain for the browser. A test compares the two.
