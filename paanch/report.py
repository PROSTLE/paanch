"""Write REPORT.md and the dashboard from the saved results."""
import base64
import json

import numpy as np
import pandas as pd

from . import data, factors

NAMES = {"paanch": "Paanch", "nifty_fund": "NIFTY 50 fund, buy and hold", "equal_weight": "All 200 stocks, equal weight"}


def write_all(home, cfg):
    results = {n: json.loads((home / "results" / f"{n}.json").read_text())
               for n in ("dev", "locked") if (home / "results" / f"{n}.json").exists()}
    (home / "REPORT.md").write_text(markdown(results, home, cfg), encoding="utf-8")
    page = (home / "site" / "template.html").read_text(encoding="utf-8")
    page = page.replace("/*DECIDE*/", (home / "site" / "decide.js").read_text(encoding="utf-8"))
    page = page.replace("/*DATA*/null", json.dumps(page_data(results, home, cfg), default=float).replace("</", "<\\/"))
    (home / "site" / "index.html").write_text(page, encoding="utf-8")
    print("Wrote REPORT.md and site/index.html")


# ---- REPORT.md --------------------------------------------------------------
def markdown(results, home, cfg):
    titles = {"dev": "Years we designed on", "locked": "Locked years, never looked at while designing"}
    parts = ["# Backtest report\n\nAll numbers are after costs and come from the files in `results/`. "
             "Rebuild with `python run.py report`.\n"]
    if "locked" in results:
        parts.append(success_tests(results["locked"]))
    for name in ("locked", "dev"):
        if name not in results:
            continue
        r = results[name]
        s, luck = r["paanch"], r["random_scores"]
        parts.append(f"\n## {titles[name]}: {r['period'][0]} to {r['period'][1]}\n")
        parts.append(table(["", "Return a year", "Sharpe", "Sharpe above 6% cash", "Largest drawdown", "Months at or above +1%"],
                           [[NAMES[k], pct(r[k]["return_per_year"]), f"{r[k]['sharpe']:.2f}",
                             f"{r[k]['sharpe_over_cash']:.2f}", pct(r[k]["max_drawdown"]),
                             f"{r[k]['months_hit_target']:.0%}"] for k in NAMES if k in r]))
        parts.append(f"\n- Win rate: {s['win_rate']:.0%} of {s['trades']} trades. Average win {pct(s['average_win'])}, "
                     f"average loss {pct(s['average_loss'])}, average holding time {s['average_days_held']:.0f} sessions."
                     f"\n- Money invested on average: {r['average_invested']:.0%}. The rest sat in cash and earned nothing."
                     f"\n- Luck test: Sharpe beats {luck['beats_share_sharpe']:.0%} of {luck['rounds']} runs with random scores "
                     f"(average {luck['average_sharpe']:.2f}, best {luck['best_sharpe']:.2f}).")
        for k, d in r["sharpe_vs_rivals"].items():
            parts.append(f"- Our Sharpe minus {NAMES[k]}: 90% range {d['low']:+.2f} to {d['high']:+.2f}. "
                         + ("The range includes zero, so this lead is not proven." if d["low"] < 0 < d["high"] else ""))
        if "deflated_sharpe" in r:
            parts.append("- After allowing for how many versions we tried, the chance that this Sharpe is more than luck: "
                         + ", ".join(f"{v:.0%} if we count {n} tries" for n, v in r["deflated_sharpe"].items()) + ".")
        best = r["best_stock"]
        parts.append(f"- Best stock: {best['stock']} made {best['share_of_profit']:.0%} of the profit. Never trading it: "
                     f"{pct(best['return_per_year'])} a year, Sharpe {best['sharpe']:.2f}.")
        parts.append("\n### Against the targets\n")
        parts.append(table(["Limit or target", "Set at", "What happened"], [
            ["Monthly profit target", pct(cfg.monthly_target), f"hit in {s['months_hit_target']:.0%} of months, average month {pct(s['average_month'], 2)}"],
            ["Largest loss on one lot", f"{cfg.risk_per_stock:.0%} of its sleeve's money",
             f"worst was {pct(-r['worst_lot']['loss'])}; {r['worst_lot']['over_limit']} of {r['worst_lot']['lots']} lots lost more than 1.1%, from price gaps past the stop"],
            ["Largest total loss", f"{cfg.max_drawdown:.0%} from the peak",
             f"worst was {pct(-s['max_drawdown'])}; circuit breaker fired on: {', '.join(r['pauses']) or 'never'}"]]))
        parts.append("\n### Profit by year\n")
        years = r["by_year"]
        parts.append(table(["Year"] + [NAMES[k] for k in years], [[y] + [pct(years[k][y]) for k in years] for y in years["paanch"]]))
        parts.append("\n### Did each factor help?\n\nEach row removes one factor and reruns everything.\n")
        base = r["remove_one_factor"]["all five"]
        parts.append(table(["Removed", "Sharpe", "Change", "Return a year", "Largest drawdown", "So it"],
                           [[k.replace("without ", "").replace("_", " "), f"{v['sharpe']:.2f}", f"{v['sharpe'] - base['sharpe']:+.2f}",
                             pct(v["return_per_year"]), pct(v["max_drawdown"]), verdict(k, v["sharpe"] - base["sharpe"])]
                            for k, v in r["remove_one_factor"].items()]))
        parts.append("\n### Trying to break it\n")
        parts.append(table(["Change", "Sharpe", "Return a year", "Largest drawdown"],
                           [[k, f"{v['sharpe']:.2f}", pct(v["return_per_year"]), pct(v["max_drawdown"])]
                            for k, v in {**r["costs"], **r["nearby"]}.items()]))
        parts.append("\nThe costs table is not smooth: tiny changes shift which trades happen. Treat any single number here "
                     "as good to about 2 to 4 points a year.\n")
        parts.append("\nCompanies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:\n")
        parts.append(table(["Wipe-outs a year", "Return a year"], [[k, pct(v)] for k, v in r["hidden_failures"].items()]))
        months = pd.read_csv(home / "results" / f"{name}_months.csv", index_col=0, parse_dates=True)["paanch"]
        grid = months.groupby([months.index.year, months.index.month]).sum().unstack()
        parts.append("\n### Profit by month\n")
        parts.append(table(["Year"] + ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
                           [[str(y)] + [pct(v) if v == v else "" for v in grid.reindex(columns=range(1, 13)).loc[y]] for y in grid.index]))
    return "\n".join(parts) + "\n"


def success_tests(r):
    """The three tests in PLAN.md, all fixed before the locked run."""
    tests = success_rows(r)
    return (f"\n## Did it pass? {sum(ok for _, ok, _ in tests)} of 3\n\nWe set the first two tests before the first backtest. "
            "The third was made stricter later, before the locked run (Change 4 in PLAN.md). All were judged once, on the locked years.\n\n"
            + table(["Test", "Result", "Numbers"], [[t, "passed" if ok else "**failed**", n] for t, ok, n in tests]) + "\n")


def success_rows(r):
    ours, equal, luck = r["paanch"], r["equal_weight"], r["random_scores"]
    return [("Better Sharpe ratio than all 200 stocks equally", ours["sharpe"] > equal["sharpe"],
              f"{ours['sharpe']:.2f} against {equal['sharpe']:.2f}"),
             ("Smaller largest drawdown than all 200 stocks equally", ours["max_drawdown"] > equal["max_drawdown"],
              f"{pct(ours['max_drawdown'])} against {pct(equal['max_drawdown'])}"),
             ("Better Sharpe ratio than 95% of random-score runs", luck["beats_share_sharpe"] >= 0.95,
              f"better than {luck['beats_share_sharpe']:.0%}")]


def verdict(name, change):
    if name == "all five":
        return ""
    return "helped" if change < -0.02 else "hurt" if change > 0.02 else "made no real difference"


def pct(x, digits=1):
    return f"{x * 100:.{digits}f}%"


def table(head, rows):
    line = lambda cells: "| " + " | ".join(str(c) for c in cells) + " |"
    return "\n".join([line(head), line(["---"] * len(head)), *map(line, rows)])


# ---- dashboard --------------------------------------------------------------
def page_data(results, home, cfg):
    market = data.load(home / "data" / "prices.parquet", cfg)
    scores = factors.compute_all(market, cfg)
    end = cfg.locked_end if "locked" in results else cfg.dev_end
    days = market.close.loc[cfg.dev_start:end].index
    week = days.to_period("W")
    weeks = days[np.append(week[1:] != week[:-1], True)]
    tickers = list(market.close.columns)
    size = cfg.universe_size
    who = np.zeros((len(weeks), size), dtype="<u2")
    values = np.full((len(weeks), size, len(cfg.factors)), 255, dtype="u1")
    for i, d in enumerate(weeks):
        members = np.flatnonzero(market.universe.loc[d].to_numpy())[:size]
        who[i, :len(members)] = members
        for j, f in enumerate(cfg.factors):
            v = scores[f].loc[d].to_numpy()[members]
            values[i, :len(members), j] = np.where(np.isnan(v), 255, np.round(np.nan_to_num(v)))
    health = scores["health"].loc[weeks].round(0).astype(int)

    periods = {}
    for name, r in results.items():
        curve = pd.read_csv(home / "results" / f"{name}_equity.csv", index_col="date", parse_dates=True)
        weekly = curve.groupby(curve.index.to_period("W")).tail(1)
        t = pd.read_csv(home / "results" / f"{name}_trades.csv")
        t = t.sort_values("bought")[["ticker", "bought", "sold", "return", "why_bought", "why_sold", "spent"]]
        t["return"] = t["return"].round(4)
        t["spent"] = t["spent"].round(0)
        periods[name] = {"summary": r, "dates": [str(d.date()) for d in weekly.index],
                         "curves": {k: weekly[k].round(0).tolist() for k in weekly},
                         "trades": t.to_numpy().tolist()}
    return {"factors": list(cfg.factors), "tickers": tickers, "size": size,
            "weeks": [str(d.date()) for d in weeks], "locked_start": cfg.locked_start,
            "health": health.to_numpy().tolist(),
            "who": base64.b64encode(who.tobytes()).decode(), "scores": base64.b64encode(values.tobytes()).decode(),
            "rules": {"buy": cfg.buy_score, "stop": cfg.health_stop, "half": cfg.health_half},
            "tests": success_rows(results["locked"]) if "locked" in results else [], "capital": cfg.capital, "target": cfg.monthly_target, "periods": periods}
