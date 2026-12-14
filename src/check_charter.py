"""Fail fast if the project charter is missing a required field."""
import sys

import yaml

REQUIRED = [
    "project", "owner", "business_goal", "decision_supported",
    "success_metric.name", "ml_metric.name", "ml_metric.minimum",
    "baseline.name", "baseline.required_gain", "data.sources",
    "data.contains_personal_data", "serving.mode",
    "monitoring.drift_check", "monitoring.label_delay_hours",
    "retirement.triggers", "retirement.owner_signoff_required",
]
EMPTY = (None, [], {})


def lookup(doc, dotted):
    for key in dotted.split("."):
        if not isinstance(doc, dict) or key not in doc:
            return None
        doc = doc[key]
    return doc


def is_missing(value):
    if isinstance(value, str):
        return value.strip().lower() in ("", "unknown")
    return any(value is e or value == e for e in EMPTY)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "project.yaml"
    with open(path) as f:
        charter = yaml.safe_load(f) or {}
    missing = [k for k in REQUIRED if is_missing(lookup(charter, k))]
    if missing:
        print("Charter incomplete. Missing:", ", ".join(missing))
        sys.exit(1)
    name = charter.get("project")
    print(f"Charter for {name!r} has every required field.")
