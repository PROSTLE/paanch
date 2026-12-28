# AI log

AI did most of the typing in this project. This page says what it did, where it was wrong, and how we found out.

## Who did what

| Who | What |
| --- | --- |
| Harshit | Chose the problem, gave his earlier NSE project as the reference, set the direction, brought in outside reviews and decided what to do with them, asked for the interface to follow his earlier project UpCrest, asked for the brain, asked why there was no 2008 and why only a few events were shown, and asked for the live dashboard with graphs, prices and news |
| Claude | Research, most of the code, tests, dashboard and documents. Suggested the market health factor, borrowing from an engine-monitoring project of Harshit's |
| A second Claude, which had not seen the reasoning | Wrote its own version of the engine from the rules and compared. It matched to the rupee and found six problems |
| A third Claude, which had not seen the work | Checked the brain: wrote its own version, matched all 104,918 decisions, and found claims that were too strong |
| A fourth Claude, which had not seen the work | Checked the 2008 test against the raw prices |
| Chatterbox, an open voice model on Harshit's laptop | Read the script of the demo video in a copy of his voice, made from his own recording and with his permission. The first line and "Thank you" are his real voice |
| ChatGPT and Codex | Reviewed the project five times: the summary once, the code twice, the case for machine learning, with its own experiment, and the 2008 test |

No AI makes a trading decision in the official results. The rules are fixed and written in plain Python. The brain is an experiment beside them.

## What AI got wrong

| Mistake | How it was found | What we did |
| --- | --- | --- |
| The first design sold winners after 22 days on average. Sharpe 0.43 | First backtest | Fixed stop, slower decisions, four sleeves |
| Any overnight jump above 25% was treated as a data error. That erased a real 32% crash of CG Power | ChatGPT | A checked list of events, each with its evidence |
| A fake 20% fall in CONCOR was missed: Yahoo dates some bonuses 1 January | Checking the point above | Added to the list, plus an alarm for unexplained jumps |
| A real trading day, 18 March 2025, was thrown away as a holiday | ChatGPT | Rebuilt from hourly prices |
| Share counts were worked out from prices rewritten by later splits and dividends | Codex, by deleting the future | Uses the price quoted that day |
| An order that could not fill passed its money to the next one | Codex | The money stays tied up |
| The dashboard rounded scores before deciding: 475 wrong answers in 210,000 | Codex | Exact scores, and a test on every week |
| "At most half invested when health is low" | Codex | False: it was 95% once. The text now says what the code does |
| The luck test and the equal-weight rival were too easy to beat | The second Claude | Both made harder |
| "News: no reliable history" | Checking ChatGPT's proposal to add news | False: NSE has filings with exact times. Its terms restrict automated collection and use in simulations. The one-page now says that |
| First plan for the brain: remember bad BUYs and warn about similar ones | Testing it against scrambled memories | It was no better than them. Seven ideas failed before one learned something |
| "It got better with age", "within 1.2 points of the rules", "nobody gave it a rule" | A third Claude that had not seen the work | All three claimed too much. Rewritten with the full numbers |
| Three deliberate bugs in the brain passed all our tests | The same check | Two tests added, worked out by hand |
| "The luckiest scrambled brain made 7.1%." It was read off a chart where our own dot hid the best one | Checking the text against the saved file | It made 9.1%, against our 9.2%. Text and chart corrected |
| "Weights that learn do worse", from one version of the idea | Codex wrote its own version and got a small win | Both are kept. A further test showed neither had learned anything |
| "Every other jump is left alone" was our plan for the old prices. It would have handed out profits that never existed: a rise of 5,502% in one night | Reading the list of jumps before running anything | A stricter rule, fixed before the run |
| "The 20% limit sold everything and low market health kept it in cash", about 2008 | A fourth Claude that had not seen the work | Only half the story: stops had sold part of it before, and a 13-week wait came after. Rewritten |
| The repairs of 2005 to 2014 prices looked at later prices, and we wrote that no decision did | Codex, by deleting the future: a stock that could not be bought became a BUY | New repairs that judge each day by that evening's prices, a second run, and a check that deletes the future |
| The same repairs erased real crashes: HUBTOWN 2009, GTL 2011, Financial Technologies 2013 | The fourth Claude suspected the first, Codex found the others | A list of crashes confirmed by newspapers, which no repair may touch |
| "Every line looks better than it was", because dead companies are missing | Codex | We do not know that. It can change the gap too. Rewritten |

## What we did not accept

- Raising the health limit to 60 because it looked better in 2023 to 2026. That would be choosing a rule from the answers.
- Switching to momentum alone, for the same reason.
- Adding news, FinBERT, company accounts and XGBoost on the last morning, as ChatGPT first proposed. We had no history we may use for the first three, and XGBoost lost at every setting.
- Letting the brain trade in the official results. It learned, but the rules did better.
- Replacing volume conviction because 2023 to 2026 looked better without it. ChatGPT withdrew this itself.
- Using a review's suggestion that volume conviction "helped during design". Across 11 settings it did not clearly help.

## What we learned

Every serious mistake was found by trying to break the system, not by reading the code again. The most useful test was the simplest: delete the future and see whether the past changes. `python run.py check` does that.
