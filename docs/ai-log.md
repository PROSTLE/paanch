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
