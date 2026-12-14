"""Load test: each simulated user posts batches of 10 readings."""
import os
import random

from locust import HttpUser, between, task


def reading():
    return {"hour": random.randint(0, 23),
            "temp_c": round(random.uniform(-5, 35), 1),
            "is_weekend": random.randint(0, 1),
            "is_raining": random.randint(0, 1),
            "bikes_at_start": random.randint(0, 15)}


class StationClient(HttpUser):
    wait_time = between(0.5, 1.5)  # think time between calls

    def on_start(self):
        # Chapter 13: without the key, every call is a fast 401
        self.client.headers["X-API-Key"] = os.environ["API_KEY"]

    @task
    def predict_batch(self):
        batch = [reading() for _ in range(10)]
        self.client.post("/predict", json=batch)
