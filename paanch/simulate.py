"""A made-up market, so anyone can run the whole system without downloading data."""
import numpy as np
import pandas as pd


def fake_market(stocks=260, days=1100, seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2019-01-01", periods=days)
    stress = np.where((np.arange(days) // 120) % 4 == 3, 2.2, 1.0)      # a rough patch now and then
    market = rng.normal(0.0004, 0.008, days) * stress
    drift = np.repeat(rng.normal(0, 0.0007, (days // 125 + 1, stocks)), 125, axis=0)[:days]
    own = rng.normal(0, rng.uniform(0.01, 0.025, stocks), (days, stocks))
    close = 200 * np.exp(np.cumsum(market[:, None] + drift + own, axis=0))
    open_ = np.vstack([close[:1], close[:-1]]) * (1 + rng.normal(0, 0.003, close.shape))
    wiggle = np.abs(rng.normal(0, 0.008, close.shape))
    volume = rng.lognormal(13, 0.4, close.shape) * rng.uniform(0.3, 3, stocks)
    split = days - 100                              # one stock splits 2 for 1 and nobody adjusts the price
    for table in (open_, close):
        table[split:, 7] /= 2
    volume[split:, 7] *= 2
    long = pd.DataFrame({
        "date": np.repeat(dates, stocks), "ticker": np.tile([f"FAKE{i:03d}" for i in range(stocks)], days),
        "open": open_.ravel(), "high": (np.maximum(open_, close) * (1 + wiggle)).ravel(),
        "low": (np.minimum(open_, close) * (1 - wiggle)).ravel(), "close": close.ravel(), "volume": volume.ravel()})
    return long


def fake_actions(long):
    """The one split in the made-up market, in the same form as data/corporate_actions.csv."""
    days = np.sort(long["date"].unique())
    return pd.DataFrame([{"date": pd.Timestamp(days[-100]), "ticker": "FAKE007", "kind": "wrong date", "ratio": 2.0}])


def fake_splits(long):
    """The same split, in the same form as data/splits.csv."""
    return fake_actions(long)[["date", "ticker", "ratio"]]
