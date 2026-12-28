# Change it and see

Every number is in [`paanch/config.py`](../paanch/config.py). Most changes are one line. Try them on the design years with `python run.py dev`, or without any data with `python run.py demo`.

| I want to | Change |
| --- | --- |
| buy only stronger stocks | `buy_score = 80` |
| hold on longer | `sell_score = 45` |
| put the stop closer | `stop_atr = 4` |
| let the stop rise with the price | `trailing = True` |
| review all the money every week | `sleeves = 1` |
| ignore market health | `use_health = False` |
| drop a factor | take its name out of `STOCK_FACTORS` |

## Add a factor

1. Write a function in `factors.py` that returns `rank_in_universe(...)`.
2. Add it to `compute_all()`.
3. Add its name to `STOCK_FACTORS` in `config.py`, and two short phrases for it to `PLAIN` in `decision.py`.

Nothing else changes: the score is the average of whatever is in the list. Then run the tests. `test_no_lookahead.py` cuts off the future and fails if the new factor peeks.

## What not to do

Do not pick a change because it looks good in 2023 to 2026. Those years were held back so that they could tell us the truth. Each time they are used to choose something, they lose some of that value. `python run.py final` writes down every use.
