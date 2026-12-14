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
pip install -r requirements.txt -r serve/requirements.txt \
    httpx==0.28.1 pytest==9.2.0

mkdir -p data models
python src/data.py          # wrote 20000 rows to data/stations.csv
python src/train.py         # {"val_auc": 0.8599, "test_auc": 0.8588}
python -m pytest -q tests   # 30 passed
```

## What's where

| Folder or file | Chapter | What it is |
|---|---|---|
| `chapter1/` | 1 | The drift lab and the model fingerprint script |
| `src/data.py`, `src/train.py`, `train.sh`, `Dockerfile` | 2 | Data, training, training image |
| `Dockerfile.single`, `.dockerignore` | 2 | Single-stage image for comparison |
| `project.yaml`, `src/check_charter.py`, `src/baseline.py` | 3 | Charter and baselines |
| `src/score_winter.py` | 3 | Scores the model on winter data |
| `params.yaml`, `dvc.yaml`, `src/register.py` | 4 | DVC pipeline and MLflow registry |
| `src/set_champion.py` | 4 | Moves the `@champion` alias |
| `src/features.py`, `src/validate_data.py` | 5 | Features and data validation |
| `pipelines/airflow/` | 5 | Airflow DAG |
| `feature_repo/`, `src/make_feast_source.py`, `src/query_features.py` | 5 | Feast example |
| `src/sweep.py`, `src/eval_winter.py` | 6 | Tracked sweep, winter evaluation |
| `tests/`, `.github/workflows/ci.yml` | 7 | Tests and CI |
| `serve/` | 8, 11, 13 | REST service, batch and stream scoring, image |
| `k8s/00` to `k8s/60` | 9 | Cluster, Deployment, Gateway, HPA, policies |
| `k8s/70` to `k8s/74`, `src/compare_models.py` | 10 | Rollouts, challenger, canary and shadow routes |
| `k8s/80`, `k8s/81`, `src/prediction_log.py` | 11 | Prometheus scraping and alert rules |
| `src/simulate_traffic.py`, `src/drift_report.py` | 11 | Drift check |
| `src/quality_monitor.py` | 11 | Live quality check |
| `infra/` | 12 | Terraform, state bootstrap script, plan tests |
| `serve/security.py`, `MODEL_CARD.md` | 13 | API keys, model hash, model card |
| `src/benchmark.py`, `src/maturity.py`, `locustfile.py` | 14 | Benchmark, maturity, load test |
| `.github/workflows/retrain.yaml`, `release.yaml` | App. B | Retrain and release pipeline |
| `src/fetch_model.py`, `requirements-ci.txt` | App. B | Model download with hash check, CI pins |
| `RUNBOOK.md` | App. B | Runbook |

Some chapters install extra tools as they go (DVC, MLflow, Evidently, Airflow,
Feast, Kafka, Locust). Each chapter gives the exact `pip install` line.

## What has been tested

These were run for the December 2026 edition:

- The Python code and its 30 tests.
- The services, in Docker and with uvicorn.
- The Locust load test.
- The registry hand-off in `register.py` and `fetch_model.py`, against a local
  MLflow, including a tampered-model check.

These were checked without being run against a live system:

- The Kubernetes manifests, with kubeconform.
- The GitHub workflows, with actionlint.
- The Dockerfiles, with hadolint.
- The Terraform, with `terraform validate` and `terraform test` using a mock
  AWS provider.

None of these were applied to a real cluster, cloud account or GitHub
repository, so watch each step the first time you run them.

The Terraform lab in Chapter 12 creates real AWS resources that cost a small
amount of money. Run `terraform destroy` when you finish.

## Differences from the printed listings

- Files that the book builds up over several chapters, such as `serve/app.py`,
  `src/register.py` and `tests/test_api.py`, are here in their final form.
- `k8s/40-hpa.yaml` has the Chapter 10 change applied: it scales the Rollout.
  With only Chapter 9 applied, point it at the Deployment instead.
- `infra/bootstrap-state.sh` is the one-time state bucket setup from
  Chapter 12, and `infra/tests/` holds the plan tests run with a mock provider.
