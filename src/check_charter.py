"""Fail fast if the project charter is missing a lifecycle decision."""
import sys

import yaml

REQUIRED = [
    "business_goal", "decision_supported", "success_metric.name",
    "ml_metric.name", "ml_metric.minimum", "baseline.name",
    "data.sources", "serving.mode", "monitoring.drift_check",
    "retirement.triggers",
]


def lookup(doc, dotted):
    for key in dotted.split("."):
        if not isinstance(doc, dict) or key not in doc:
            return None
        doc = doc[key]
    return doc


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "project.yaml"
    with open(path) as f:
        charter = yaml.safe_load(f)
    missing = [k for k in REQUIRED if lookup(charter, k) in (None, "", [])]
    if missing:
        print("Charter incomplete. Missing:", ", ".join(missing))
        sys.exit(1)
    print(f"Charter for '{charter['project']}' covers every lifecycle stage.")
