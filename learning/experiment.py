"""Run the learning experiment on the design years, 2016 to 2022, and save every version we tried.

  python -m learning.experiment        takes about three minutes

It stops loading prices at the end of 2022, so the held-back years cannot leak in.
"""
import itertools
import json
import pathlib
from dataclasses import replace
from multiprocessing import Pool

import numpy as np
import pandas as pd

from learning.learner import Learner, Material, learn
from paanch import data, engine, evaluate, factors
from paanch.config import Config
from paanch.figures import GREEN, GREY, SOFT, Canvas, scale

HOME = pathlib.Path(__file__).parents[1]
OUT = HOME / "learning" / "results"
SLIPPAGE = np.arange(0.0005, 0.00151, 0.0001)
CLAUDE = dict(from_open=False, plain_share=True, same_buys=True, early_weeks=True, borrow=True, look_back=None, most=None, least=26)


def versions():
    """Name, group and settings of everything we tried. The first one is the learner on the dashboard."""
    yield "Learns by market condition, 20 sessions", "Codex", Learner()
    yield "Learns by market condition, 60 sessions", "Codex", Learner(sessions=60)
    yield "Learns from all weeks, 20 sessions", "Codex", Learner(split_health=None)
    yield "Learns from all weeks, 60 sessions", "Codex", Learner(sessions=60, split_health=None)
    for n in (20, 60):
        yield f"Learns by market condition, {n} sessions", "Claude", Learner(sessions=n, **CLAUDE)
        yield f"Learns from all weeks, {n} sessions", "Claude", Learner(sessions=n, split_health=None, **CLAUDE | {"most": 52})
        yield (f"Learns from all weeks, {n} sessions, no equal part", "Claude",
               Learner(sessions=n, split_health=None, keep_equal=0, **CLAUDE | {"most": 52}))
    for name, change in {"returns from the close": {"from_open": False}, "same number of BUYs": {"same_buys": True},
                         "weights in proportion": {"plain_share": True}, "weeks before Nov 2016 too": {"early_weeks": True},
                         "all past weeks": {"look_back": None, "most": None, "least": 26, "borrow": True}}.items():
        yield name, "One change at a time", Learner(**change)
    for field, values in {"strength": (3, 12, 24), "most": (26, 104), "split_health": (40, 60),
                          "sessions": (10, 15, 30, 40), "keep_equal": (0, 0.75)}.items():
        for v in values:
            yield f"{field.replace('_', ' ')} = {v}", "Nearby settings", Learner(**{field: v})
    for order in itertools.permutations(range(4)):
        if order != (0, 1, 2, 3):
            yield "-".join(str(k + 1) for k in order), "Weights given to the wrong factors", Learner(wrong_order=order)


def load():
    cfg = Config()
    prices = pd.read_parquet(HOME / "data" / "prices.parquet", filters=[("date", "<=", pd.Timestamp(cfg.dev_end))])
    actions, splits = (pd.read_csv(p, parse_dates=["date"]) for p in (data.ACTIONS, data.SPLITS))
    market = data.build(prices, cfg, actions, splits)
    scores = factors.compute_all(market, cfg)
    return cfg, market, scores, Material(market, scores, cfg)


def trade(table, cfg, market, scores):
    """The same engine, stops, costs and market health as Paanch. Only the stock score is different."""
    # The engine wants a named factor. We lend it one name and put the finished score there.
    scores = {**scores, "momentum": pd.DataFrame(table, market.close.index, market.close.columns)}
    rows = []
    for s in SLIPPAGE:
        r = engine.run(market, scores, replace(cfg, factors=("momentum",), slippage=s), cfg.dev_start, cfg.dev_end)
        e = evaluate.summary(r.equity, r.trades)
        rows.append({"slippage": round(float(s), 4), **{k: float(e[k]) for k in ("return_per_year", "sharpe", "max_drawdown")},
                     "sold_everything": " ".join(r.pauses)})
    return rows


def one(job):
    name, group, rule = job
    table = READY[3].plain if rule is None else learn(READY[3], rule)[0]
    return [{"group": group, "version": name, **row} for row in trade(table, *READY[:3])]


def get_ready():
    global READY
    READY = load()


def main():
    jobs = [("Plain average", "Paanch", None), *versions()]
    with Pool(2, initializer=get_ready) as pool:
        runs = pd.DataFrame([row for rows in pool.imap(one, jobs) for row in rows])
    runs.to_csv(OUT / "runs.csv", index=False)
    summary = summarise(runs)
    summary.to_csv(OUT / "summary.csv", index=False)
    get_ready()
    (OUT / "page.json").write_text(json.dumps(page(runs, summary, *READY)))
    (HOME / "docs" / "img" / "learning.svg").write_text(picture(summary), encoding="utf-8")
    print(summary.round(3).to_string(index=False))


def summarise(runs):
    """Medians over the 11 slippage settings, and how often each version beat the plain average."""
    measures = ["return_per_year", "sharpe", "max_drawdown"]
    plain = runs[runs.group == "Paanch"][measures].to_numpy()
    rows = []
    for (group, version), r in runs.groupby(["group", "version"], sort=False):
        better = (r[measures].to_numpy() > plain).sum(axis=0)
        rows.append({"group": group, "version": version, **r[measures].median(),
                     "better_return": better[0], "better_sharpe": better[1], "smaller_fall": better[2]})
    return pd.DataFrame(rows)


def page(runs, summary, cfg, market, scores, seen):
    """What the dashboard shows: the learner's diary, and every stock where it disagreed with Paanch."""
    table, diary = learn(seen)
    weeks, swaps, same = [], [], 0
    for p in diary:
        d = p["day"]
        weeks.append({"day": str(seen.days[d].date()), "health": round(float(seen.health[d]), 1), "used": p["weeks_used"],
                      "newest": str(seen.days[p["newest"]].date()) if "newest" in p else None,
                      "useful": [round(float(x), 4) for x in p.get("useful", [])], "weights": [round(float(x), 4) for x in p["weights"]],
                      "swaps": []})
        if not seen.health[d] >= cfg.health_stop:                        # nobody buys, whatever the score
            continue
        ours, theirs = seen.plain[d] >= cfg.buy_score, table[d] >= cfg.buy_score
        same += int((ours & theirs).sum())
        for n in np.flatnonzero(ours != theirs):
            after = extra_return(seen, d, n)
            weeks[-1]["swaps"].append([seen.names[n], round(float(seen.plain[d, n]), 2), round(float(table[d, n]), 2),
                                       None if after is None else round(after, 4)])
            swaps.append((bool(theirs[n]), after))
    added, dropped = ([a for t, a in swaps if t is kind and a is not None] for kind in (True, False))
    return {"weeks": weeks, "factors": list(cfg.factors), "buy": cfg.buy_score, "stop": cfg.health_stop,
            "same_buys": same, "our_buys": same + sum(not t for t, _ in swaps),
            "added": {"count": len(added), "after": float(np.mean(added))}, "dropped": {"count": len(dropped), "after": float(np.mean(dropped))},
            "summary": summary.to_dict("records"),
            "side_by_side": [[a.slippage, a.return_per_year, a.sold_everything, b.return_per_year, b.sold_everything] for a, b in
                             zip(runs[runs.group == "Paanch"].itertuples(), runs[runs.version.eq("Learns by market condition, 20 sessions") & runs.group.eq("Codex")].itertuples())]}


def picture(summary):
    """The learner among 23 versions that gave its weights to the wrong factors."""
    value = {k: g.return_per_year.tolist() for k, g in summary.groupby("group")}
    learner, plain, wrong = value["Codex"][0], value["Paanch"][0], sorted(value["Weights given to the wrong factors"])
    c = Canvas(250, f"Wrong weights did just as well: {sum(w > learner for w in wrong)} of {len(wrong)} beat the real ones",
               "Median return a year, 2016 to 2022. Each grey dot gives the learned weights to the wrong factors.")
    x, floor, placed = scale(0.11, 0.152, 50, 820), 196, []
    for v in (0.11, 0.12, 0.13, 0.14, 0.15):
        c.line(x(v), 110, x(v), 210)
        c.text(x(v), 232, f"{v:.0%}", color=SOFT, anchor="middle")
    c.line(x(plain), 98, x(plain), 210, GREY, 1.5, "4 4")
    c.text(x(plain) - 6, 94, f"Paanch {plain:.1%}", color=SOFT, anchor="end")
    for v in wrong:                                        # dots that would overlap are stacked
        row = 0
        while any(r == row and abs(p - x(v)) < 14 for p, r in placed):
            row += 1
        placed.append((x(v), row))
        c.dot(x(v), floor - row * 14, GREY, 6)
    c.dot(x(learner), 112, GREEN, 8)
    c.text(x(learner) + 12, 94, f"Learning {learner:.1%}", size=13, weight=700)
    return c.svg()


def extra_return(seen, d, n, sessions=20):
    """What the stock did over the next 20 sessions, minus the average of all 200."""
    if d + sessions >= len(seen.days):
        return None
    r = seen.close[d + sessions] / seen.open[d + 1] - 1
    group = r[np.isfinite(seen.plain[d]) & np.isfinite(r)]
    return float(r[n] - group.mean()) if np.isfinite(r[n]) else None


if __name__ == "__main__":
    main()
