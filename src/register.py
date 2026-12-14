"""Register the model the DVC pipeline built, with its lineage."""
import argparse
import hashlib
import json
import os
import subprocess

import joblib
import mlflow
import pandas as pd
import yaml
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
from mlflow.models import infer_signature

from train import FEATURES

MODEL_NAME = "station-empty-predictor"
DATA = "data/stations.csv"


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], capture_output=True,
                         text=True, check=True)
    return out.stdout.strip()


def git_commit() -> str:
    try:
        sha = git("rev-parse", "HEAD")
        dirty = git("status", "--porcelain",
                    "--untracked-files=no")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"
    return sha + ("-dirty" if dirty else "")


def data_md5() -> str:
    """The hash dvc.lock recorded for the training data."""
    with open("dvc.lock") as f:
        lock = yaml.safe_load(f)
    for dep in lock["stages"]["train"]["deps"]:
        if dep["path"] == DATA:
            return dep["md5"]
    return "unknown"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-auc", type=float, default=0.80)
    args = parser.parse_args()

    mlflow.set_tracking_uri(os.environ.get(
        "MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("station-empty")
    X = pd.read_csv(DATA)[FEATURES]
    model = joblib.load("models/model.joblib")
    with open("models/metrics.json") as f:
        metrics = json.load(f)
    with open("params.yaml") as f:
        params = yaml.safe_load(f)["train"]

    with mlflow.start_run():
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tags({"git_commit": git_commit(),
                         "data_version": data_md5()})
        signature = infer_signature(
            X, model.predict_proba(X)[:, 1])
        info = mlflow.sklearn.log_model(
            model, name="model", signature=signature,
            input_example=X.head(3),
            registered_model_name=MODEL_NAME,
            skops_trusted_types=["sklearn.tree._tree.Tree"])
        # The exact file the service loads, so the release job
        # can bake in these bytes and check them (Appendix B).
        mlflow.log_artifact("models/model.joblib")

    client = MlflowClient()
    version = info.registered_model_version
    for key, value in metrics.items():
        client.set_model_version_tag(
            MODEL_NAME, version, key, str(value))
    with open("models/model.joblib", "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    client.set_model_version_tag(
        MODEL_NAME, version, "model_sha256", sha)
    val_auc = metrics["val_auc"]
    if val_auc >= args.min_auc:
        client.set_registered_model_alias(
            MODEL_NAME, "champion", version)
        print(f"Version {version} passed (val_auc {val_auc})"
              " and is now @champion")
    else:
        client.set_model_version_tag(
            MODEL_NAME, version, "status", "rejected")
        print(f"Version {version} rejected: val_auc {val_auc}"
              f" < {args.min_auc}")

    try:
        champion = mlflow.sklearn.load_model(
            f"models:/{MODEL_NAME}@champion")
    except MlflowException:
        print("No version has passed yet, so there is no"
              " @champion to load.")
    else:
        sample = champion.predict_proba(X.head(3))[:, 1]
        print("Loaded @champion, sample predictions:",
              sample.round(3))
