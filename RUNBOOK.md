# Runbook: station-empty-predictor degradation

Replace each <...> before you publish this page.

**Owner:** ml-platform-team
**Escalation:** <on-call rotation>
**Last reviewed:** <date>

## Symptoms that send you here
- Page: StationApiDown, PredictionErrorRateHigh or
  PredictionLatencyHigh (k8s/81-alert-rules.yaml)
- Ticket: PredictionNoTraffic, PredictionInputsRejected or
  PredictionDistributionShift
- Ticket: quality_monitor.py exits 1 (live AUC below 0.80, or
  calibration off by more than 0.03)
- Ticket: drift_report.py exits 1 (more than 30% of features
  drifted)
- Either script exits 3: the check itself is broken. Fix the
  check before trusting any result from it.

## First 15 minutes
1. Is the service healthy? Error rate, latency, restarts:
   kubectl -n ml-serving get pods
   kubectl -n ml-serving logs deploy/station-api --tail=100
2. Which model is serving? GET /readyz shows model_version;
   compare it with MLflow's @champion.
3. What changed? Recent syncs in Argo CD, recent commits
   to k8s/, recent runs of the retrain and release workflows.

## Decide
- Errors after a release: roll back.
  kubectl argo rollouts undo station-api -n ml-serving
- Data pipeline broken (validation failures, missing
  columns): stop retraining, tell the data owner, keep the
  current champion serving.
- Quality dropped on healthy data (concept drift): run the
  retrain workflow and let the gates and canary decide:
  gh workflow run retrain.yaml
  If no challenger wins, fall back to the rule-of-thumb
  baseline (Chapter 3) and tell the operations team.

## Afterwards
- Write a short incident note: timeline, cause, fix,
  follow-up.
- Fix this runbook if any step was wrong or missing.
- If a retirement trigger in project.yaml fired, start the
  retirement process (Chapter 3).
