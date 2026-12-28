"""2005 to 2014, with the 2008 crash: years this project had never looked at. See PLAN.md, "The 2008 test".

  python -m before2015.study fetch     download prices from 2003 and every split since (needs the internet, about 10 minutes)
  python -m before2015.study run       the first run, meant to be run once
  python -m before2015.study again     the second run: repairs that never look at later prices, five real crashes kept
  python -m before2015.study cut       delete the future and see whether the past changes, for both ways of repairing
  python -m before2015.study events    list the big falls and the worst days for the page
  python -m before2015.study check     afterwards: is it luck, and is it the repaired prices?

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
from paanch import baselines, data, engine, evaluate, events, factors, future_check
from paanch.config import Config

HOME = pathlib.Path(__file__).parents[1]
OUT = HOME / "before2015" / "results"
PRICES, SPLITS = HOME / "data" / "older.parquet", OUT / "splits.csv"
AGAIN = OUT / "again"
CONFIRMED = HOME / "before2015" / "confirmed_crashes.csv"
START, END = "2005-01-01", "2014-12-31"
SIMPLE = np.array([1 / 2, 1 / 3, 2 / 3, 1 / 4, 1 / 5, 2 / 5, 1 / 10, 1 / 20])      # what a split or bonus can do to a price
LARGEST = 0.5                                  # an overnight move above this is not a real one ...
REAL = {("2008-10-27", "UNITECH")}             # ... except here: down 51% on 24 October 2008 (Tribune, Business Standard)


def without_thin_days(long):
    """Four Saturdays with special trading, for which Yahoo has 27 stocks or fewer, and two days in 2004 before the test.
    Compared with the 20 days before, so that no later day has a say."""
    count = long.groupby("date").size()
    thin = count.index[count < 0.5 * count.rolling(20, min_periods=5).median().shift(1)]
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
    """The first version, used by the first run. It looks at later prices and it erased three real crashes. Kept as it was.
    Fixed before any result was seen (PLAN.md, "The 2008 test").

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


def evening_repairs(long, real=None):
    """The second version of repairs(). Each day is judged with the prices up to that evening and nothing later.

    1. A price that moves more than half within one day, or from one close to the next: the row is left out.
    2. An overnight fall of more than 25% within 4% of a simple ratio: a split.
    3. Any other overnight move of more than 50%: a demerger or a fault, so nobody gains or loses from it.
    Days in confirmed_crashes.csv are real, with a source for each, and are never touched.
    """
    real = set(zip(*[pd.read_csv(CONFIRMED)[c] for c in ("date", "ticker")])) if real is None else real
    # Holidays that Yahoo filled with copies. data.build drops them by the same rule.
    copy = (long.high == long.low) & (long.open == long.close) & (long.volume == 0)
    long = long[~(copy.groupby(long.date).transform("mean") > 0.9)]
    found = []
    for name, t in long[~long.ticker.isin(data.INDEX_NAMES)].groupby("ticker"):
        last = np.nan
        for day, open_, close in zip(t.date, (t.open * t.adj_close / t.close).to_numpy(), t.adj_close.to_numpy()):      # without dividends
            if last != last or (str(day.date()), name) in real:
                last = close
                continue
            step, inside = open_ / last, close / open_
            if abs(inside - 1) > LARGEST:
                found.append((day, name, "bad price", np.nan))
                continue
            ratio = SIMPLE[np.argmin(np.abs(SIMPLE / step - 1))]
            if step < 0.75 and abs(step / ratio - 1) < 0.04:
                found.append((day, name, "split", round(1 / ratio, 4)))
            elif abs(step - 1) > LARGEST:
                found.append((day, name, "demerger or fault", np.nan))
            elif abs(close / last - 1) > LARGEST:
                found.append((day, name, "bad price", np.nan))
                continue
            last = close
    return pd.DataFrame(found, columns=["date", "ticker", "kind", "ratio"]).sort_values(["date", "ticker"], ignore_index=True)


def load(repair=None, until=END):
    """The market as the test sees it. repair: evening_repairs (the default) or repairs, the first version."""
    cfg = replace(Config(), dev_start=START, dev_end=END)
    long = without_thin_days(pd.read_parquet(PRICES, filters=[("date", "<=", pd.Timestamp(until))]))
    actions = repairs(long, cfg) if repair is repairs else evening_repairs(long)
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


def run(folder=OUT, repair=repairs):
    if (folder / "result.json").exists():
        raise SystemExit("This was already run. The result stands.")
    folder.mkdir(exist_ok=True)
    cfg, market, scores, actions, index = load(repair)
    actions[actions.ticker.isin(market.close.columns)].to_csv(folder / "corrected.csv", index=False)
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
    index = index.reindex(curves.index)
    curves["nifty"] = index / index.dropna().iloc[0] * cfg.capital       # Rs 10 lakh in the index, not its raw level
    out["by_year"] = {k: {str(y): float(v) for y, v in evaluate.by_year(curves[k].dropna()).items()} for k in curves}
    crash = curves.loc["2008-01-01":"2009-03-31"]
    out["crash"] = {k: {"change": float(crash[k].iloc[-1] / crash[k].iloc[0] - 1), "worst": float(evaluate.drawdown(crash[k]).min())} for k in crash}
    out["crash"]["paanch"]["invested"] = float(invested["paanch"].loc["2008-01-01":"2009-03-31"].mean())
    out["grade"] = {"brain": float(np.mean([r[1] for r in record])), "paanch": float(np.mean([r[2] for r in record]))}
    (folder / "result.json").write_text(json.dumps(out, indent=1))
    curves.assign(health=scores["health"]["health"].reindex(curves.index), invested=invested["paanch"]).round(4).to_csv(folder / "equity.csv", index_label="date")
    trades.sort_values("bought").to_csv(folder / "trades.csv", index=False, float_format="%.4f")
    show(out)


def cut():
    """Delete everything after a date, prepare the prices again, and compare every score and every trade up to that date."""
    rows = []
    for way in (repairs, evening_repairs):
        cfg, market, scores, _, _ = load(way)
        for until in ("2005-04-11", "2008-01-22", "2009-03-27", "2011-06-21", "2013-08-02"):
            _, m, s, _, _ = load(way, until)
            names, days = m.close.columns.union(market.close.columns), m.close.index
            a, b = (sum(t[f].reindex(index=days, columns=names) for f in cfg.factors) / len(cfg.factors) for t in (scores, s))
            wrong = ((a - b).abs() > 1e-6) | (a.isna() != b.isna())
            full, short = (engine.run(x, y, cfg, START, until) for x, y in ((market, scores), (m, s)))
            t, u = (r.trades[future_check.SAME].sort_values(future_check.SAME[:3]).reset_index(drop=True) for r in (full, short))
            rows.append({"repairs": way.__name__, "future deleted after": until, "scores compared": int((a.notna() | b.notna()).loc[START:].sum().sum()),
                         "different scores": int(wrong.loc[START:].sum().sum()),
                         "largest score difference": round(float((a - b).loc[START:].abs().max().max()), 2), "trades": len(t), "same trades": t.equals(u),
                         "largest difference in rupees": round(float((full.equity - short.equity).abs().max()), 2)})
            print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(OUT / "future_check.csv", index=False)


def list_events():
    """Every fall of 10% or more and the worst days, for the page. The same rule as for the later years."""
    cfg, market, scores, _, _ = load()
    curves = pd.read_csv(AGAIN / "equity.csv", index_col="date", parse_dates=True).rename(columns={"nifty": "nifty_fund"})
    names = pd.read_csv(HOME / "data" / "events.csv", parse_dates=["first", "last"])
    average, health = events.average_stock(market, START, END), scores["health"]["health"]
    out = {"falls": events.table_of_falls(average, health, [curves], names), "days": events.worst_days(average, health, [curves], names)}
    (AGAIN / "events.json").write_text(json.dumps(out, indent=1))
    for r in out["falls"]:
        print(r["top"], r["bottom"], r["over"], *(f"{r[k]:.1%}" if r[k] == r[k] and r[k] is not None else "-" for k in ("average", "paanch", "nifty_fund")), round(r["health"]), r["what"])
    for r in out["days"]:
        print(r["day"], f"{r['average']:.1%} {r['paanch']:.1%}", round(r["health"]), r["what"])


def check():
    """Added after the result was known, to try to break it. Nothing in the result changes."""
    cfg, market, scores, actions, _ = load()
    curves = pd.read_csv(AGAIN / "equity.csv", index_col="date", parse_dates=True)
    ours = json.loads((AGAIN / "result.json").read_text())["settings"]["paanch"]["0.10%"]
    lead = evaluate.sharpe_difference_interval(curves.paanch, curves.equal_weight)
    luck = baselines.random_scores_test(market, scores, cfg, START, END, rounds=100)
    random = {"rounds": len(luck), "middle": luck.median().to_dict(), "best": {k: float(luck[k].max()) for k in ("return_per_year", "sharpe", "max_drawdown")},
              "beaten": {k: int((luck[k] < ours[k]).sum()) for k in ("return_per_year", "sharpe", "max_drawdown")}}
    # The hardest version of "bad data did it": throw out every stock that ever needed a repair.
    long = without_thin_days(pd.read_parquet(PRICES, filters=[("date", "<=", pd.Timestamp(END))]))
    clean = data.build(long[~long.ticker.isin(actions.ticker)], cfg, None, pd.read_csv(SPLITS, parse_dates=["date"]))
    clean_scores = factors.compute_all(clean, cfg)
    seen = Situation(clean, clean_scores, cfg)
    runs = {"paanch": {}, "equal_weight": {}}
    for s in SLIPPAGE:
        runs["paanch"][f"{s:.2%}"] = measure(trade(seen.paanch, cfg, clean, clean_scores, START, END, s))
        e = evaluate.summary(baselines.equal_weight(clean, replace(cfg, slippage=s), START, END))
        runs["equal_weight"][f"{s:.2%}"] = {m: float(e[m]) for m in ("return_per_year", "sharpe", "max_drawdown")}
    # Small changes in slippage move the day the 20% limit is reached, and with it the loss in the crash.
    crash, (_, old_market, old_scores, _, _) = {}, load(repairs)
    for way, m, f in (("first", old_market, old_scores), ("again", market, scores)):
        parts = [trade(Situation(m, f, cfg).paanch, cfg, m, f, START, END, s).equity.loc["2008-01-01":"2009-03-31"] for s in SLIPPAGE]
        crash[way] = [round(float(p.iloc[-1] / p.iloc[0] - 1), 4) for p in parts]
    out = {"sharpe_lead": lead, "random": random, "ours": ours, "crash": crash, "thrown_out": int(market.close.columns.isin(actions.ticker).sum()), "clean": runs}
    (AGAIN / "checks.json").write_text(json.dumps(out, indent=1, default=float))
    print("lead in Sharpe over equal weight, 90% range:", lead)
    print("the same system with random scores:", random)
    for who, r in runs.items():
        print(f"  without repaired stocks, {who:13}", {k: round(float(np.median([v[k] for v in r.values()])), 3) for k in ("return_per_year", "sharpe", "max_drawdown")})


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
    commands = {"fetch": fetch, "splits": fetch_splits, "run": run, "again": lambda: run(AGAIN, evening_repairs), "cut": cut, "check": check, "events": list_events}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
