import json

import joblib
import pandas as pd
from confluent_kafka import Consumer, Producer

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start"]
model = joblib.load("models/model.joblib")
consumer = Consumer({"bootstrap.servers": "localhost:9092", "group.id": "station-scorer",
                     "auto.offset.reset": "latest", "enable.auto.commit": False})
producer = Producer({"bootstrap.servers": "localhost:9092"})
consumer.subscribe(["station-readings"])

try:
    while True:
        msgs = consumer.consume(num_messages=100, timeout=1.0)   # small micro-batches
        events = [json.loads(m.value()) for m in msgs if m.error() is None]
        if not events:
            continue
        probs = model.predict_proba(pd.DataFrame(events)[FEATURES])[:, 1]
        for event, p in zip(events, probs):
            producer.produce("station-predictions",
                             json.dumps({**event, "probability_empty": round(float(p), 4)}))
        producer.flush()
        consumer.commit(asynchronous=False)   # commit only after outputs are written
finally:
    consumer.close()
