import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data import make_station_data  # noqa: E402
from train import train  # noqa: E402


@pytest.fixture(scope="session")
def summer_df():
    return make_station_data(5_000, "summer", seed=1)


@pytest.fixture(scope="session")
def trained(summer_df):
    model, metrics = train(summer_df)
    return model, metrics
