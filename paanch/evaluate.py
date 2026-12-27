"""Turn an equity curve into honest numbers."""
import numpy as np
import pandas as pd
from scipy.stats import norm


def summary(equity, trades=None, target=0.01, cash_rate=0.06):
    r = equity.pct_change().dropna()
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    months = monthly_returns(equity)
    out = {
        "return_per_year": (equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1,
        "volatility": r.std() * np.sqrt(252),
        "sharpe": sharpe(r),
        "sharpe_over_cash": sharpe(r - cash_rate / 252),
        "max_drawdown": drawdown(equity).min(),
        "months": len(months),
        "months_up": float((months > 0).mean()),
        "months_hit_target": float((months >= target).mean()),
        "average_month": float(months.mean()),
    }
    if trades is not None and len(trades):
        wins, losses = trades.profit[trades.profit > 0], trades.profit[trades.profit <= 0]
        out |= {
            "trades": len(trades), "win_rate": len(wins) / len(trades),
            "average_win": trades["return"][trades.profit > 0].mean(),
            "average_loss": trades["return"][trades.profit <= 0].mean(),
            "profit_factor": wins.sum() / -losses.sum() if len(losses) else float("inf"),
            "average_days_held": trades.days.mean(),
        }
    return out


def monthly_returns(equity):
    """One return per calendar month. The first month starts from the first day's value."""
    ends = equity.resample("ME").last()
    return ends / ends.shift(1).fillna(equity.iloc[0]) - 1


def sharpe(r):
    """Yearly return per unit of risk. No interest is subtracted, and idle cash earns nothing."""
    return float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else 0.0


def drawdown(equity):
    return equity / equity.cummax() - 1


def by_year(equity):
    ends = equity.resample("YE").last()
    starts = ends.shift(1).fillna(equity.iloc[0])
    return (ends / starts - 1).rename(lambda d: d.year)


def sharpe_difference_interval(a, b, rounds=2000, block=21, seed=7):
    """90% range for Sharpe(a) - Sharpe(b). Resamples blocks of 21 days, because days are not independent."""
    x = pd.concat([a.pct_change(), b.pct_change()], axis=1).dropna().to_numpy()
    rng, n = np.random.default_rng(seed), len(x)
    starts = rng.integers(0, n - block + 1, size=(rounds, n // block + 1))
    rows = (starts[:, :, None] + np.arange(block)).reshape(rounds, -1)[:, :n]
    s = x[rows]
    sh = s.mean(axis=1) / s.std(axis=1) * np.sqrt(252)
    diff = sh[:, 0] - sh[:, 1]
    return {"low": float(np.quantile(diff, .05)), "high": float(np.quantile(diff, .95)),
            "chance_better": float((diff > 0).mean())}


def deflated_sharpe(equity, tried_sharpes, tries):
    """Chance that the true Sharpe ratio beats what the best of many useless tries would show.

    Bailey and Lopez de Prado (2014). tried_sharpes gives the spread between the
    variants we recorded; tries is how many we count, which can be higher.
    """
    r = equity.pct_change().dropna()
    spread = np.std(tried_sharpes, ddof=1) / np.sqrt(252)
    e = 0.5772156649
    lucky = spread * ((1 - e) * norm.ppf(1 - 1 / tries) + e * norm.ppf(1 - 1 / (tries * np.e)))
    s, skew, kurt = r.mean() / r.std(), r.skew(), r.kurt() + 3
    return float(norm.cdf((s - lucky) * np.sqrt(len(r) - 1) / np.sqrt(1 - skew * s + (kurt - 1) / 4 * s ** 2)))
