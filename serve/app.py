"""REST service for the station model.

Built up across the book: Chapter 8 (the service), Chapter 11 (metrics and
prediction logging) and Chapter 13 (API keys and model file verification).
"""
import json
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from serve.security import require_api_key, verify_model_file

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start"]
MODEL_PATH = os.getenv("MODEL_PATH", "models/model.joblib")
MODEL_VERSION = os.getenv("MODEL_VERSION", "dev")
state = {}
log = logging.getLogger("predictions")
logging.basicConfig(level=logging.INFO, format="%(message)s")

REQUESTS = Counter("station_predict_requests_total", "Prediction requests", ["status"])
LATENCY = Histogram("station_predict_latency_seconds", "Prediction latency in seconds")
SCORES = Histogram("station_predicted_probability", "Distribution of predicted probabilities",
                   buckets=[0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])


class StationReading(BaseModel):
    hour: int = Field(ge=0, le=23)
    temp_c: float = Field(ge=-40, le=50)
    is_weekend: int = Field(ge=0, le=1)
    is_raining: int = Field(ge=0, le=1)
    bikes_at_start: int = Field(ge=0, le=40)


class Prediction(BaseModel):
    probability_empty: float
    model_version: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    verify_model_file(MODEL_PATH, os.getenv("MODEL_SHA256"))
    state["model"] = joblib.load(MODEL_PATH)   # load once at startup, not per request
    yield
    state.clear()


app = FastAPI(title="station-empty-predictor", lifespan=lifespan)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    if "model" not in state:
        raise HTTPException(status_code=503, detail="model not loaded")
    return {"status": "ready", "model_version": MODEL_VERSION}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict", response_model=list[Prediction], dependencies=[Depends(require_api_key)])
def predict(readings: list[StationReading]):
    if not readings:
        raise HTTPException(status_code=422, detail="send at least one reading")
    start = time.perf_counter()
    try:
        df = pd.DataFrame([r.model_dump() for r in readings])[FEATURES]
        probs = state["model"].predict_proba(df)[:, 1]
    except Exception:
        REQUESTS.labels(status="error").inc()
        raise
    LATENCY.observe(time.perf_counter() - start)
    REQUESTS.labels(status="ok").inc()
    results = []
    for reading, p in zip(readings, probs):
        SCORES.observe(float(p))
        request_id = str(uuid.uuid4())
        # One JSON line per prediction: joined with real outcomes later to measure quality.
        log.info(json.dumps({"request_id": request_id, "model_version": MODEL_VERSION,
                             "features": reading.model_dump(), "probability_empty": float(p)}))
        results.append(Prediction(probability_empty=round(float(p), 4), model_version=MODEL_VERSION))
    return results
