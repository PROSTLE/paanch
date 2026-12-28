"""The check itself has to work: it must pass on honest code and fail on code that peeks."""
from paanch import factors, future_check


def test_the_check_passes_on_our_system(long, cfg):
    days = sorted(long.date.unique())
    row = future_check.compare(long, cfg, None, None, [(days[600], days[850])]).iloc[0]
    assert row["same trades"] and row["largest difference in rupees"] == 0 and row["trades"] > 20


def test_the_check_catches_a_factor_that_peeks(long, cfg, monkeypatch):
    honest = factors.compute_all

    def peeking(market, cfg):
        """Give each stock the momentum it will only have a month later."""
        out = honest(market, cfg)
        return out | {"momentum": out["momentum"].shift(-20)}

    monkeypatch.setattr(factors, "compute_all", peeking)
    days = sorted(long.date.unique())
    row = future_check.compare(long, cfg, None, None, [(days[600], days[850])]).iloc[0]
    assert not row["same trades"]
