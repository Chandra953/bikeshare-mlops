"""Streaming scorer: read station readings from Kafka and write
predictions back. At-least-once: offsets are committed only once
every message from the batch is confirmed delivered, so a crash
replays events and consumers downstream may see duplicates."""
import json
import os
import signal
import sys

import joblib
import pandas as pd
from confluent_kafka import Consumer, KafkaException, Producer
from pydantic import ValidationError

from serve.app import FEATURES, StationReading

BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
VERSION = os.getenv("MODEL_VERSION", "dev")
model = joblib.load(os.getenv("MODEL_PATH", "models/model.joblib"))
col = list(model.classes_).index(1)
consumer = Consumer({"bootstrap.servers": BROKER,
                     "group.id": "station-scorer",
                     "auto.offset.reset": "earliest",
                     "enable.auto.commit": False})
producer = Producer({"bootstrap.servers": BROKER,
                     "enable.idempotence": True})
failures = []


def delivered(err, msg):
    if err is not None:
        failures.append(err)


def send(topic, value, **kw):
    producer.produce(topic, value, on_delivery=delivered, **kw)


def parse(msg):
    """A valid reading, or None after the raw message goes to
    the dead-letter topic for a person to look at."""
    raw = msg.value() or b""
    try:
        return StationReading.model_validate_json(raw)
    except ValidationError as e:
        send("station-readings-dlq", raw,
             headers={"error": str(e)[:500]})
        return None


# Kubernetes stops pods with SIGTERM: exit through finally.
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
consumer.subscribe(["station-readings"])
try:
    while True:
        msgs = consumer.consume(num_messages=100, timeout=1.0)
        if not msgs:
            continue
        for m in msgs:
            if m.error():
                raise KafkaException(m.error())
        readings = [r for r in map(parse, msgs) if r is not None]
        if readings:
            df = pd.DataFrame([r.model_dump() for r in readings])
            probs = model.predict_proba(df[FEATURES])[:, col]
            for r, p in zip(readings, probs):
                send("station-predictions", json.dumps(
                    {**r.model_dump(), "model_version": VERSION,
                     "probability_empty": round(float(p), 4)}))
        if producer.flush(30) > 0 or failures:
            raise RuntimeError(f"delivery failed: {failures[:3]}")
        consumer.commit(asynchronous=False)
finally:
    consumer.close()
