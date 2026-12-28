# What we tried before the brain

Quick scripts, kept as they were written, all on 2016 to 2022. Their printed output is in `output/`. They are here so nobody has to take our word for what failed. They are not part of Paanch and are not tidy.

IC means the same as the brain's grade: how well stocks were ordered, 0 is guessing. "wins [4 5 7]" counts at how many of 11 slippage settings the return, the Sharpe ratio and the worst fall were better than Paanch's.

| Script | Question | Answer |
| --- | --- | --- |
| `e01` | Among the stocks Paanch buys, does anything tell the good ones apart? | Not reliably. Most signs flip between the first and second half |
| `e02` | Recall similar past BUYs and avoid those that look bad | The ones it disliked did as well as the rest or better, in most versions |
| `e03`, `e04` | Boosted trees on UpCrest's inputs | Slightly better order, smaller falls, lower return |
| `e05` | Recall similar markets | The weeks it warned about turned out better than the others in 7 of 12 versions |
| `e06`, `e07` | 17 simple lessons, learned week by week | No use inside the BUYs |
| `e08` | Which stocks will hit their stop? | Close to a coin toss |
| `e09` | Warn, and earn the right to be obeyed | No better than with scrambled memories |
| `e10` | Cut the money when swings are large | Less return in seven of eight versions. One, with market health taken out, earned more: 16.3% a year, better at 11 of 11 on return and 4 of 11 on Sharpe |
| `e11`, `e12` | How far can a stock move in 20 sessions? | It learned that BUYs fall less and rise more than the textbook says. The gain was tiny |
| `e13`, `e14` | Start empty and learn from every stock | It learned something. This became the brain. The final version treats equally similar memories a little differently, so its numbers differ slightly |

Run one with `python e05_recall_similar_markets.py`. Scripts 3, 4, 6 to 9, 11 and 12 need the UpCrest engine folder as an argument.
