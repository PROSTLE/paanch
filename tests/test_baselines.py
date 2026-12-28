"""The rivals have to be fair, or beating them means nothing."""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from paanch import baselines


def test_the_index_fund_starts_with_our_money(market, cfg):
    days = market.close.index
    fund = pd.Series(np.linspace(50, 100, len(days)), days)
    c = baselines.index_fund(replace(market, index_fund=fund), cfg, days[600], days[-1])
    assert c.iloc[0] == cfg.capital and c.iloc[-1] / c.iloc[0] == pytest.approx(fund.iloc[-1] / fund.iloc[600])
