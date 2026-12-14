"""Point @champion at a model version: a promotion or a rollback."""
import os
import sys

import mlflow
from mlflow import MlflowClient

mlflow.set_tracking_uri(os.environ.get(
    "MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
version = sys.argv[1]
MlflowClient().set_registered_model_alias(
    "station-empty-predictor", "champion", version)
print(f"@champion now points at version {version}")
