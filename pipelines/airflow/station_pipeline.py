from datetime import datetime
import subprocess

from airflow.sdk import dag, task

PROJECT = "/opt/bikeshare-mlops"   # where the repository is checked out


def run(cmd: str) -> None:
    subprocess.run(cmd, shell=True, check=True, cwd=PROJECT)


@dag(schedule="@hourly", start_date=datetime(2026, 1, 1), catchup=False, tags=["bikeshare"])
def station_pipeline():
    @task
    def extract():
        run("python src/data.py --out data/stations.csv")

    @task
    def validate():
        run("python src/validate_data.py data/stations.csv")

    @task
    def train():
        run("python src/train.py --data data/stations.csv")

    extract() >> validate() >> train()


station_pipeline()
