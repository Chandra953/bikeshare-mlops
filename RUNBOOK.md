# Runbook: station-empty-predictor degradation

**Owner:** platform-ml-team · **Escalation:** <on-call rotation> · **Last reviewed:** <date>

## Symptoms that send you here
- Alert PredictionErrorRateHigh or PredictionLatencyHigh (page)
- quality_monitor.py: live AUC below 0.80, or calibration gap above 0.05 (ticket)
- Daily drift report: drifted share above 0.3 (ticket)

## First 15 minutes
1. Is the service healthy? Check error rate, latency, pod restarts:
   kubectl -n ml-serving get pods; kubectl -n ml-serving logs deploy/station-api --tail=100
2. Which model is serving? GET /readyz shows model_version; compare with MLflow @champion.
3. Did anything change? Check recent releases in Argo CD and recent commits to the config repo.

## Decide
- Service errors after a release -> roll back:
  kubectl argo rollouts undo station-api -n ml-serving
- Data pipeline broken (validation failures, missing columns) -> stop retraining,
  notify the data owner, keep the current champion serving.
- Quality dropped with healthy data (concept drift) -> trigger retraining
  (workflow_dispatch), let the gates and canary decide; if no challenger wins,
  fall back to the rule-of-thumb baseline and tell the operations team.

## Afterwards
- Write a short incident note: timeline, cause, fix, follow-up.
- Update this runbook if any step was wrong or missing.
- If a retirement trigger in project.yaml fired, start the retirement process (Chapter 3).
