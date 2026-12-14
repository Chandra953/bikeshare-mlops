"""Log a trained model to MLflow, register it, and promote it with an alias."""
import argparse
import subprocess

import mlflow
import pandas as pd
from mlflow import MlflowClient
from mlflow.models import infer_signature

from train import FEATURES, train

MODEL_NAME = "station-empty-predictor"


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/stations.csv")
    parser.add_argument("--data-version", default="unknown",
                        help="e.g. the md5 from data/stations.csv.dvc or dvc.lock")
    parser.add_argument("--min-auc", type=float, default=0.80)
    args = parser.parse_args()

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("station-empty")
    df = pd.read_csv(args.data)

    with mlflow.start_run() as run:
        model, metrics = train(df)
        mlflow.log_metrics(metrics)
        mlflow.set_tags({"git_commit": git_commit(), "data_version": args.data_version})
        signature = infer_signature(df[FEATURES], model.predict_proba(df[FEATURES])[:, 1])
        info = mlflow.sklearn.log_model(
            model, name="model", signature=signature,
            input_example=df[FEATURES].head(3), registered_model_name=MODEL_NAME,
            skops_trusted_types=["sklearn.tree._tree.Tree"])

    client = MlflowClient()
    version = info.registered_model_version
    client.set_model_version_tag(MODEL_NAME, version, "validation_auc", str(metrics["test_auc"]))
    if metrics["test_auc"] >= args.min_auc:
        client.set_registered_model_alias(MODEL_NAME, "champion", version)
        print(f"Version {version} passed (AUC {metrics['test_auc']}) and is now @champion")
    else:
        client.set_model_version_tag(MODEL_NAME, version, "status", "rejected")
        print(f"Version {version} rejected: AUC {metrics['test_auc']} < {args.min_auc}")

    champion = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}@champion")
    print("Loaded @champion, sample predictions:",
          champion.predict_proba(df[FEATURES].head(3))[:, 1].round(3))
