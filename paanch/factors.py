"""The five factors. Each is a score from 0 (bad) to 100 (good).

Every value on day t uses prices up to and including day t, never later.
tests/test_no_lookahead.py checks this by cutting off the future.
"""
import numpy as np
import pandas as pd


def rank_in_universe(raw, universe):
    """Where does each stock stand among the stocks we can trade today? 100 is best."""
    return raw.where(universe).rank(axis=1, pct=True) * 100


def momentum(m, cfg):
    """12-month return, skipping the last month, per unit of risk.

    Why: Indian winners have tended to keep winning for 6 to 12 months. The last
    month is skipped because very recent moves often reverse.
    """
    past = m.close.shift(cfg.skip_month) / m.close.shift(cfg.year) - 1
    risk = daily_returns(m).rolling(cfg.year, min_periods=200).std() * np.sqrt(252)
    return rank_in_universe(past / risk, m.universe)


def near_high(m, cfg):
    """How close is the price to its 52-week high?

    Why: buyers hesitate near an old high, so good news gets priced in slowly.
    """
    return rank_in_universe(m.close / m.high.rolling(cfg.year, min_periods=200).max(), m.universe)


def calm(m, cfg):
    """Low daily volatility over six months.

    Why: calm Indian stocks have earned more per unit of risk than wild ones.
    """
    return rank_in_universe(-daily_returns(m).rolling(cfg.calm_days, min_periods=100).std(), m.universe)


def conviction(m, cfg):
    """Is the money flowing in on up days or on down days?

    Why: a rise backed by heavy trading is harder to fake than a quiet one.
    """
    signed = (m.rupees * np.sign(daily_returns(m))).rolling(cfg.conviction_days, min_periods=50).sum()
    total = m.rupees.rolling(cfg.conviction_days, min_periods=50).sum()
    return rank_in_universe(signed / total, m.universe)


def pullback(m, cfg):
    """A small fall over the last month scores high.

    Why: very recent moves often partly reverse.
    """
    return rank_in_universe(-(m.close / m.close.shift(cfg.skip_month) - 1), m.universe)


def smoothness(m, cfg):
    """More up days than down days over 12 months, skipping the last month.

    Why: a rise made of many small steps gets less attention than one big jump,
    so the market is slower to price it in.
    """
    up_minus_down = np.sign(daily_returns(m)).rolling(cfg.year - cfg.skip_month, min_periods=180).mean()
    return rank_in_universe(up_minus_down.shift(cfg.skip_month), m.universe)


def busier(m, cfg):
    """Is more money changing hands this month than in the last six months?

    Why: stocks that suddenly attract attention have tended to earn more soon after.
    """
    return rank_in_universe(m.rupees.rolling(21, min_periods=15).mean() / m.rupees.rolling(126, min_periods=100).mean(),
                            m.universe)


def market_health(m, cfg):
    """Our own factor: a health check for the whole market, from 0 to 100.

    The idea comes from engine monitoring. You do not predict which part will
    fail; you notice that the machine has stopped behaving normally. Three
    vital signs, averaged:
      breadth       share of stocks above their 200-day average
      steadiness    how quiet the average stock is, against its own last 3 years
      independence  whether stocks move on their own news or all together

    The last two compare today with the last 756 days. Prices start in January
    2015, so before early 2019 they use whatever history exists, at least 126 days.
    """
    r = daily_returns(m).where(m.universe.shift(1, fill_value=False))
    average = r.mean(axis=1)

    above = (m.close > m.close.rolling(200, min_periods=160).mean()).where(m.universe)
    breadth = above.astype("float64").where(m.universe).mean(axis=1) * 100

    steadiness = percentile_of_own_past(-average.rolling(cfg.health_vol_days).std(), cfg)

    typical_variance = r.rolling(cfg.health_corr_days, min_periods=50).var().mean(axis=1)
    togetherness = average.rolling(cfg.health_corr_days).var() / typical_variance
    independence = percentile_of_own_past(-togetherness, cfg)

    return pd.DataFrame({"breadth": breadth, "steadiness": steadiness, "independence": independence,
                         "health": (breadth + steadiness + independence) / 3})


def percentile_of_own_past(series, cfg):
    return series.rolling(cfg.health_memory, min_periods=126).rank(pct=True) * 100


def daily_returns(m):
    return m.close.pct_change(fill_method=None)


def average_true_range(m, cfg):
    prev = m.close.shift(1)
    tr = np.maximum(m.high - m.low, np.maximum((m.high - prev).abs(), (m.low - prev).abs()))
    return tr.rolling(cfg.atr_days, min_periods=15).mean()


def compute_all(m, cfg):
    return {"momentum": momentum(m, cfg), "near_high": near_high(m, cfg), "calm": calm(m, cfg),
            "conviction": conviction(m, cfg),
            "pullback": pullback(m, cfg), "smoothness": smoothness(m, cfg), "busier": busier(m, cfg),
            "health": market_health(m, cfg),
            "atr": average_true_range(m, cfg)}
