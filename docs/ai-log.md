# AI log

AI did most of the typing in this project. This page says what it did, where it was wrong, and how we found out.

## Who did what

| Who | What |
| --- | --- |
| Harshit | Chose the problem, gave his earlier NSE project as the reference, set the direction, brought in outside reviews and decided what to do with them, asked for the interface to follow his earlier project UpCrest |
| Claude | Research, most of the code, tests, dashboard and documents. Suggested the market health factor, borrowing from an engine-monitoring project of Harshit's |
| A second Claude, which had not seen the reasoning | Wrote its own version of the engine from the rules and compared. It matched to the rupee and found six problems |
| ChatGPT and Codex | Reviewed the project three times: the summary once, the code twice |

No AI makes a trading decision here. The rules are fixed and written in plain Python.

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
