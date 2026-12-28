from paanch import decision
from paanch.config import Config
from paanch.decision import BUY, HOLD, SELL, STAY_OUT, decide

cfg = Config()
nan = float("nan")


def row(*v):
    return dict(zip(cfg.factors, v))


def test_buys_a_strong_stock_in_a_healthy_market():
    d = decide(row(90, 80, 70, 80), 60, False, cfg)
    assert d.action == BUY and d.score == 80


def test_stays_out_of_a_strong_stock_in_a_sick_market():
    d = decide(row(90, 80, 70, 80), 20, False, cfg)
    assert d.action == STAY_OUT and "unhealthy market" in d.reason


def test_holds_between_the_two_lines_and_sells_below():
    assert decide(row(60, 60, 60, 60), 60, True, cfg).action == HOLD
    assert decide(row(40, 40, 40, 40), 60, True, cfg).action == SELL


def test_missing_data_never_buys():
    assert decide(row(90, nan, 90, 90), 90, False, cfg).action == STAY_OUT
    assert decide(row(90, 90, 90, 90), nan, False, cfg).action == STAY_OUT
    assert decide(row(90, nan, 90, 90), 90, True, cfg).action == SELL


def test_reason_names_the_strongest_and_weakest_factor():
    reason = decide(row(95, 80, 80, 60), 60, False, cfg).reason
    assert "strong 12-month trend (95)" in reason and "money flowing in (60)" in reason


def test_the_exact_limits():
    assert decide(row(75, 75, 75, 75), 60, False, cfg).action == BUY
    assert decide(row(74, 75, 75, 75), 60, False, cfg).action == STAY_OUT
    assert decide(row(50, 50, 50, 50), 60, True, cfg).action == HOLD


def test_a_sick_market_blocks_buying_but_does_not_force_a_sale():
    assert decide(row(90, 90, 90, 90), 24.9, False, cfg).action == STAY_OUT
    assert decide(row(90, 90, 90, 90), 25, False, cfg).action == BUY
    assert decide(row(60, 60, 60, 60), 5, True, cfg).action == HOLD


def test_numbers_just_under_a_limit_show_a_decimal():
    assert decision.show(49.75, 50) == "49.8" and decision.show(48.2, 50) == "48" and decision.show(50.2, 50) == "50"
