"""Questions we ask of the finished system. Nothing here changes the rules."""
from dataclasses import replace

import numpy as np

from . import engine, evaluate
from .costs import buy_cost, sell_cost


def remove_one_factor(market, factors, cfg, start, end):
    """Did each factor help? Take it away and run everything again."""
    tests = {"all five": cfg}
    for f in cfg.factors:
        tests[f"without {f}"] = replace(cfg, factors=tuple(x for x in cfg.factors if x != f))
    tests["without market_health"] = replace(cfg, use_health=False)
    return {name: _score(market, factors, c, start, end) for name, c in tests.items()}


def higher_costs(market, factors, cfg, start, end):
    """How much slippage can we take before the result falls apart?"""
    return {f"slippage {s:.2%} each side": _score(market, factors, replace(cfg, slippage=s), start, end)
            for s in (0.0, 0.001, 0.002, 0.003, 0.005)}


def nearby_settings(market, factors, cfg, start, end):
    """If only our exact numbers work, we got lucky. Move each one a little."""
    tests = {"as chosen": cfg}
    for field, values in {"stop_atr": (4, 6), "buy_score": (70, 80), "sell_score": (45, 55),
                          "health_half": (40, 60), "max_weight": (0.06, 0.10)}.items():
        for v in values:
            tests[f"{field} = {v}"] = replace(cfg, **{field: v})
    return {name: _score(market, factors, c, start, end) for name, c in tests.items()}


def same_trades_other_costs(result, cfg):
    """Keep every trade and share count, change only the slippage. More slippage must always cost more."""
    t, out = result.trades, {}
    bare_buy, bare_sell = t.buy_price / (1 + cfg.slippage), t.sell_price / (1 - cfg.slippage)
    for s in (0.0, 0.001, 0.002, 0.003, 0.005):
        spent = t.shares * bare_buy * (1 + s)
        got = t.shares * bare_sell * (1 - s)
        profit = sum(g - sell_cost(g, cfg) - b - buy_cost(b, cfg) for g, b in zip(got, spent))
        out[f"{s:.2%}"] = float(profit)
    return out


def tiny_changes(market, factors, cfg, start, end):
    """How much does the result move when slippage changes by almost nothing?"""
    return {f"{s:.3%}": _score(market, factors, replace(cfg, slippage=s), start, end)
            for s in np.arange(0.0005, 0.00151, 0.0001)}


def momentum_only(market, factors, cfg, start, end):
    """Is the five-factor system worth its extra parts?"""
    one = replace(cfg, factors=("momentum",))
    return {"momentum only": _score(market, factors, replace(one, use_health=False), start, end),
            "momentum and market health": _score(market, factors, one, start, end)}


def factor_overlap(factors, cfg, start, end):
    """Average correlation between each pair of stock factors on the same day."""
    t = {f: factors[f].loc[start:end].iloc[::5] for f in cfg.factors}
    return {a: {b: float(t[a].corrwith(t[b], axis=1).mean()) for b in cfg.factors} for a in cfg.factors}


def how_often_it_matters(market, factors, cfg, start, end):
    """Share of stocks bought by all factors together that would not be bought without this one."""
    days = market.universe.loc[start:end].index[::5]
    total = sum(factors[f].loc[days] for f in cfg.factors)
    n = len(cfg.factors)
    buys = total / n >= cfg.buy_score
    out = {}
    for f in cfg.factors:
        others = (total - factors[f].loc[days]) / (n - 1) >= cfg.buy_score
        out[f] = float((buys & ~others).to_numpy().sum() / buys.to_numpy().sum())
    health = factors["health"]["health"].loc[days]
    out["market_health"] = float(buys.sum(axis=1)[health < cfg.health_stop].sum() / buys.to_numpy().sum())
    return out


def without_best_stock(market, factors, cfg, result, start, end):
    """How much of the profit came from one lucky stock? Ban our best one and run again."""
    profit = result.trades.groupby("ticker").profit.sum()
    best = profit.idxmax()
    banned = replace(market, universe=market.universe.assign(**{best: False}))
    share = float(profit.max() / result.trades.profit.sum())
    return {"stock": best, "share_of_profit": share, **_score(banned, factors, cfg, start, end)}


def hidden_failures(result, cfg, years, wipeouts_per_year=(0, 0.5, 1, 2, 4), loss=0.8, rounds=2000, seed=5):
    """Our data has no companies that died. What if some of our holdings had?

    Pick random trades and turn each into an 80% loss. A dead company hurts every
    sleeve that holds it, so lots of the same stock held at the same time are hit
    too. Returns the average yearly return left for each number of wipe-outs a year.
    """
    rng = np.random.default_rng(seed)
    t = result.trades
    harm = -(t.spent * loss + t.profit).to_numpy()       # change in profit if this lot had lost 80%
    same = [np.flatnonzero((t.ticker == x.ticker) & (t.bought <= x.sold) & (t.sold >= x.bought)) for x in t.itertuples()]
    start, end = cfg.capital, result.equity.iloc[-1]
    out = {}
    for rate in wipeouts_per_year:
        growth = []
        for hits in rng.poisson(rate * years, rounds):
            hurt = {i for k in rng.choice(len(t), min(hits, len(t)), replace=False) for i in same[k]}
            left = max(end + harm[list(hurt)].sum(), 1) if hurt else end
            growth.append((left / start) ** (1 / years) - 1)
        out[str(rate)] = float(np.mean(growth))
    return out


def _score(market, factors, cfg, start, end):
    r = engine.run(market, factors, cfg, start, end)
    s = evaluate.summary(r.equity, r.trades)
    return {k: float(s[k]) for k in ("return_per_year", "sharpe", "max_drawdown", "trades")}
