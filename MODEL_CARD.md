# Model card: station-empty-predictor

- **Owner:** platform-ml-team
- **Intended use:** prioritize bike rebalancing trucks one hour ahead.
- **Out of scope:** pricing, rider-level decisions, any use affecting individuals.
- **Training data:** hourly dock readings and weather, summer season; no personal data.
- **Evaluation:** test AUC 0.859; beats rule-of-thumb baseline by 0.075 AUC.
- **Known limitations:** trained on summer data; quality drops in winter (Ch. 11).
- **Monitoring:** daily drift report; live AUC and calibration after 1-hour label delay.
- **Approval:** promoted to @champion by <name>, <date>, registry version <n>.
