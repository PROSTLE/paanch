"""Write what the dashboard needs to show the brain thinking: brain/results/page.json.

  python -m brain.page
"""
import base64
import json
from dataclasses import asdict

import numpy as np
import pandas as pd

from brain.brain import live
from brain.study import OUT, load
from paanch.config import Config

NOTHING = -32768                                  # no outcome or no data
WHO = ("paanch", "brain", "team")


def pack(table, size="<i2"):
    """Whole numbers as text for a web page, two or four bytes each."""
    return base64.b64encode(np.asarray(table, dtype=size).tobytes()).decode()


def memory(market, seen, size):
    """Every outcome, every expectation and every vote, in the order of the page's own list of stocks."""
    _, _, diary, record = live(seen)
    edges, expected = (np.full((len(diary), size), NOTHING) for _ in range(2))
    known = []                                    # how many weeks had finished by each week
    for i, p in enumerate(diary):
        members = np.flatnonzero(market.universe.to_numpy()[p["day"]])[:size]
        edge = seen.edge(p["day"])
        if edge is not None:
            edges[i, :len(members)] = whole(edge[members] * 1e4)
        expected[i, :len(members)] = whole(p["expected"][members] * 1e8)
        known.append(int((seen.reviews + seen.rules.sessions <= p["day"]).sum()))
    grades = {d: (a, b) for d, a, b in record}
    return {"weeks": [str(seen.days[p["day"]].date()) for p in diary], "edges": pack(edges), "expected": pack(expected, "<i4"),
            "known": known, "vote": [round(p["vote"], 6) for p in diary],
            "grades": [[round(x, 4) for x in grades[p["day"]]] if p["day"] in grades else None for p in diary],
            "rules": asdict(seen.rules)}


def main():
    cfg = Config()
    end = cfg.locked_end if (OUT / "final.json").exists() else cfg.dev_end
    _, market, _, seen = load(end)
    page = memory(market, seen, cfg.universe_size)
    page["periods"] = {k: period(f) for k, f in (("dev", "dev"), ("locked", "final")) if (OUT / f"{f}.json").exists()}
    (OUT / "page.json").write_text(json.dumps(page))
    print("Wrote brain/results/page.json,", len(page["weeks"]), "weeks")


def whole(values):
    return np.where(np.isfinite(values), np.round(np.nan_to_num(values)), NOTHING)


def period(name):
    r = json.loads((OUT / f"{name}.json").read_text())
    curve = pd.read_csv(OUT / f"{name}_equity.csv", index_col="date", parse_dates=True)
    weekly = curve.groupby(curve.index.to_period("W")).tail(1)
    measures = ("return_per_year", "sharpe", "max_drawdown")
    ours = r["paanch"]["settings"]
    middle = {w: {k: float(np.median([x[k] for x in r[w]["settings"].values()])) for k in measures} for w in WHO}
    better = {w: [sum(r[w]["settings"][s][k] > ours[s][k] for s in ours) for k in measures] for w in WHO}
    alone, crowd = r["brain"]["as_run"], r["scrambled"]
    return {"middle": middle, "better": better, "dates": [str(d.date()) for d in weekly.index],
            "curves": {w: weekly[w].tolist() for w in WHO}, "grade": r["grade"], "as_run": alone, "paanch_as_run": r["paanch"]["as_run"],
            "behind": [f(ours[s]["return_per_year"] - r["brain"]["settings"][s]["return_per_year"] for s in ours) for f in (min, max)],
            "scrambled": [[round(x[k], 4) for k in (*measures, "grade")] for x in crowd],
            "beats": {k: sum(alone[k] > x[k] for x in crowd) for k in ("return_per_year", "sharpe")}}


if __name__ == "__main__":
    main()
