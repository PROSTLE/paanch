"""Scratch test, design years only (2016-11-01 to 2022-12-31). Not part of Paanch.
Question: do learned weights pick better stocks than the plain average of four factors?
Set before running:
 - outcome = close-to-close return over the 20 sessions after a weekly review, ranked inside the universe
 - only outcomes that have finished by the review date are used
 - adaptive: weight = trailing 52 finished weeks' mean rank correlation, floored at 0, mixed 50/50 with equal weights
 - adaptive_full: the same with no mixing
 - regime: same as adaptive, but learned only from weeks on the same side of health 50, all history, falls back below 26 weeks
 - xgb: shallow trees on 4 factors + health, all finished history, refitted every 13 weeks, after 52 finished weeks
 - number of BUYs kept the same: k-th best learned score gets the k-th best equal-weight score
"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[2]))
from dataclasses import replace
import numpy as np, pandas as pd
import run as R
from paanch import engine, evaluate
from paanch.config import Config
import xgboost as xgb
cfg = Config(); market, F = R.load(cfg)
end = pd.Timestamp(cfg.dev_end)
names = list(cfg.factors)
dates = market.close.index[market.close.index <= end]          # nothing after 2022 is touched
S = np.stack([F[f].loc[dates].to_numpy() for f in names])       # factor, day, stock
C = market.close.loc[dates].to_numpy(); U = market.universe.loc[dates].to_numpy()
H = F["health"]["health"].loc[dates].to_numpy()
eq = np.where(np.isnan(S).any(0), np.nan, S.mean(0))
week = dates.to_period("W").astype("int64"); review = np.flatnonzero(np.append(week[1:] != week[:-1], False))
review = [d for d in review if np.isfinite(eq[d]).sum() >= 100]
HZN = 20          # run again with 60
def rk(x):
    return pd.Series(x).rank(pct=True).to_numpy()
ic, fut = {}, {}
for d in review:
    if d + HZN < len(dates):
        ok = np.isfinite(eq[d]) & np.isfinite(C[d + HZN]) & np.isfinite(C[d])
        y = np.full(C.shape[1], np.nan); y[ok] = rk(C[d + HZN][ok] / C[d][ok] - 1)
        fut[d] = y
        ic[d] = np.array([np.corrcoef(rk(S[k, d][ok]), y[ok])[0, 1] for k in range(4)])
def weights_adaptive(d, mix):
    past = [ic[p] for p in review if p + HZN <= d and p in ic][-52:]
    if len(past) < 26: return np.full(4, .25)
    m = np.maximum(np.mean(past, 0), 0)
    w = m / m.sum() if m.sum() > 0 else np.full(4, .25)
    return mix * w + (1 - mix) * .25
def weights_regime(d):
    past = [p for p in review if p + HZN <= d and p in ic]
    same = [ic[p] for p in past if (H[p] >= 50) == (H[d] >= 50)]
    use = same if len(same) >= 26 else [ic[p] for p in past]
    if len(use) < 26: return np.full(4, .25)
    m = np.maximum(np.mean(use, 0), 0)
    w = m / m.sum() if m.sum() > 0 else np.full(4, .25)
    return .5 * w + .5 * .25
def same_count(raw, base):
    out = np.full(base.shape, np.nan); ok = np.isfinite(base) & np.isfinite(raw)
    order = np.argsort(-raw[ok], kind="stable"); v = np.empty(ok.sum()); v[order] = np.sort(base[ok])[::-1]
    out[ok] = v; return out
tables = {k: eq.copy() for k in ("equal", "adaptive", "adaptive_full", "regime", "xgb")}
W, model, fitted, Xs, ys, used = {}, None, -99, [], [], set()
for i, d in enumerate(review):
    for k, w in (("adaptive", weights_adaptive(d, .5)), ("adaptive_full", weights_adaptive(d, 1.)), ("regime", weights_regime(d))):
        W.setdefault(k, {})[str(dates[d].date())] = w.round(3).tolist()
        tables[k][d] = same_count(np.tensordot(w, S[:, d], 1), eq[d])
    for p in review:
        if p + HZN <= d and p in fut and p not in used:
            used.add(p); ok = np.isfinite(fut[p])
            Xs.append(np.column_stack([S[:, p][:, ok].T, np.full(ok.sum(), H[p])])); ys.append(fut[p][ok])
    if len(used) >= 52 and i - fitted >= 13:
        model = xgb.XGBRegressor(n_estimators=200, max_depth=3, learning_rate=.05, subsample=.8, colsample_bytree=.8,
                                 min_child_weight=200, random_state=7, n_jobs=2).fit(np.vstack(Xs), np.concatenate(ys)); fitted = i
    if model is not None:
        ok = np.isfinite(eq[d]); raw = np.full(eq.shape[1], np.nan)
        raw[ok] = model.predict(np.column_stack([S[:, d][:, ok].T, np.full(ok.sum(), H[d])]))
        tables["xgb"][d] = same_count(raw, eq[d])
def score(name, slip):
    t = F["momentum"] * np.nan
    t.loc[dates] = tables[name]
    f = {**F, "learned": t}
    c = replace(cfg, factors=("learned",), slippage=slip)
    from paanch import decision; decision.PLAIN.setdefault("learned", ("", ""))
    r = engine.run(market, f, c, cfg.dev_start, cfg.dev_end); s = evaluate.summary(r.equity, r.trades)
    return [float(s[k]) for k in ("return_per_year", "sharpe", "max_drawdown")]
base = engine.run(market, F, cfg, cfg.dev_start, cfg.dev_end); b = evaluate.summary(base.equity, base.trades)
print("real engine", b["return_per_year"], b["sharpe"], b["max_drawdown"])
print("stand-in   ", score("equal", cfg.slippage), flush=True)
grid = np.arange(0.0005, 0.00151, 0.0001)
out = {k: [score(k, s) for s in grid] for k in tables}
e = np.array(out["equal"])
for k, v in out.items():
    a = np.array(v); m = np.median(a, 0)
    print(f"{k:14s} median {m[0]:.1%} {m[1]:.2f} {m[2]:.1%}  better return {int((a[:,0]>e[:,0]).sum())}/11  sharpe {int((a[:,1]>e[:,1]).sum())}/11  fall {int((a[:,2]>e[:,2]).sum())}/11", flush=True)
allic = np.array([ic[d] for d in review if d in ic and dates[d] >= pd.Timestamp(cfg.dev_start)])
print("rank IC mean", dict(zip(names, allic.mean(0).round(4))), "weeks", len(allic))
def ic_of(name):
    v = [np.corrcoef(rk(tables[name][d][np.isfinite(fut[d]) & np.isfinite(tables[name][d])]), fut[d][np.isfinite(fut[d]) & np.isfinite(tables[name][d])])[0,1] for d in fut if dates[d] >= pd.Timestamp(cfg.dev_start)]
    return round(float(np.mean(v)), 4)
print("IC of each score", {k: ic_of(k) for k in tables})
keys = list(W["adaptive_full"]); print("weights now and then", {k: W["adaptive_full"][k] for k in keys[60::52]})
json.dump({"out": out, "W": W}, open("claude_out.json", "w"))
