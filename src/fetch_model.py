"""Download a registered model's joblib file and check its hash.

Prints version=... and sha256=... lines, ready to append to
$GITHUB_OUTPUT. Exits non-zero if anything is missing or wrong.
"""
import argparse
import hashlib
import os
import sys

import mlflow
from mlflow import MlflowClient

MODEL_NAME = "station-empty-predictor"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="champion",
                    help="a version number, or an alias")
    ap.add_argument("--out", default="models")
    args = ap.parse_args()

    mlflow.set_tracking_uri(os.environ.get(
        "MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    client = MlflowClient()
    if args.version.isdigit():
        mv = client.get_model_version(MODEL_NAME, args.version)
    else:
        mv = client.get_model_version_by_alias(
            MODEL_NAME, args.version)
    expected = mv.tags.get("model_sha256")
    if not expected:
        sys.exit(f"version {mv.version} has no model_sha256 tag")
    path = mlflow.artifacts.download_artifacts(
        run_id=mv.run_id, artifact_path="model.joblib",
        dst_path=args.out)
    with open(path, "rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != expected:
        sys.exit(f"hash mismatch for version {mv.version}")
    print(f"version={mv.version}")
    print(f"sha256={actual}")
