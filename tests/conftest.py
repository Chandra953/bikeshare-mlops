"""Shared fixtures: sample data, a trained model, the charter."""
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
# A teaching shortcut: put src/ on the import path. A larger
# project would make src/ an installable package instead, so
# names like data and train can't clash with other modules.
sys.path.insert(0, str(ROOT / "src"))

from data import make_station_data  # noqa: E402
from train import train  # noqa: E402


@pytest.fixture(scope="session")
def charter():
    with open(ROOT / "project.yaml") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="session")
def summer_df():
    return make_station_data(5_000, "summer", seed=1)


@pytest.fixture(scope="session")
def trained(summer_df):
    model, metrics = train(summer_df)
    return model, metrics
