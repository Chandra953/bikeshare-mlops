"""Chapter 1 lab: watch a good model go bad without a single line of code changing.

Run:  python drift_demo.py
"""
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining", "bikes_at_start"]


def make_station_data(n_rows, season, seed):
    """Simulate one bike-share station. Label = 1 if it runs empty within an hour."""
    rng = np.random.default_rng(seed)
    hour = rng.integers(0, 24, n_rows)
    is_weekend = rng.random(n_rows) < 2 / 7
    if season == "summer":
        temp_c = rng.normal(26, 4, n_rows)
        is_raining = rng.random(n_rows) < 0.10
        commute_hours = [7, 8, 9, 17, 18]
    else:  # winter: colder, wetter, and riders behave differently
        temp_c = rng.normal(3, 4, n_rows)
        is_raining = rng.random(n_rows) < 0.35
        commute_hours = [6, 7, 15, 16]  # darker evenings: people head home earlier
    bikes_at_start = rng.integers(0, 16, n_rows)

    commute_peak = np.isin(hour, commute_hours) & ~is_weekend
    leisure_peak = (hour >= 11) & (hour <= 16) & is_weekend
    logit = (
        -1.0
        + 2.5 * commute_peak
        + 1.2 * leisure_peak
        + 0.08 * (temp_c - 15)
        - 1.0 * is_raining
        - 0.35 * bikes_at_start
    )
    runs_empty = rng.random(n_rows) < 1 / (1 + np.exp(-logit))
    return pd.DataFrame(
        {
            "hour": hour,
            "temp_c": temp_c.round(1),
            "is_weekend": is_weekend.astype(int),
            "is_raining": is_raining.astype(int),
            "bikes_at_start": bikes_at_start,
            "runs_empty": runs_empty.astype(int),
        }
    )


def main():
    # 1. Train on summer data, exactly as a data scientist would in a notebook.
    summer = make_station_data(20_000, "summer", seed=1)
    train, test = train_test_split(summer, test_size=0.25, random_state=42)
    model = GradientBoostingClassifier(random_state=42)
    model.fit(train[FEATURES], train["runs_empty"])

    summer_auc = roc_auc_score(test["runs_empty"], model.predict_proba(test[FEATURES])[:, 1])
    print(f"Offline test AUC (summer holdout): {summer_auc:.3f}")

    # 2. Months later, winter arrives. Same model, same code, new world.
    winter = make_station_data(5_000, "winter", seed=2)
    winter_auc = roc_auc_score(winter["runs_empty"], model.predict_proba(winter[FEATURES])[:, 1])
    print(f"Production AUC (winter traffic):   {winter_auc:.3f}")

    # Probabilities matter too: if the model says 30%, about 30% should run empty.
    for name, df in [("summer holdout", test), ("winter traffic", winter)]:
        predicted = model.predict_proba(df[FEATURES])[:, 1].mean()
        actual = df["runs_empty"].mean()
        print(f"  {name:<15} predicted empty rate {predicted:.1%}, actual {actual:.1%}")

    # 3. The check MLOps adds: compare live inputs to training inputs, no labels needed.
    print("\nDrift check (two-sample Kolmogorov-Smirnov test, alert if p < 0.01):")
    for col in FEATURES:
        result = ks_2samp(train[col], winter[col])
        flag = "DRIFT" if result.pvalue < 0.01 else "ok"
        print(f"  {col:<15} KS={result.statistic:.3f}  p={result.pvalue:.2e}  {flag}")


if __name__ == "__main__":
    main()
