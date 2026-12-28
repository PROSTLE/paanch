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
