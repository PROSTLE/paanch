# The five factors

Each stock factor becomes a rank from 0 to 100 among the 200 most traded stocks that day. A rank says "better than this share of the others", so factors measured in different units can be averaged fairly. The code is in [`paanch/factors.py`](../paanch/factors.py). Nothing on day *t* uses a price from after day *t*.

## 1. Momentum: has it been rising for a year?

```
12-month return, leaving out the last month
-------------------------------------------
yearly volatility of its daily returns
```

- **Why it might work.** Stocks that did well over the past year have tended to keep doing well for some months. Jegadeesh and Titman, *Returns to Buying Winners and Selling Losers*, Journal of Finance, 1993.
- **Why skip a month.** Very recent moves often partly reverse.
- **Why divide by volatility.** Of two stocks that rose 30%, we prefer the one that did it with less shaking.
- **What our tests say.** The strongest factor in both periods.
