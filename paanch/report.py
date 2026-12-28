"""Write REPORT.md and the dashboard from the saved results."""
import base64
import json
from statistics import median

import numpy as np
import pandas as pd

from . import data, factors

NAMES = {"paanch": "Paanch", "nifty_fund": "NIFTY 50 fund, buy and hold", "equal_weight": "All 200 stocks, equal weight",
         "equal_weight_same_cash": "Equal weight, with our cash level"}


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
    titles = {"dev": "Years we designed on", "locked": "Locked years, held back while designing"}
    parts = ["# Backtest report\n\nAll numbers are after costs and come from the files in `results/`. "
             "Rebuild with `python run.py report`.\n"]
    if "locked" in results:
        parts.append(success_tests(results["locked"], home))
        parts.append(before_and_after(results, home))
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
        parts.append("\n" + typical(r))
        extra = r["momentum_only"]
        parts.append("\nSimpler versions of our own system:\n")
        parts.append(table(["", "Return a year", "Sharpe", "Largest drawdown"],
                           [["All five factors", pct(s["return_per_year"]), f"{s['sharpe']:.2f}", pct(s["max_drawdown"])]]
                           + [[k.capitalize(), pct(v["return_per_year"]), f"{v['sharpe']:.2f}", pct(v["max_drawdown"])] for k, v in extra.items()]))
        if extra["momentum only"]["sharpe"] > s["sharpe"]:
            parts.append("\nIn these years momentum alone did better than our five-factor system on return and Sharpe ratio, with a deeper "
                         "fall. The other factors did not earn their place here. We learned this after the rules were frozen and did not switch.\n")
        parts.append(f"\n- Win rate: {s['win_rate']:.0%} of {s['trades']} trades. Average win {pct(s['average_win'])}, "
                     f"average loss {pct(s['average_loss'])}, average holding time {s['average_days_held']:.0f} sessions."
                     f"\n- Money invested on average: {r['average_invested']:.0%}. The rest sat in cash and earned nothing."
                     f"\n- Luck test: Sharpe beats {luck['beats_share_sharpe']:.1%} of {luck['rounds']} runs with random scores "
                     f"(average {luck['average_sharpe']:.2f}, best {luck['best_sharpe']:.2f}). p-value {luck['p_value']:.3f}. The random runs "
                     f"were {luck['average_invested']:.0%} invested with {luck['average_trades']:.0f} trades on average. This says random "
                     "scores rarely do as well. It is not the probability that the system has skill.")
        for k, d in r["sharpe_vs_rivals"].items():
            parts.append(f"- Our Sharpe minus {NAMES[k]}: 90% range {d['low']:+.2f} to {d['high']:+.2f}. "
                         + ("The range includes zero, so this lead is not proven." if d["low"] < 0 < d["high"] else ""))
        if "deflated_sharpe" in r:
            parts.append("- Deflated Sharpe ratio, which allows for how many versions we tried: "
                         + ", ".join(f"{v:.2f} counting {n} tries" for n, v in r["deflated_sharpe"].items())
                         + ". The usual bar is 0.95. It depends on our estimate of how different the tries were.")
        best = r["best_stock"]
        parts.append(f"- Best stock: {best['stock']} made {best['share_of_profit']:.0%} of the profit. Never trading it: "
                     f"{pct(best['return_per_year'])} a year, Sharpe {best['sharpe']:.2f}.")
        parts.append("\n### Against the targets\n")
        parts.append(table(["Limit or target", "Set at", "What happened"], [
            ["Monthly profit target", pct(cfg.monthly_target), f"hit in {s['months_hit_target']:.0%} of months, average month {pct(s['average_month'], 2)}"],
            ["Planned loss on one lot if its stop is hit", f"{cfg.risk_per_stock:.0%} of its sleeve's money",
             f"worst was {pct(-r['worst_lot']['loss'])}; {r['worst_lot']['over_limit']} of {r['worst_lot']['lots']} lots lost more than 1.1%, from price gaps past the stop"],
            ["Drawdown that triggers selling everything", f"{cfg.max_drawdown:.0%} from the peak",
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
        parts.append("\nHigher costs do not always look worse in that table. Tiny changes in price change share counts and which "
                     "stops are hit, and from there the portfolios drift apart. Two checks:\n")
        fixed, wobble = r["same_trades_other_costs"], [v["return_per_year"] for v in r["tiny_changes"].values()]
        parts.append(table(["Slippage each side, exactly the same trades", "Total profit"], [[k, f"Rs {v:,.0f}"] for k, v in fixed.items()]))
        parts.append(f"\nWith the trades held fixed, more slippage always costs more. With trades free to change, moving slippage in steps "
                     f"of 0.01% between 0.05% and 0.15% gives returns anywhere from {pct(min(wobble))} to {pct(max(wobble))} a year. "
                     "So a difference of that size between two versions means nothing.\n")
        parts.append("\n### Are these really five different factors?\n\nAverage correlation between scores on the same day:\n")
        o = r["factor_overlap"]
        parts.append(table([""] + [f.replace("_", " ") for f in o], [[a.replace("_", " ")] + [f"{o[a][b]:.2f}" for b in o] for a in o]))
        parts.append("\nOf the stocks that qualify with all factors, the share that would not have qualified without this one:\n")
        parts.append(table(["Factor", "Share"], [[k.replace("_", " "), f"{v:.0%}"] for k, v in r["how_often_it_matters"].items()]))
        parts.append("\nCompanies that failed are missing from the data. If some of our holdings had lost 80%, picked at random:\n")
        parts.append(table(["Wipe-outs a year", "Return a year"], [[k, pct(v)] for k, v in r["hidden_failures"].items()]))
        months = pd.read_csv(home / "results" / f"{name}_months.csv", index_col=0, parse_dates=True)["paanch"]
        grid = months.groupby([months.index.year, months.index.month]).sum().unstack()
        parts.append("\n### Profit by month\n")
        parts.append(table(["Year"] + ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
                           [[str(y)] + [pct(v) if v == v else "" for v in grid.reindex(columns=range(1, 13)).loc[y]] for y in grid.index]))
    return "\n".join(parts) + "\n"


def typical(r):
    """The result depends a little on luck with rounding. Say where our run sits among near-identical ones."""
    runs = list(r["tiny_changes"].values())
    ours, worse = r["paanch"], sum(v["return_per_year"] < r["paanch"]["return_per_year"] - 1e-9 for v in runs)
    middle = {k: median(v[k] for v in runs) for k in ("return_per_year", "sharpe", "max_drawdown")}
    low, high = min(v["return_per_year"] for v in runs), max(v["return_per_year"] for v in runs)
    return (f"**Read our row with care.** We ran {len(runs)} copies of the system that differ only by 0.01% in slippage. They made from "
            f"{pct(low)} to {pct(high)} a year. The middle one made {pct(middle['return_per_year'])}, Sharpe {middle['sharpe']:.2f}, largest "
            f"drawdown {pct(middle['max_drawdown'])}. The run in the table ({pct(ours['return_per_year'])}) beat {worse} of the "
            f"{len(runs) - 1} others, so the middle one is the fairer guess of what the rules do.\n")


def success_tests(corrected, home):
    """The three tests in PLAN.md, judged on the first locked run. Later runs are shown but do not count."""
    first = success_rows(json.loads((home / "results" / "original" / "locked.json").read_text()))
    later = success_rows(corrected)
    return (f"\n## Did it pass? {sum(ok for _, ok, _ in first)} of 3\n\nWe set the first two tests before the first backtest. "
            "The third was made stricter later, before the locked run (Change 4 in PLAN.md). The score comes from the first locked run only. "
            "After the data errors were fixed, the second test would pass by a hair. We do not count that: it is a second look at "
            "the same years, and the gap is far smaller than the noise.\n\n"
            + table(["Test", "First run", "Numbers", "After corrections"],
                    [[t, "passed" if ok else "**failed**", n, m] for (t, ok, n), (_, _, m) in zip(first, later)]) + "\n")


def before_and_after(results, home):
    """The first locked run and both reruns after errors were fixed, side by side."""
    def saved(folder, name):
        return json.loads((home / "results" / folder / f"{name}.json").read_text())
    rows = []
    for n, years in (("locked", "2023 to 2026"), ("dev", "2016 to 2022")):
        for label, r in (("1. first run", saved("original", n)), ("2. price data corrected", saved("second", n)),
                         ("3. whole shares at real prices", results[n])):
            s, e = r["paanch"], r["equal_weight"]
            rows.append([years, label, pct(s["return_per_year"]), f"{s['sharpe']:.2f}", pct(s["max_drawdown"]),
                         pct(e["return_per_year"]), f"{e['sharpe']:.2f}", pct(e["max_drawdown"])])
    return ("\n## First run and corrected results\n\nThe locked years were run once with the frozen rules. Outside reviews then "
            "led us to errors in the price data and the order rules (Change 6 in PLAN.md) and in how share counts were worked out "
            "(Change 7). We fixed them, changed no trading rule, and ran again each time, so the locked years have been used three times. "
            "The differences between the versions are no larger than the noise described below.\n\n"
            + table(["Years", "Version", "Paanch a year", "Sharpe", "Largest drawdown", "Equal weight a year", "Sharpe",
                     "Largest drawdown"], rows) + "\n")


def success_rows(r):
    ours, equal, luck = r["paanch"], r["equal_weight"], r["random_scores"]
    return [("Better Sharpe ratio than all 200 stocks equally", ours["sharpe"] > equal["sharpe"],
              f"{ours['sharpe']:.2f} against {equal['sharpe']:.2f}"),
             ("Smaller largest drawdown than all 200 stocks equally", ours["max_drawdown"] > equal["max_drawdown"],
              f"{pct(ours['max_drawdown'])} against {pct(equal['max_drawdown'])}"),
             ("Better Sharpe ratio than 95% of random-score runs", luck["beats_share_sharpe"] >= 0.95,
              f"better than {luck['beats_share_sharpe']:.0%} of {luck['rounds']}")]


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
def weekly_scores(market, scores, cfg, weeks):
    """Every score of every week, small enough for one web page but exact enough to give the engine's decisions.

    Scores are kept in steps of 1/600. Rounding them to whole numbers here once made the page disagree with
    the engine 475 times. Round only what is shown.
    """
    size = cfg.universe_size
    who = np.zeros((len(weeks), size), dtype="<u2")
    values = np.full((len(weeks), size, len(cfg.factors)), 65535, dtype="<u2")      # 65535 means no data
    for i, d in enumerate(weeks):
        members = np.flatnonzero(market.universe.loc[d].to_numpy())[:size]
        who[i, :len(members)] = members
        for j, f in enumerate(cfg.factors):
            v = scores[f].loc[d].to_numpy()[members]
            values[i, :len(members), j] = np.where(np.isnan(v), 65535, np.round(np.nan_to_num(v) * 600))
    return {"factors": list(cfg.factors), "tickers": list(market.close.columns), "size": size,
            "weeks": [str(d.date()) for d in weeks], "health": scores["health"].loc[weeks].round(4).to_numpy().tolist(),
            "who": base64.b64encode(who.tobytes()).decode(), "scores": base64.b64encode(values.tobytes()).decode()}


def page_data(results, home, cfg):
    market = data.load(home / "data" / "prices.parquet", cfg)
    scores = factors.compute_all(market, cfg)
    end = cfg.locked_end if "locked" in results else cfg.dev_end
    days = market.close.loc[cfg.dev_start:end].index
    week = days.to_period("W")
    weeks = days[np.append(week[1:] != week[:-1], True)]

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
    return {**weekly_scores(market, scores, cfg, weeks), "locked_start": cfg.locked_start,
            "rules": {"buy": cfg.buy_score, "sell": cfg.sell_score, "stop": cfg.health_stop, "half": cfg.health_half},
            "typical": {n: {k: median(v[k] for v in results[n]["tiny_changes"].values()) for k in ("return_per_year", "sharpe", "max_drawdown")}
                        for n in ("locked", "dev") if n in results},
            "original": json.loads((home / "results" / "original" / "locked.json").read_text()),
            "tests": success_rows(json.loads((home / "results" / "original" / "locked.json").read_text())), "capital": cfg.capital, "target": cfg.monthly_target, "periods": periods}
