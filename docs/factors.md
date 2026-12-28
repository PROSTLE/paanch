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

## 2. Near high: is it close to its 52-week high?

```
today's close / highest price of the last 252 sessions
```

- **Why it might work.** Buyers hesitate near an old high, so good news gets into the price slowly. George and Hwang, *The 52-Week High and Momentum Investing*, Journal of Finance, 2004.
- **Weakness.** It overlaps with momentum: the average correlation between the two scores is 0.43 in 2023 to 2026.
- **What our tests say.** Close to nothing in 2016 to 2022, a little help in 2023 to 2026.

## 3. Smoothness: is it climbing in small steps?

```
(up days - down days) / all days, over 12 months, leaving out the last month
```

- **Why it might work.** People notice one big jump. They miss a hundred small gains, so the price takes longer to catch up. Da, Gurun and Warachka, *Frog in the Pan: Continuous Information and Momentum*, Review of Financial Studies, 2014.
- **Weakness.** The most overlap with momentum, 0.56 in 2023 to 2026.
- **What our tests say.** Helped in both periods, more in 2016 to 2022.

## 4. Volume conviction: is money flowing in?

```
rupees traded on up days - rupees traded on down days
-----------------------------------------------------    over 63 sessions
all rupees traded
```

- **Why it might work.** A rise with heavy trading is harder to fake than a quiet one. This is an old idea among traders. We do not know of strong academic evidence for it.
- **What our tests say.** Our weakest factor. At 11 slippage settings it did not clearly help in 2016 to 2022, and it hurt in 2023 to 2026. In a next version it would be the first to go.
- **Why it is still here.** We chose it before looking at 2023 to 2026. Dropping it now would be choosing a rule by looking at the answers.

## 5. Market health: is the whole market behaving normally?

Our own factor. The idea comes from engine monitoring: you do not have to know which part will fail to notice that the machine sounds wrong. It is the average of three signs, each from 0 to 100.

| Sign | Question | How |
| --- | --- | --- |
| Breadth | Are most stocks doing well, or only a few? | Share of the 200 stocks above their 200-day average |
| Steadiness | Is the market quiet? | 21-day volatility of the average stock, against its own last 756 sessions |
| Independence | Do stocks move on their own news? | How much of their movement is shared, over 63 days, against its own last 756 sessions |

- **Why it might work.** When everything moves together, spreading money over many stocks stops protecting you. Kritzman, Li, Page and Rigobon measure something close to our independence sign in *Principal Components as a Measure of Systemic Risk*, Journal of Portfolio Management, 2011.
- **It does not rank stocks.** It decides how much money may be in the market at all.
- **What our tests say.** Without it the return in 2023 to 2026 is higher, but the Sharpe ratio is worse at 10 of 11 settings and the worst fall is deeper at all 11. It pays for itself in risk, not in profit.

## Tried and rejected

Low volatility, short-term reversal and rising volume. All three were tested on 2016 to 2022 only and dropped before 2023 to 2026 was opened. They are still in the code, marked as rejected, and the results of every version we tried are in [`results/trials.csv`](../results/trials.csv).
