"""One stock, one week, one decision, with a reason a person can read."""
from dataclasses import dataclass

BUY, SELL, HOLD, STAY_OUT = "BUY", "SELL", "HOLD", "STAY OUT"

PLAIN = {
    "momentum": ("strong 12-month trend", "weak 12-month trend"),
    "near_high": ("close to its 52-week high", "far below its 52-week high"),
    "calm": ("steady price", "jumpy price"),
    "pullback": ("just had a small dip", "just had a sharp run-up"),
    "smoothness": ("climbing in small steps", "moving in jumps or falling"),
    "busier": ("trading picking up", "trading drying up"),
    "conviction": ("money flowing in", "money flowing out"),
}


@dataclass(frozen=True)
class Decision:
    action: str
    score: float
    reason: str


def decide(scores, health, held, cfg):
    """scores: {factor: 0 to 100} for one stock. health: 0 to 100 for the whole market."""
    values = [scores[f] for f in cfg.factors]
    if any(v != v for v in values):          # NaN is the only value not equal to itself
        return Decision(SELL if held else STAY_OUT, float("nan"), "not enough data, or no longer in the top 200")

    score = sum(values) / len(values)
    agree = sum(v >= 50 for v in values)
    needed = min(cfg.min_agree, len(values))
    why = explain(scores, cfg.factors)

    if held:
        if score < cfg.sell_score:
            return Decision(SELL, score, f"score fell to {score:.0f}, below {cfg.sell_score:.0f}: {why}")
        return Decision(HOLD, score, f"score {score:.0f} is still {cfg.sell_score:.0f} or more: {why}")

    if score < cfg.buy_score:
        return Decision(STAY_OUT, score, f"score {score:.0f} is below {cfg.buy_score:.0f}: {why}")
    if agree < needed:
        return Decision(STAY_OUT, score, f"only {agree} of {len(values)} factors agree: {why}")
    if cfg.use_health and not health >= cfg.health_stop:
        return Decision(STAY_OUT, score, f"good stock, unhealthy market (health {health:.0f}): {why}")
    return Decision(BUY, score, f"score {score:.0f}, {agree} of {len(values)} factors agree: {why}")


def explain(scores, factors):
    """Name the strongest and the weakest factor."""
    best = max(factors, key=lambda f: scores[f])
    worst = min(factors, key=lambda f: scores[f])
    parts = [f"{PLAIN[f][0 if scores[f] >= 50 else 1]} ({scores[f]:.0f})" for f in dict.fromkeys([best, worst])]
    return ", ".join(parts)
