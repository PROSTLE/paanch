# One day in the engine

The simulation goes through the days one at a time. The order of the steps is what keeps it honest: at the open it may use only what was known the evening before. The code is `run()` in [`paanch/engine.py`](../paanch/engine.py), about 35 lines.

```mermaid
sequenceDiagram
    participant E as Evening before
    participant O as Open
    participant D as During the day
    participant C as Close
    E->>O: orders decided from last night's prices
    O->>O: sell_at_open()
    O->>O: buy_at_open() with the cash that is there
    D->>D: check_stops() if the low touched a stop
    C->>C: mark_to_market() adds everything up
    C->>C: 20% below the peak? Sell everything tomorrow, wait 13 weeks
    C->>E: last session of the week? review() one sleeve
```

## The review

Once a week `review()` looks at one of the four sleeves.

1. Ask `decide()` about each of the 200 stocks, and about every stock the sleeve holds.
2. SELL answers go on tomorrow's list.
3. A stock that has grown past 8% of all our money goes on the list too.
4. If market health is below 50, the sleeve may use only half its money. The weakest stocks are sold first.
5. BUY answers are sorted by score and sized by `size_order()` until the money or the 15 places run out.

## How big is an order?

`size_order()` takes the smallest of five amounts:

| Limit | Protects against |
| --- | --- |
| Hitting the stop costs 1% of the sleeve | one bad trade |
| 8% of the sleeve | too much in one lot |
| 8% of all our money, counting what the other sleeves hold | four sleeves buying the same stock |
| 1% of what is usually traded in a day | orders the market could not absorb |
| The money left in the sleeve | borrowing |

## Small things that matter

- **Gaps.** If a stock opens below its stop, we sell at the open, not at the stop price. That is why a real loss can be larger than planned.
- **Circuit limits.** A stock stuck at its upper limit all day cannot be bought. One stuck at its lower limit cannot be sold.
- **Money tied up.** An order that cannot fill still ties up its money that morning.
- **Whole shares.** We can only buy whole shares, at the price quoted that day. Prices in the tables are corrected for later splits and dividends, so each lot remembers a `rate` that turns them back.
- **Costs.** Every buy and sell pays the NSE delivery charges in `costs.py` and 0.10% slippage.
- **The end.** Whatever is still held on the last day is valued at the close, after selling costs.
