"""Every number the system uses. Change a rule here and nowhere else."""
from dataclasses import dataclass

STOCK_FACTORS = ("momentum", "near_high", "smoothness", "conviction")
REJECTED = ("calm", "pullback", "busier")     # tested on 2016-2022 and dropped, see PLAN.md


@dataclass(frozen=True)
class Config:
    # Universe
    universe_size: int = 200
    liquidity_days: int = 126

    # Factor windows, in trading days
    year: int = 252
    skip_month: int = 21
    calm_days: int = 126
    conviction_days: int = 63
    health_vol_days: int = 21
    health_corr_days: int = 63
    health_memory: int = 756

    # Decision
    sleeves: int = 4             # one quarter of the money is reviewed each week, in turn
    factors: tuple = STOCK_FACTORS
    use_health: bool = True
    buy_score: float = 75
    sell_score: float = 50
    health_half: float = 50      # below this, the sleeve under review is cut to half
    health_stop: float = 25      # below this, no new buys

    # Risk
    capital: float = 1_000_000
    max_positions: int = 15      # per sleeve
    max_weight: float = 0.08     # one stock across all sleeves, checked when buying and at reviews
    max_volume_share: float = 0.01
    risk_per_stock: float = 0.01 # across all sleeves
    atr_days: int = 20
    stop_atr: float = 5.0
    trailing: bool = False       # does the stop rise with the price?
    max_drawdown: float = 0.20   # whole portfolio, from its peak
    pause_days: int = 65         # 13 weeks
    monthly_target: float = 0.01

    # Costs, as a fraction of traded value (NSE delivery rates, December 2026)
    stt: float = 0.001           # both sides
    exchange_fee: float = 0.0000307
    sebi_fee: float = 0.000001
    stamp_duty: float = 0.00015  # buy side only
    gst: float = 0.18            # on exchange fee, SEBI fee and depository fee
    dp_fee: float = 20.0         # rupees per stock sold
    slippage: float = 0.001      # each side
    cash_rate: float = 0.06      # assumed fixed-deposit rate, used only for a stricter Sharpe ratio

    # Dates
    dev_start: str = "2016-11-01"   # first day with enough history for every factor
    dev_end: str = "2022-12-31"
    locked_start: str = "2023-01-01"
    locked_end: str = "2026-11-27"
