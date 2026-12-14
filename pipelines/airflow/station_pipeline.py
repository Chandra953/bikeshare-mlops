"""Run the station pipeline hourly, one DVC stage per task."""
import os
import subprocess
from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

# Assumes every task runs on one machine, in one checkout of
# the repository (for example the LocalExecutor). With workers
# on several machines, each task must dvc pull its inputs and
# dvc push its outputs through remote storage instead.
PROJECT = os.environ.get("BIKESHARE_PROJECT",
                         "/opt/bikeshare-mlops")
DVC = f"{PROJECT}/.venv/bin/dvc"


def run_stage(stage: str) -> None:
    # A list of arguments, not a shell string, so nothing in
    # it can be read as shell syntax. DVC takes the settings
    # from params.yaml, exactly as dvc repro does by hand.
    subprocess.run([DVC, "repro", "--single-item", stage],
                   check=True, cwd=PROJECT)


def alert(context) -> None:
    ti = context["ti"]
    # Replace with your chat, email or paging hook.
    print(f"ALERT: {ti.dag_id}.{ti.task_id} failed")


@dag(
    schedule="@hourly",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
        "on_failure_callback": alert,
    },
    tags=["bikeshare"],
)
def station_pipeline():
    @task
    def generate():
        run_stage("generate")

    @task
    def validate():
        run_stage("validate")

    @task
    def train():
        run_stage("train")

    generate() >> validate() >> train()


station_pipeline()
