# Model card: station-empty-predictor

- **Owner:** ml-platform-team
- **Intended use:** send rebalancing trucks to stations likely
  to be empty in an hour.
- **Out of scope:** pricing, rider-level decisions, any use
  that affects individuals.
- **Training data:** hourly dock readings and weather, summer
  season; no personal data.
- **Evaluation:** test AUC 0.859; 0.075 above the
  rule-of-thumb baseline.
- **Known limitations:** trained on summer data; quality drops
  in winter (Chapter 11).
- **Monitoring:** daily drift report; live AUC and calibration
  once labels arrive, an hour later.
- **Approval:** promoted to @champion by NAME on DATE,
  registry version N, model_sha256 HASH (copy all four from
  the registry when you promote).
