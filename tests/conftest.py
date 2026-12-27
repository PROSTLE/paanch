import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))

from paanch import data, factors                    # noqa: E402
from paanch.config import Config                    # noqa: E402
from paanch.simulate import fake_actions, fake_market, fake_splits   # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    return Config()


@pytest.fixture(scope="session")
def long():
    return fake_market()


@pytest.fixture(scope="session")
def market(long, cfg):
    return data.build(long, cfg, fake_actions(long), fake_splits(long))


@pytest.fixture(scope="session")
def scores(market, cfg):
    return factors.compute_all(market, cfg)
