"""REST service for the station model, with metrics and a
prediction log (Chapter 11)."""
import json
import logging
import os
import sys
import time
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated

import joblib
import pandas as pd
from fastapi import (
    Body,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Request,
    Response,
)
from fastapi.exception_handlers import (
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)
from pydantic import BaseModel, Field

from serve.security import require_api_key, verify_model_file

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining",
            "bikes_at_start"]
MODEL_VERSION = os.getenv("MODEL_VERSION", "dev")
MAX_BATCH = 500
state = {}

# New in Chapter 11: metrics. One process serves one model
# version, so the label adds one series per release, not per
# request. Status is ok, invalid (rejected input) or error.
REQUESTS = Counter(
    "station_predict_requests_total",
    "Prediction requests by outcome",
    ["status", "model_version"])
PREDICTIONS = Counter(
    "station_predictions_total",
    "Rows scored (a request can carry up to 500)",
    ["model_version"])
LATENCY = Histogram(
    "station_predict_latency_seconds",
    "Time to answer /predict, failures included",
    ["model_version"])
SCORES = Histogram(
    "station_predicted_probability",
    "Predicted probability that the station runs empty",
    ["model_version"],
    buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])

# One JSON line per prediction on stdout, where Kubernetes
# collects container logs. These lines are what Step 3 and
# Step 4 read later.
log = logging.getLogger("predictions")
log.setLevel(logging.INFO)
log.addHandler(logging.StreamHandler(sys.stdout))
log.propagate = False


class StationReading(BaseModel):
    # New: optional, logged so you can tell stations apart,
    # never passed to the model.
    station_id: str | None = Field(default=None, max_length=40)
    hour: int = Field(ge=0, le=23)
    temp_c: float = Field(ge=-40, le=50)
    is_weekend: int = Field(ge=0, le=1)
    is_raining: int = Field(ge=0, le=1)
    # The training data never has more than 15 bikes, so refuse
    # what the model has never seen rather than guess.
    bikes_at_start: int = Field(ge=0, le=15)


class Prediction(BaseModel):
    probability_empty: float
    model_version: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load once at startup, not per request. joblib files are
    # pickles and run code when loaded: only load model files
    # your own pipeline built.
    path = os.getenv("MODEL_PATH", "models/model.joblib")
    verify_model_file(path, os.getenv("MODEL_SHA256"))
    model = joblib.load(path)
    state["model"] = model
    state["col"] = list(model.classes_).index(1)
    yield
    state.clear()


app = FastAPI(title="station-empty-predictor", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def count_invalid(request: Request, exc):
    # Bad input never reaches predict(), so count it here.
    if request.url.path == "/predict":
        REQUESTS.labels("invalid", MODEL_VERSION).inc()
    return await request_validation_exception_handler(
        request, exc)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    if "model" not in state:
        raise HTTPException(503, detail="model not loaded")
    return {"status": "ready", "model_version": MODEL_VERSION}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(),
                    media_type=CONTENT_TYPE_LATEST)


Readings = Annotated[list[StationReading],
                     Body(min_length=1, max_length=MAX_BATCH)]
RequestId = Annotated[str | None, Header(max_length=100)]


@app.post("/predict", response_model=list[Prediction],
          dependencies=[Depends(require_api_key)])
def predict(readings: Readings, response: Response,
            x_request_id: RequestId = None):
    # Keep the caller's id (Envoy adds one at the gateway) so
    # a log line can be matched to the request and, later, to
    # its outcome. Make one up only if there is none.
    req_id = x_request_id or uuid.uuid4().hex
    response.headers["x-request-id"] = req_id
    status = "error"
    start = time.perf_counter()
    try:
        if "model" not in state:
            raise HTTPException(503, detail="model not loaded")
        df = pd.DataFrame([r.model_dump() for r in readings])
        probs = state["model"].predict_proba(df[FEATURES])
        status = "ok"
    finally:
        LATENCY.labels(MODEL_VERSION).observe(
            time.perf_counter() - start)
        REQUESTS.labels(status, MODEL_VERSION).inc()

    now = datetime.now(UTC).isoformat(
        timespec="milliseconds")
    PREDICTIONS.labels(MODEL_VERSION).inc(len(readings))
    results = []
    for i, (r, p) in enumerate(zip(readings,
                                   probs[:, state["col"]])):
        p = round(float(p), 4)
        SCORES.labels(MODEL_VERSION).observe(p)
        # Flat fields, one row per prediction: easy to load
        # into pandas or a log table. Row i of a batch gets
        # the id "<request id>-<i>".
        log.info(json.dumps({
            "ts": now, "request_id": f"{req_id}-{i}",
            "model_version": MODEL_VERSION,
            **r.model_dump(), "probability_empty": p}))
        results.append(Prediction(probability_empty=p,
                                  model_version=MODEL_VERSION))
    return results
