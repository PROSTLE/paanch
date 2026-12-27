"""Simple rivals. If we cannot beat these, the factors are not worth having."""
import numpy as np
import pandas as pd

from .costs import buy_cost, sell_cost
from .engine import run
from .evaluate import summary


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


def random_scores_test(market, factors, cfg, start, end, rounds=200, seed=11):
    """Same engine, same market health, same stops and costs, but the stock scores are random.

    The random scores change as slowly as the real ones, so both trade about as
    often. They pick from the same list of stocks, so the missing failures in
    our data help them as much as they help us.
    """
    rng = np.random.default_rng(seed)
    days = market.close.index
    window = slice(days.searchsorted(pd.Timestamp(start)), days.searchsorted(pd.Timestamp(end), side="right"))
    member = market.universe.iloc[window]
    memory = [weekly_memory(factors[f].iloc[window]) for f in cfg.factors]
    results = []
    for _ in range(rounds):
        fake = dict(factors)
        for f, keep in zip(cfg.factors, memory):
            fake[f] = slow_random_ranks(member, keep, rng).reindex(days)
        r = run(market, fake, cfg, start, end)
        s = summary(r.equity)
        results.append((s["return_per_year"], s["sharpe"], s["max_drawdown"], len(r.trades)))
    return pd.DataFrame(results, columns=["return_per_year", "sharpe", "max_drawdown", "trades"])


def weekly_memory(scores):
    """How similar is a stock's score to its score a week earlier? 1 means unchanged."""
    return float(np.clip(scores.iloc[5:].corrwith(scores.shift(5).iloc[5:], axis=1).mean(), 0, 0.999))


def slow_random_ranks(member, keep, rng):
    """Random numbers that drift from week to week, ranked 0 to 100 among tradable stocks."""
    step = keep ** (1 / 5)
    noise = rng.standard_normal(member.shape)
    x = np.empty_like(noise)
    x[0] = noise[0]
    for i in range(1, len(x)):
        x[i] = step * x[i - 1] + np.sqrt(1 - step ** 2) * noise[i]
    return pd.DataFrame(x, member.index, member.columns).where(member).rank(axis=1, pct=True) * 100
