# bikeshare-mlops

Companion code for the book *MLOps with DevOps and AI* by Chandra Sekhar Singuru.

The book follows one example from start to finish: a model that predicts whether a
bike-share station will run out of bikes in the next hour, so an operator can send
a truck in time. The data is simulated on your own machine, so you don't need to
download anything and no real rider data is involved.

## Quick start

You need Python 3.13 (3.11 or later should also work) and Git.

```bash
git clone https://github.com/Chandra953/bikeshare-mlops.git
cd bikeshare-mlops
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r serve/requirements.txt httpx==0.28.1 pytest==9.2.0

mkdir -p data models
python src/data.py          # wrote 20000 rows to data/stations.csv
python src/train.py         # {"test_auc": 0.8588}
python -m pytest -q tests   # 24 passed
```

## What's where

| Folder or file | Chapter | What it is |
|---|---|---|
| `chapter1/` | 1 | The drift lab and the model fingerprint script |
| `src/data.py`, `src/train.py`, `Dockerfile` | 2 | Data generator, training script, training image |
| `project.yaml`, `src/check_charter.py`, `src/baseline.py` | 3 | Project charter and baselines |
| `params.yaml`, `dvc.yaml`, `src/register.py` | 4 | DVC pipeline and MLflow model registry |
| `src/features.py`, `src/validate_data.py`, `pipelines/`, `feature_repo/` | 5 | Features, data validation, Airflow DAG, Feast |
| `src/sweep.py` | 6 | Tracked hyperparameter sweep |
| `tests/`, `.github/workflows/ci.yml` | 7 | Code, data and model tests, and CI |
| `serve/` | 8, 11, 13 | REST service, batch and stream scoring, serving image |
| `k8s/` | 9, 10, 11 | Kubernetes, Gateway API, rollouts and alert rules |
| `src/compare_models.py` | 10 | Champion versus challenger check |
| `src/drift_report.py`, `src/quality_monitor.py` | 11 | Drift and live quality monitoring |
| `infra/` | 12 | Terraform for the AWS lab |
| `MODEL_CARD.md` | 13 | Model card template |
| `src/benchmark.py`, `src/maturity.py` | 14 | Latency benchmark and maturity self-assessment |
| `RUNBOOK.md`, `docs/capstone/` | Appendix B | Runbook and the capstone pipeline sketch |

Some chapters install extra tools as they go (DVC, MLflow, Great Expectations,
Evidently, Airflow, Feast, Kafka). Each chapter gives the exact `pip install` line.

## What has been tested

The Python code and its 24 tests run and pass. The Dockerfiles, Kubernetes manifests,
Terraform files and GitHub workflows were only syntax-checked, so test them in your
own environment before relying on them. The capstone workflow in `docs/capstone/` is
a sketch with placeholder steps, which is why it is kept out of `.github/workflows/`.

The Terraform lab in Chapter 12 creates real AWS resources that cost a small amount
of money. Run `terraform destroy` when you finish.

## Differences from the printed listings

- `serve/app.py` and `tests/test_api.py` are the final versions, with the Chapter 11
  and Chapter 13 changes already applied.
- `serve/requirements.txt` also lists `prometheus-client`, which the Chapter 11
  version of the service needs.
- The CI workflow installs the serving packages too, so the API tests can run.
- `serve/stream_score.py` is the Kafka consumer from Chapter 8, which the book shows
  without a file name.
