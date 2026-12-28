"""Paanch command line.

  python run.py demo                      whole system on a made-up market, no download needed
  python run.py dev                       development years, run as often as you like
  python run.py final                     locked years, meant to be run once; every run is recorded
  python run.py explain TITAN 2022-06-24  why the system said BUY, SELL or STAY OUT
  python run.py check                     delete the future at six dates and see that the past does not change
  python run.py report                    write REPORT.md and the dashboard from saved results
  python run.py today                     fetch the newest prices and write this week's answers
  python run.py live                      open the dashboard with latest prices, charts and news
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
from dataclasses import asdict
from datetime import datetime, timezone

import pandas as pd

from paanch import baselines, data, engine, evaluate, experiments, factors, future_check
from paanch.config import Config
from paanch.decision import decide

HERE = pathlib.Path(__file__).parent
RESULTS = HERE / "results"
PRICES = HERE / "data" / "prices.parquet"
FINAL_LOG = RESULTS / "final_runs.json"


def load(cfg):
    if not PRICES.exists():
        raise SystemExit("No price data yet. Run `python fetch_data.py` first, or try `python run.py demo`.")
    market = data.load(PRICES, cfg)
    for g in market.log["unexplained_gaps"]:
        print(f"WARNING: {g['ticker']} jumped {g['gap']:+.0%} overnight on {g['date']}. Check it, then add it to data/corporate_actions.csv.")
    return market, factors.compute_all(market, cfg)


def study(market, scores, cfg, start, end, rounds=1000):
    """Run the system, its rivals and the stress tests over one period."""
    result = engine.run(market, scores, cfg, start, end)
    equal = baselines.equal_weight(market, cfg, start, end)
    curves = {"paanch": result.equity, "equal_weight": equal,
              "equal_weight_same_cash": baselines.same_cash_level(equal, result.invested)}
    if market.index_fund is not None:
        curves["nifty_fund"] = baselines.index_fund(market, cfg, start, end)
    years = (result.equity.index[-1] - result.equity.index[0]).days / 365.25
    out = {
        "period": [str(result.equity.index[0].date()), str(result.equity.index[-1].date())],
        "paanch": evaluate.summary(result.equity, result.trades, cfg.monthly_target),
        **{k: evaluate.summary(v, target=cfg.monthly_target) for k, v in curves.items() if k != "paanch"},
        "by_year": {k: {str(y): float(v) for y, v in evaluate.by_year(c).items()} for k, c in curves.items()},
        "average_invested": float(result.invested.mean()),
        "pauses": result.pauses,
        "worst_lot": worst_lot(result, cfg),
        "best_stock": experiments.without_best_stock(market, scores, cfg, result, start, end),
        "random_scores": beat_random(market, scores, cfg, start, end, result, rounds),
        "sharpe_vs_rivals": {k: evaluate.sharpe_difference_interval(result.equity, v)
                             for k, v in curves.items() if k != "paanch"},
        "remove_one_factor": experiments.remove_one_factor(market, scores, cfg, start, end),
        "momentum_only": experiments.momentum_only(market, scores, cfg, start, end),
        "factor_overlap": experiments.factor_overlap(scores, cfg, start, end),
        "how_often_it_matters": experiments.how_often_it_matters(market, scores, cfg, start, end),
        "same_trades_other_costs": experiments.same_trades_other_costs(result, cfg),
        "tiny_changes": experiments.tiny_changes(market, scores, cfg, start, end),
        "simpler_across_costs": experiments.simpler_across_costs(market, scores, cfg, start, end),
        "stop_risk": stop_risk(result, market, scores, cfg),
        "costs": experiments.higher_costs(market, scores, cfg, start, end),
        "nearby": experiments.nearby_settings(market, scores, cfg, start, end),
        "hidden_failures": experiments.hidden_failures(result, cfg, years),
    }
    return out, result, pd.DataFrame(curves)


def beat_random(market, scores, cfg, start, end, result, rounds):
    luck = baselines.random_scores_test(market, scores, cfg, start, end, rounds)
    ours = evaluate.summary(result.equity)
    return {"rounds": rounds, "average_return": luck.return_per_year.mean(), "average_sharpe": luck.sharpe.mean(),
            "best_sharpe": luck.sharpe.max(), "sharpes": [round(x, 3) for x in luck.sharpe],
            "average_invested": luck.invested.mean(), "average_trades": luck.trades.mean(),
            "p_value": float(((luck.sharpe >= ours["sharpe"]).sum() + 1) / (rounds + 1)),
            "beats_share_sharpe": float((luck.sharpe < ours["sharpe"]).mean()),
            "beats_share_return": float((luck.return_per_year < ours["return_per_year"]).mean())}


def worst_lot(result, cfg):
    """Largest loss on one lot, as a share of its sleeve's money when we decided to buy it."""
    share = result.trades.profit / (result.trades.money_then / cfg.sleeves)
    return {"loss": float(share.min()), "over_limit": int((share < -1.1 * cfg.risk_per_stock).sum()), "lots": len(share)}


def stop_risk(result, market, scores, cfg):
    """What each lot would lose at its stop, worked out again from its shares and the average daily range.

    Orders are sized the evening before, from the closing price. A cheaper open buys more shares, so this
    can end up a little above the planned 1%.
    """
    t, atr = result.trades, scores["atr"].shift(1)       # the range known the evening before
    risk = [x.shares * cfg.stop_atr * atr.at[x.bought, x.ticker] * market.to_quoted.at[x.bought, x.ticker]
            / (x.money_then / cfg.sleeves) for x in t.itertuples()]
    return {"largest": float(max(risk)), "above_limit": sum(r > cfg.risk_per_stock * (1 + 1e-9) for r in risk), "lots": len(risk)}


def save(name, out, result, curves):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(out, indent=1, default=float))
    curves.round(0).to_csv(RESULTS / f"{name}_equity.csv", index_label="date")
    t = result.trades.sort_values("bought")
    t.to_csv(RESULTS / f"{name}_trades.csv", index=False, float_format="%.4f")
    curves.apply(evaluate.monthly_returns).round(4).to_csv(RESULTS / f"{name}_months.csv", index_label="month")


def show(out):
    print(f"\n{out['period'][0]} to {out['period'][1]}, after costs")
    print(f"{'':24}{'a year':>9}{'Sharpe':>8}{'over 6% cash':>14}{'worst fall':>12}{'months >= 1%':>14}")
    for k in ("paanch", "nifty_fund", "equal_weight", "equal_weight_same_cash"):
        if k in out:
            s = out[k]
            print(f"{k:24}{s['return_per_year']:>9.1%}{s['sharpe']:>8.2f}{s['sharpe_over_cash']:>14.2f}{s['max_drawdown']:>12.1%}{s['months_hit_target']:>14.0%}")
    s, r = out["paanch"], out["random_scores"]
    print(f"\n{s['trades']} trades, {s['win_rate']:.0%} won. Sharpe beats {r['beats_share_sharpe']:.0%} of {r['rounds']} "
          f"runs of the same engine with random scores (their average: {r['average_sharpe']:.2f}).")
    print("\nSharpe when one factor is removed (lower means the factor helped):")
    for k, v in out["remove_one_factor"].items():
        print(f"  {k:24}{v['sharpe']:.2f}   {v['return_per_year']:.1%} a year   worst fall {v['max_drawdown']:.1%}")


def fingerprint(cfg):
    return hashlib.sha256(json.dumps(asdict(cfg), sort_keys=True).encode()).hexdigest()[:12]


def final(cfg, again, note):
    past = json.loads(FINAL_LOG.read_text()) if FINAL_LOG.exists() else []
    if past and not again:
        raise SystemExit(f"The locked years were already used on {past[0]['time']}. "
                         "Add --again and --note to repeat the run; it will be recorded.")
    if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "paanch", "run.py"], cwd=HERE).returncode:
        raise SystemExit("Commit your changes first, so the result can be tied to exact code.")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    market, scores = load(cfg)
    out, result, curves = study(market, scores, cfg, cfg.locked_start, cfg.locked_end)
    save("locked", out, result, curves)
    past.append({"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": commit,
                 "rules": fingerprint(cfg), "sharpe": out["paanch"]["sharpe"], "note": note})
    FINAL_LOG.write_text(json.dumps(past, indent=1))
    show(out)


def explain(cfg, ticker, date):
    market, scores = load(cfg)
    day = market.close.index[market.close.index.searchsorted(pd.Timestamp(date), side="right") - 1]
    if ticker not in market.close.columns or not market.universe.at[day, ticker]:
        raise SystemExit(f"{ticker} was not among the {cfg.universe_size} most traded stocks on {day.date()}.")
    row = {f: float(scores[f].at[day, ticker]) for f in cfg.factors}
    health = scores["health"].loc[day]
    d = decide(row, health["health"], False, cfg)
    print(f"{ticker} on {day.date()}: {d.action}\n  {d.reason}\n")
    for f, v in row.items():
        print(f"  {f:12}{v:5.0f}  {'#' * int(v / 4)}")
    print(f"  {'health':12}{health['health']:5.0f}  {'#' * int(health['health'] / 4)}   "
          f"(breadth {health['breadth']:.0f}, steadiness {health['steadiness']:.0f}, independence {health['independence']:.0f})")


def check(cfg):
    """The strongest test we have for look-ahead, on the real prices. Takes about two minutes."""
    cuts = ([(cfg.dev_start, d) for d in ("2018-12-31", "2020-03-31", "2021-12-31")]
            + [(cfg.locked_start, d) for d in ("2023-12-31", "2024-12-31", "2025-12-31")])
    actions, splits = (pd.read_csv(p, parse_dates=["date"]) for p in (data.ACTIONS, data.SPLITS))
    table = future_check.compare(pd.read_parquet(PRICES), cfg, actions, splits, cuts)
    table.to_csv(RESULTS / "future_check.csv", index=False)
    print(table.to_string(index=False))
    if not table["same trades"].all() or table["largest difference in rupees"].any():
        raise SystemExit("The past changed when the future was deleted. Something is peeking.")
    print("The past did not change.")


def demo(cfg):
    from paanch.simulate import fake_actions, fake_market, fake_splits
    print("Made-up market: this shows the system works, not that it makes money.")
    long = fake_market()
    market = data.build(long, cfg, fake_actions(long), fake_splits(long))
    days = market.close.index
    out, result, _ = study(market, factors.compute_all(market, cfg), cfg, str(days[600].date()), str(days[-1].date()), rounds=20)
    show(out)
    print("\nLast three trades:")
    for t in result.trades.sort_values("sold").tail(3).itertuples():
        print(f"  {t.ticker}: bought {t.bought.date()} because {t.why_bought}\n    sold {t.sold.date()}: {t.why_sold}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["demo", "dev", "final", "explain", "check", "report", "today", "live"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--note", default="", help="why the locked years are being run again")
    a = ap.parse_args()
    cfg = Config()
    if a.command == "demo":
        demo(cfg)
    elif a.command == "dev":
        market, scores = load(cfg)
        out, result, curves = study(market, scores, cfg, cfg.dev_start, cfg.dev_end)
        tried = pd.read_csv(RESULTS / "trials.csv").sharpe
        out["deflated_sharpe"] = {str(n): evaluate.deflated_sharpe(result.equity, tried, n) for n in (30, 60, 100)}
        save("dev", out, result, curves)
        show(out)
    elif a.command == "final":
        final(cfg, a.again, a.note)
    elif a.command == "explain":
        if len(a.args) != 2:
            ap.error("explain needs a ticker and a date, for example: explain TITAN 2022-06-24")
        explain(cfg, a.args[0].upper(), a.args[1])
    elif a.command == "check":
        check(cfg)
    elif a.command == "today":
        from paanch import today
        today.write(HERE, cfg)
    elif a.command == "live":
        import runpy
        runpy.run_path(str(HERE / "site" / "api" / "live.py"), run_name="__main__")
    else:
        from paanch.report import write_all
        write_all(HERE, cfg)


if __name__ == "__main__":
    main()
