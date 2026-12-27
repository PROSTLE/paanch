"""Simple rivals. If we cannot beat these, the factors are not worth having."""
import numpy as np
import pandas as pd

from .costs import buy_cost, sell_cost
from .engine import run
from .evaluate import summary
from .factors import rank_in_universe


def equal_weight(market, cfg, start, end):
    """Hold all 200 stocks equally, rebalanced monthly, with percentage costs and slippage.

    Fractions of a share are allowed, and we leave out the flat Rs 20 fee per sale. A sensible investor would not pay it
    on 100 tiny trims a month, and charging it would make this rival too easy to beat.
    """
    days = market.close.loc[start:end].index
    r = market.close.pct_change(fill_method=None).loc[days].fillna(0).to_numpy()
    member = market.universe.to_numpy()[market.close.index.get_indexer(days)]
    month = days.to_period("M")
    rate_in = buy_cost(1, cfg) + cfg.slippage
    rate_out = sell_cost(1, cfg) - cfg.dp_fee * (1 + cfg.gst) + cfg.slippage
    weights, value, curve = np.zeros(r.shape[1]), 1.0, []
    for i in range(len(days)):
        weights = weights * (1 + r[i])
        if weights.sum() > 0:
            value *= weights.sum()
            weights /= weights.sum()
        if i == 0 or month[i] != month[i - 1]:
            new = member[i] / max(member[i].sum(), 1)
            change = new - weights
            value *= 1 - change[change > 0].sum() * rate_in + change[change < 0].sum() * rate_out
            weights = new
        curve.append(value)
    return pd.Series(curve, days) * cfg.capital


def same_cash_level(equal, invested):
    """The equal-weight portfolio, but holding cash exactly when we did.

    If this does as well as we do, our edge is only in when we were in the market.
    Yesterday's level is used, and changing it is free, which favours this rival.
    """
    r = equal.pct_change().fillna(0) * invested.shift(1).fillna(0)
    return (1 + r).cumprod() * equal.iloc[0]


def index_fund(market, cfg, start, end):
    """Buy the NIFTY 50 fund once and do nothing. Dividends are included."""
    s = market.index_fund.loc[start:end]
    return s / s.iloc[0] * cfg.capital


def random_scores_test(market, factors, cfg, start, end, rounds=200, seed=11):
    """Same engine, same market health, same stops and costs, but the stock scores are random.

    The random scores change as slowly as the real ones and agree with each other
    as often as the real ones, so both trade about as much. They pick from the
    same list of stocks, so the missing failures in our data help them as much
    as they help us.
    """
    rng = np.random.default_rng(seed)
    days = market.close.index
    window = slice(days.searchsorted(pd.Timestamp(start)), days.searchsorted(pd.Timestamp(end), side="right"))
    member = market.universe.iloc[window]
    memory = [weekly_memory(factors[f].iloc[window]) for f in cfg.factors]
    overlap = average_overlap([factors[f].iloc[window] for f in cfg.factors])
    results = []
    for _ in range(rounds):
        fake = dict(factors)
        shared = slow_random(member.shape, float(np.mean(memory)), rng)
        for f, keep in zip(cfg.factors, memory):
            mixed = np.sqrt(overlap) * shared + np.sqrt(1 - overlap) * slow_random(member.shape, keep, rng)
            table = pd.DataFrame(mixed, member.index, member.columns)
            fake[f] = rank_in_universe(table, member).reindex(days)
        r = run(market, fake, cfg, start, end)
        s = summary(r.equity)
        results.append((s["return_per_year"], s["sharpe"], s["max_drawdown"], len(r.trades), r.invested.mean()))
    return pd.DataFrame(results, columns=["return_per_year", "sharpe", "max_drawdown", "trades", "invested"])


def weekly_memory(scores):
    """How similar is a stock's score to its score a week earlier? 1 means unchanged."""
    return float(np.clip(scores.iloc[5:].corrwith(scores.shift(5).iloc[5:], axis=1).mean(), 0, 0.999))


def average_overlap(tables):
    """Average correlation between two different factors on the same day."""
    pairs = [a.iloc[::5].corrwith(b.iloc[::5], axis=1).mean()
             for i, a in enumerate(tables) for b in tables[i + 1:]]
    return float(np.clip(np.mean(pairs), 0, 1)) if pairs else 0.0


def slow_random(shape, keep, rng):
    """Random numbers for each stock that drift from week to week."""
    step = keep ** (1 / 5)
    x = rng.standard_normal(shape)
    for i in range(1, len(x)):
        x[i] = step * x[i - 1] + np.sqrt(1 - step ** 2) * x[i]
    return x
