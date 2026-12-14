"""Run a tracked hyperparameter sweep with MLflow and report the best run."""
import itertools

import mlflow
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from train import FEATURES, TARGET

GRID = {"n_estimators": [50, 100, 200], "max_depth": [2, 3, 4], "learning_rate": [0.05, 0.1]}

if __name__ == "__main__":
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("station-empty-sweep")
    df = pd.read_csv("data/stations.csv")
    train_df, val_df = train_test_split(df, test_size=0.25, random_state=42)

    with mlflow.start_run(run_name="grid-sweep") as parent:
        mlflow.log_param("data_rows", len(df))
        for n, depth, lr in itertools.product(*GRID.values()):
            with mlflow.start_run(run_name=f"n{n}-d{depth}-lr{lr}", nested=True):
                params = {"n_estimators": n, "max_depth": depth, "learning_rate": lr}
                mlflow.log_params(params)
                model = GradientBoostingClassifier(random_state=42, **params)
                model.fit(train_df[FEATURES], train_df[TARGET])
                auc = roc_auc_score(val_df[TARGET], model.predict_proba(val_df[FEATURES])[:, 1])
                mlflow.log_metric("val_auc", auc)

    runs = mlflow.search_runs(
        experiment_names=["station-empty-sweep"],
        filter_string=f"tags.mlflow.parentRunId = '{parent.info.run_id}'",
        order_by=["metrics.val_auc DESC"],
    )
    cols = ["params.n_estimators", "params.max_depth", "params.learning_rate", "metrics.val_auc"]
    print(runs[cols].head(5).to_string(index=False))
