"""Test the brain.

  python -m brain.study dev      the design years, 2016 to 2022. Run as often as you like
  python -m brain.study final    2023 to 2026. Meant to be run once, after the brain is frozen
"""
import json
import pathlib
import sys
from dataclasses import replace
from multiprocessing import Pool

import numpy as np
import pandas as pd

from brain.brain import Situation, live
from paanch import data, engine, evaluate, factors
from paanch.config import Config

HOME = pathlib.Path(__file__).parents[1]
OUT = HOME / "brain" / "results"
SLIPPAGE = np.arange(0.0005, 0.00151, 0.0001)
CONTROLS = 20


def load(end):
    """Prices up to one day and nothing after it."""
    cfg = Config()
    prices = pd.read_parquet(HOME / "data" / "prices.parquet", filters=[("date", "<=", pd.Timestamp(end))])
    actions, splits = (pd.read_csv(p, parse_dates=["date"]) for p in (data.ACTIONS, data.SPLITS))
    market = data.build(prices, cfg, actions, splits)
    scores = factors.compute_all(market, cfg)
    return cfg, market, scores, Situation(market, scores, cfg)


def trade(table, cfg, market, scores, start, end, slippage):
    """Paanch's engine with somebody else's stock scores. Stops, costs, sizes and market health stay the same."""
    scores = {**scores, "momentum": pd.DataFrame(table, market.close.index, market.close.columns)}   # lent name, see learning/
    return engine.run(market, scores, replace(cfg, factors=("momentum",), slippage=slippage), start, end)


def measure(result):
    s = evaluate.summary(result.equity, result.trades)
    return {k: float(s[k]) for k in ("return_per_year", "sharpe", "max_drawdown")}


def get_ready(end):
    global READY
    READY = load(end)


def control(job):
    seed, start, end = job
    alone, _, _, record = live(READY[3], scramble=seed)
    first = READY[3].days.searchsorted(pd.Timestamp(start))
    return {"seed": seed, "grade": float(np.mean([g for d, g, _ in record if d >= first])),
            **measure(trade(alone, *READY[:3], start, end, READY[0].slippage))}


def main(name):
    cfg = Config()
    start, end = (cfg.dev_start, cfg.dev_end) if name == "dev" else (cfg.locked_start, cfg.locked_end)
    if name == "final" and (OUT / "final.json").exists():
        raise SystemExit("The held-back years were already used for the brain. The result stands.")
    get_ready(end)
    _, market, scores, seen = READY
    alone, team, diary, record = live(seen)
    first = seen.days.searchsorted(pd.Timestamp(start))
    graded = [r for r in record if r[0] >= first]
    out, curves = {"period": [start, end]}, {}
    for who, table in (("paanch", seen.paanch), ("brain", alone), ("team", team)):
        runs = {f"{s:.2%}": trade(table, cfg, market, scores, start, end, s) for s in SLIPPAGE}
        curves[who] = runs["0.10%"].equity
        out[who] = {"as_run": measure(runs["0.10%"]), "settings": {k: measure(r) for k, r in runs.items()}}
    out["grade"] = {"brain": float(np.mean([r[1] for r in graded])), "paanch": float(np.mean([r[2] for r in graded]))}
    out["vote"] = {str(seen.days[p["day"]].date()): round(p["vote"], 4) for p in diary}
    out["grades"] = {str(seen.days[d].date()): [round(a, 4), round(b, 4)] for d, a, b in record}
    with Pool(2, initializer=get_ready, initargs=(end,)) as pool:
        out["scrambled"] = pool.map(control, [(s, start, end) for s in range(CONTROLS)])
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(out, indent=1))
    pd.DataFrame(curves).round(0).to_csv(OUT / f"{name}_equity.csv", index_label="date")
    show(out)


def show(out):
    print(f"\n{out['period'][0]} to {out['period'][1]}. Medians over 11 slippage settings")
    ours = out["paanch"]["settings"]
    for who in ("paanch", "brain", "team"):
        r = out[who]["settings"]
        middle = {k: np.median([x[k] for x in r.values()]) for k in ("return_per_year", "sharpe", "max_drawdown")}
        better = [sum(r[s][k] > ours[s][k] for s in r) for k in middle]
        print(f"  {who:8}{middle['return_per_year']:7.1%} a year   Sharpe {middle['sharpe']:.2f}   worst fall {middle['max_drawdown']:.1%}"
              + ("" if who == "paanch" else f"   better than Paanch at {better} of 11"))
    s, b = out["scrambled"], out["brain"]["as_run"]
    print(f"  grade: brain {out['grade']['brain']:.3f}, Paanch {out['grade']['paanch']:.3f}, scrambled brains {min(x['grade'] for x in s):.3f} to {max(x['grade'] for x in s):.3f}")
    print(f"  the brain beats {sum(b['return_per_year'] > x['return_per_year'] for x in s)} of {len(s)} scrambled brains on return, "
          f"{sum(b['sharpe'] > x['sharpe'] for x in s)} on Sharpe. Their best: {max(x['return_per_year'] for x in s):.1%}, {max(x['sharpe'] for x in s):.2f}")


if __name__ == "__main__":
    if sys.argv[1:] not in (["dev"], ["final"]):
        raise SystemExit(__doc__)
    main(sys.argv[1])
