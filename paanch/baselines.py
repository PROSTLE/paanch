"""Simple rivals. If we cannot beat these, the factors are not worth having."""
import numpy as np
import pandas as pd

from .costs import buy_cost, sell_cost


def equal_weight(market, cfg, start, end):
    """Hold all 200 stocks equally, rebalanced monthly, with the same costs and slippage."""
    days = market.close.loc[start:end].index
    r = market.close.pct_change(fill_method=None).loc[days].fillna(0).to_numpy()
    member = market.universe.to_numpy()[market.close.index.get_indexer(days)]
    month = days.to_period("M")
    rate_in = buy_cost(1, cfg) + cfg.slippage
    rate_out = sell_cost(1, cfg) - cfg.dp_fee * (1 + cfg.gst) + cfg.slippage   # flat fee added per sale below
    weights, value, curve = np.zeros(r.shape[1]), 1.0, []
    for i in range(len(days)):
        weights = weights * (1 + r[i])
        if weights.sum() > 0:
            value *= weights.sum()
            weights /= weights.sum()
        if i == 0 or month[i] != month[i - 1]:
            new = member[i] / max(member[i].sum(), 1)
            change = new - weights
            sold = change < -1e-6
            value *= 1 - change[change > 0].sum() * rate_in + change[sold].sum() * rate_out
            value -= sold.sum() * cfg.dp_fee * (1 + cfg.gst) / cfg.capital
            weights = new
        curve.append(value)
    return pd.Series(curve, days) * cfg.capital


def index_fund(market, cfg, start, end):
    """Buy the NIFTY 50 fund once and do nothing. Dividends are included."""
    s = market.index_fund.loc[start:end]
    return s / s.iloc[0] * cfg.capital


def random_stock_test(market, trades, cfg, rounds=1000, seed=11):
    """Keep our exact dates and holding times, but pick random stocks from the universe.

    This separates "we picked good stocks" from "we were in the market at a good
    time". The random stocks come from the same list, so the missing-failures
    flaw in the data helps them as much as it helps us.
    """
    rng = np.random.default_rng(seed)
    price = market.close.ffill().to_numpy()
    days = market.close.index
    start, stop = days.get_indexer(trades.bought) - 1, days.get_indexer(trades.sold)
    names = market.close.columns.get_indexer(trades.ticker)
    size = trades.spent.to_numpy() / trades.spent.sum()
    ours = float((size * (price[stop, names] / price[start, names] - 1)).sum())
    growth = [price[b] / price[a] - 1 for a, b in zip(start, stop)]
    pools = [np.flatnonzero(u & np.isfinite(g)) for u, g in zip(market.universe.to_numpy()[start], growth)]
    random_results = np.zeros(rounds)
    for w, g, pool in zip(size, growth, pools):
        random_results += w * g[rng.choice(pool, rounds)]
    return {"our_average_trade": ours, "random_average_trade": float(random_results.mean()),
            "random_95th": float(np.quantile(random_results, .95)),
            "beats_share": float((random_results < ours).mean())}
