"""API tests: the service validates input and returns well-formed predictions."""
import hashlib
import os
import sys
from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

GOOD = {"hour": 8, "temp_c": 22.5, "is_weekend": 0, "is_raining": 0, "bikes_at_start": 2}


@pytest.fixture(scope="module")
def client(trained, tmp_path_factory):
    model_file = tmp_path_factory.mktemp("m") / "model.joblib"
    joblib.dump(trained[0], model_file)
    keys_file = model_file.parent / "keys"
    keys_file.write_text("test-key-123\n")
    os.environ["MODEL_PATH"] = str(model_file)
    os.environ["MODEL_SHA256"] = hashlib.sha256(model_file.read_bytes()).hexdigest()
    os.environ["API_KEYS_FILE"] = str(keys_file)
    from serve.app import app
    with TestClient(app, headers={"X-API-Key": "test-key-123"}) as c:
        yield c


def test_ready(client):
    assert client.get("/readyz").json()["status"] == "ready"


def test_predict_returns_probability(client):
    out = client.post("/predict", json=[GOOD]).json()
    assert 0 <= out[0]["probability_empty"] <= 1


def test_rejects_out_of_range_hour(client):
    assert client.post("/predict", json=[{**GOOD, "hour": 25}]).status_code == 422


def test_rejects_missing_field(client):
    bad = {k: v for k, v in GOOD.items() if k != "temp_c"}
    assert client.post("/predict", json=[bad]).status_code == 422


def test_metrics_exposed(client):
    client.post("/predict", json=[GOOD])
    body = client.get("/metrics").text
    assert 'station_predict_requests_total{status="ok"}' in body
    assert "station_predicted_probability_bucket" in body


def test_rejects_missing_api_key(client):
    r = client.post("/predict", json=[GOOD], headers={"X-API-Key": ""})
    assert r.status_code == 401


def test_rejects_wrong_api_key(client):
    r = client.post("/predict", json=[GOOD], headers={"X-API-Key": "nope"})
    assert r.status_code == 401
