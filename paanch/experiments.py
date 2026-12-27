"""Questions we ask of the finished system. Nothing here changes the rules."""
from dataclasses import replace

import numpy as np

from . import engine, evaluate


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
                          "health_half": (40, 60)}.items():
        for v in values:
            tests[f"{field} = {v}"] = replace(cfg, **{field: v})
    return {name: _score(market, factors, c, start, end) for name, c in tests.items()}


def hidden_failures(result, cfg, years, wipeouts_per_year=(0, 0.5, 1, 2, 4), loss=0.8, rounds=2000, seed=5):
    """Our data has no companies that died. What if some of our holdings had?

    Pick random trades and turn each into an 80% loss. Returns the average
    yearly return left for each number of wipe-outs per year.
    """
    rng = np.random.default_rng(seed)
    t = result.trades
    start, end = cfg.capital, result.equity.iloc[-1]
    harm = -(t.spent * loss + t.profit).to_numpy()       # change in profit if this trade had lost 80%
    out = {}
    for rate in wipeouts_per_year:
        hits = rng.poisson(rate * years, rounds)
        ends = [end + harm[rng.choice(len(t), min(h, len(t)), replace=False)].sum() for h in hits]
        out[str(rate)] = float(np.mean([(max(e, 1) / start) ** (1 / years) - 1 for e in ends]))
    return out


def _score(market, factors, cfg, start, end):
    r = engine.run(market, factors, cfg, start, end)
    s = evaluate.summary(r.equity, r.trades)
    return {k: float(s[k]) for k in ("return_per_year", "sharpe", "max_drawdown", "trades")}
