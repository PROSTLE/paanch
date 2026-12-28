"""2005 to 2014, with the 2008 crash: years this project had never looked at. See PLAN.md, "The 2008 test".

  python -m before2015.study fetch     download prices from 2003 and every split since (needs the internet, about 10 minutes)
  python -m before2015.study run       meant to be run once

The same frozen rules, engine and brain. Only the prices are different.
"""
import json
import pathlib
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

from brain.brain import Situation, live
from brain.study import SLIPPAGE, measure, trade
from paanch import baselines, data, evaluate, factors
from paanch.config import Config

HOME = pathlib.Path(__file__).parents[1]
OUT = HOME / "before2015" / "results"
PRICES, SPLITS = HOME / "data" / "older.parquet", OUT / "splits.csv"
START, END = "2005-01-01", "2014-12-31"
SIMPLE = np.array([1 / 2, 1 / 3, 2 / 3, 1 / 4, 1 / 5, 2 / 5, 1 / 10, 1 / 20])      # what a split or bonus can do to a price
LARGEST = 0.5                                  # an overnight move above this is not a real one ...
REAL = {("2008-10-27", "UNITECH")}             # ... except here: down 51% on 24 October 2008 (Tribune, Business Standard)


def without_thin_days(long):
    """Four Saturdays with special trading, for which Yahoo has 27 stocks or fewer. No day to trade the top 200 on."""
    count = long.groupby("date").size()
    thin = count.index[count < 0.5 * count.rolling(21, center=True, min_periods=5).median()]
    return long[~long.date.isin(thin)]


def broken_prices(long):
    """Rows with a price that cannot be: a spike that is gone again days later, or a price that moves
    more than half within one day. Removed before anything else is worked out."""
    close = long.pivot(index="date", columns="ticker", values="close").astype("float64")
    usual = close.apply(lambda c: c.dropna().rolling(11, center=True, min_periods=6).median()).reindex(close.index)
    spike = (close / usual - 1).stack()
    spike = spike[(spike > LARGEST) | (spike < -LARGEST)].index
    inside = long[(long.open / long.close > 1 + LARGEST) | (long.open / long.close < 1 - LARGEST) | (long.close / long.open > 1 + LARGEST)]
    rows = sorted(set(spike) | set(zip(inside.date, inside.ticker)))
    return pd.DataFrame([{"date": d, "ticker": n, "kind": "bad price", "ratio": np.nan} for d, n in rows if n not in data.INDEX_NAMES])


def repairs(long, cfg):
    """What we put right in the old prices. Fixed before any result was seen (PLAN.md, "The 2008 test").

    1. Broken rows are removed.
    2. An overnight fall of more than 25% within 4% of a simple ratio, still there a week later: a split.
    3. Any other overnight move of more than 50%, up or down: a demerger or a fault in the data, so nobody gains
       or loses from it. The exception is Unitech in October 2008, which the newspapers confirm.
    4. A fall that such a move undoes within two weeks belongs to the same fault.
    Every other jump is left alone, crashes included.
    """
    broken = broken_prices(long)
    market = data.build(long, cfg, broken)
    found, falls = [], []
    for g in market.log["unexplained_gaps"]:
        day, name = pd.Timestamp(g["date"]), g["ticker"]
        d = market.close.index.get_loc(day)
        before, after = market.close[name].iloc[max(0, d - 5):d].median(), market.close[name].iloc[d:d + 5].median()
        step = market.open[name].iloc[d] / market.close[name].iloc[:d].ffill().iloc[-1]
        ratio = SIMPLE[np.argmin(np.abs(SIMPLE / step - 1))]
        if step < 0.75 and abs(step / ratio - 1) < 0.04 and abs(after / before / ratio - 1) < 0.10:
            found.append({"date": day, "ticker": name, "kind": "split", "ratio": round(1 / ratio, 4)})
        elif abs(step - 1) > LARGEST and (g["date"], name) not in REAL:
            found.append({"date": day, "ticker": name, "kind": "demerger or fault", "ratio": np.nan})
            found += [{"date": f, "ticker": name, "kind": "demerger or fault", "ratio": np.nan} for f, n, fall in falls
                      if n == name and (day - f).days <= 14 and abs(fall * step - 1) < 0.10]
        elif step < 0.75:
            falls.append((day, name, step))
    return pd.concat([broken, pd.DataFrame(found, columns=["date", "ticker", "kind", "ratio"])]).sort_values(["date", "ticker"], ignore_index=True)


def load():
    cfg = replace(Config(), dev_start=START, dev_end=END)
    long = without_thin_days(pd.read_parquet(PRICES, filters=[("date", "<=", pd.Timestamp(END))]))
    actions = repairs(long, cfg)
    market = data.build(long, cfg, actions, pd.read_csv(SPLITS, parse_dates=["date"]))
    index = long[long.ticker == "^NSEI"].set_index("date").close.reindex(market.close.index).ffill()
    return cfg, market, factors.compute_all(market, cfg), actions, index


def fetch():
    import fetch_data as f
    names = (HOME / "data" / "tickers.txt").read_text().split()
    p, _ = f.in_batches([n + ".NS" for n in names] + f.INDICES, tries=2, start="2003-01-01", end="2015-01-10")
    p["date"] = pd.to_datetime(p["date"]).dt.tz_localize(None).dt.normalize()
    p["volume"] = p["volume"].astype("float64")
    p.drop_duplicates(["ticker", "date"]).sort_values(["ticker", "date"]).to_parquet(PRICES, index=False)
    fetch_splits()


def fetch_splits():
    import fetch_data as f
    names = data.build(pd.read_parquet(PRICES), Config()).close.columns
    OUT.mkdir(exist_ok=True)
    f.fetch_splits(names, start="2003-01-01").to_csv(SPLITS, index=False)


def run():
    if (OUT / "result.json").exists():
        raise SystemExit("These years were already used. The result stands.")
    cfg, market, scores, actions, index = load()
    actions.to_csv(OUT / "corrected.csv", index=False)
    seen = Situation(market, scores, cfg)
    alone, team, _, record = live(seen)
    out = {"period": [START, END], "stocks": int(market.close.shape[1]), "corrected": actions.kind.value_counts().to_dict(),
           "left_alone": [g for g in market.log["unexplained_gaps"]], "settings": {}, "pauses": {}}
    curves, invested = {}, {}
    for who, table in (("paanch", seen.paanch), ("brain", alone), ("team", team)):
        runs = {f"{s:.2%}": trade(table, cfg, market, scores, START, END, s) for s in SLIPPAGE}
        out["settings"][who] = {k: measure(r) for k, r in runs.items()}
        main_run = runs["0.10%"]
        curves[who], invested[who], out["pauses"][who] = main_run.equity, main_run.invested, main_run.pauses
        if who == "paanch":
            trades = main_run.trades
    equal = {f"{s:.2%}": baselines.equal_weight(market, replace(cfg, slippage=s), START, END) for s in SLIPPAGE}
    out["settings"]["equal_weight"] = {k: {m: float(evaluate.summary(e)[m]) for m in ("return_per_year", "sharpe", "max_drawdown")} for k, e in equal.items()}
    curves["equal_weight"] = equal["0.10%"]
    curves = pd.DataFrame(curves)
    curves["nifty"] = index.reindex(curves.index)
    out["by_year"] = {k: {str(y): float(v) for y, v in evaluate.by_year(curves[k].dropna()).items()} for k in curves}
    crash = curves.loc["2008-01-01":"2009-03-31"]
    out["crash"] = {k: {"change": float(crash[k].iloc[-1] / crash[k].iloc[0] - 1), "worst": float(evaluate.drawdown(crash[k]).min())} for k in crash}
    out["crash"]["paanch"]["invested"] = float(invested["paanch"].loc["2008-01-01":"2009-03-31"].mean())
    out["grade"] = {"brain": float(np.mean([r[1] for r in record])), "paanch": float(np.mean([r[2] for r in record]))}
    (OUT / "result.json").write_text(json.dumps(out, indent=1))
    curves.assign(health=scores["health"]["health"].reindex(curves.index), invested=invested["paanch"]).round(4).to_csv(OUT / "equity.csv", index_label="date")
    trades.sort_values("bought").to_csv(OUT / "trades.csv", index=False, float_format="%.4f")
    show(out)


def show(out):
    print(f"\n{out['period'][0]} to {out['period'][1]}, {out['stocks']} stocks were ever in the top 200. Medians over 11 slippage settings")
    ours = out["settings"]["paanch"]
    for who, runs in out["settings"].items():
        m = {k: np.median([r[k] for r in runs.values()]) for k in ("return_per_year", "sharpe", "max_drawdown")}
        better = [sum(ours[s][k] > runs[s][k] for s in ours) for k in m]
        print(f"  {who:14}{m['return_per_year']:7.1%} a year   Sharpe {m['sharpe']:.2f}   worst fall {m['max_drawdown']:.1%}" + ("" if who == "paanch" else f"   Paanch better at {better} of 11"))
    print("  January 2008 to March 2009:", {k: f"{v['change']:.1%}, worst {v['worst']:.1%}" for k, v in out["crash"].items()})
    print("  splits put right:", out["corrected"], "  jumps left alone:", len(out["left_alone"]), "  sold everything:", out["pauses"])


if __name__ == "__main__":
    commands = {"fetch": fetch, "splits": fetch_splits, "run": run}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
