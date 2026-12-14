"""API tests: the service validates input and returns
well-formed predictions."""
import hashlib

import joblib
import pytest
from fastapi.testclient import TestClient

from serve.app import MAX_BATCH, app

GOOD = {"hour": 8, "temp_c": 22.5, "is_weekend": 0,
        "is_raining": 0, "bikes_at_start": 2}


@pytest.fixture(scope="module")
def client(trained, tmp_path_factory):
    path = tmp_path_factory.mktemp("m") / "model.joblib"
    joblib.dump(trained[0], path)
    keys = path.parent / "keys"
    keys.write_text("test-key-123\n")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    # The app reads these at startup. MonkeyPatch puts the old
    # values back afterwards, so other tests aren't affected.
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("MODEL_PATH", str(path))
        mp.setenv("MODEL_SHA256", digest)
        mp.setenv("API_KEYS_FILE", str(keys))
        key = {"X-API-Key": "test-key-123"}
        with TestClient(app, headers=key) as c:
            yield c


def test_ready(client):
    assert client.get("/readyz").json()["status"] == "ready"


def test_predict_returns_probability(client):
    out = client.post("/predict", json=[GOOD]).json()
    assert 0 <= out[0]["probability_empty"] <= 1


def test_rejects_out_of_range_hour(client):
    bad = {**GOOD, "hour": 25}
    assert client.post("/predict", json=[bad]).status_code == 422


def test_rejects_missing_field(client):
    bad = {k: v for k, v in GOOD.items() if k != "temp_c"}
    assert client.post("/predict", json=[bad]).status_code == 422


def test_rejects_empty_and_oversized_batches(client):
    too_many = [GOOD] * (MAX_BATCH + 1)
    for body in ([], too_many):
        r = client.post("/predict", json=body)
        assert r.status_code == 422


def test_metrics_and_request_id(client):
    r = client.post("/predict", json=[GOOD, GOOD],
                    headers={"x-request-id": "abc123"})
    assert r.headers["x-request-id"] == "abc123"
    client.post("/predict", json=[{**GOOD, "hour": 99}])
    body = client.get("/metrics").text
    assert 'status="ok"' in body
    assert 'status="invalid"' in body
    assert "station_predictions_total" in body
    assert "station_predicted_probability_bucket" in body


def test_rejects_missing_api_key(client):
    saved = client.headers.pop("X-API-Key")
    try:
        r = client.post("/predict", json=[GOOD])
    finally:
        client.headers["X-API-Key"] = saved
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "ApiKey"


def test_rejects_wrong_api_key(client):
    for bad in ("nope", "kéy".encode()):
        r = client.post("/predict", json=[GOOD],
                        headers={"X-API-Key": bad})
        assert r.status_code == 401
