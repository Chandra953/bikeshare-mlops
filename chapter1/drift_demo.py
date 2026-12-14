"""Chapter 1 lab: watch a good model go bad, with no code change.

Run:  python drift_demo.py
"""
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, ks_2samp
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

FEATURES = ["hour", "temp_c", "is_weekend", "is_raining",
            "bikes_at_start"]


def make_station_data(n_rows, season, seed):
    """Simulate one station. Label = 1 if it runs empty within
    the next hour."""
    rng = np.random.default_rng(seed)
    hour = rng.integers(0, 24, n_rows)
    is_weekend = rng.random(n_rows) < 2 / 7
    if season == "summer":
        temp_c = rng.normal(26, 4, n_rows)
        is_raining = rng.random(n_rows) < 0.10
        commute_hours = [7, 8, 9, 17, 18]
    else:  # winter: colder, wetter, riders behave differently
        temp_c = rng.normal(3, 4, n_rows)
        is_raining = rng.random(n_rows) < 0.35
        # Darker evenings: people head home earlier.
        commute_hours = [6, 7, 15, 16]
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


def show_p(p):
    # Very small p-values underflow to 0.0; never print "p=0".
    return "p<1e-300" if p < 1e-300 else f"p={p:.1e}"


def drift_test(col, before, after):
    """Return (test name, effect size, p-value) for one input."""
    if col == "temp_c":
        # Continuous input: two-sample Kolmogorov-Smirnov test.
        result = ks_2samp(before, after)
        return "KS", result.statistic, result.pvalue
    # Hours, counts and 0/1 flags take few distinct values, so
    # compare their value counts with a chi-square test instead.
    table = pd.crosstab(
        np.r_[np.zeros(len(before)), np.ones(len(after))],
        np.r_[before.to_numpy(), after.to_numpy()],
    )
    chi2, p, _, _ = chi2_contingency(table)
    n = table.to_numpy().sum()
    cramers_v = np.sqrt(chi2 / (n * (min(table.shape) - 1)))
    return "V", cramers_v, p


def main():
    # 1. Train on summer data, as a data scientist would in a
    #    notebook.
    summer = make_station_data(20_000, "summer", seed=1)
    train, test = train_test_split(
        summer, test_size=0.25, random_state=42
    )
    model = GradientBoostingClassifier(random_state=42)
    model.fit(train[FEATURES], train["runs_empty"])

    test_scores = model.predict_proba(test[FEATURES])[:, 1]
    summer_auc = roc_auc_score(test["runs_empty"], test_scores)
    print(f"Offline test AUC (summer holdout): {summer_auc:.3f}")

    # 2. Months later, winter arrives. Same model, same code.
    winter = make_station_data(5_000, "winter", seed=2)
    winter_scores = model.predict_proba(winter[FEATURES])[:, 1]
    winter_auc = roc_auc_score(winter["runs_empty"], winter_scores)
    print(f"Production AUC (winter traffic):   {winter_auc:.3f}")

    # Probabilities matter too: on average, the predicted rate
    # should match the rate that actually happens.
    for name, df in [("summer holdout", test),
                     ("winter traffic", winter)]:
        predicted = model.predict_proba(df[FEATURES])[:, 1].mean()
        actual = df["runs_empty"].mean()
        print(f"  {name:<15} average predicted {predicted:.1%},"
              f" actual {actual:.1%}")

    # 3. The check MLOps adds: compare live inputs to training
    #    inputs. No labels needed.
    print("\nInput drift check (alert if p < 0.01"
          " and effect >= 0.1):")
    for col in FEATURES:
        test_name, effect, p = drift_test(col, train[col],
                                          winter[col])
        flag = "DRIFT" if p < 0.01 and effect >= 0.1 else "ok"
        print(f"  {col:<15} {test_name}={effect:.3f}  "
              f"{show_p(p):<10} {flag}")


if __name__ == "__main__":
    main()
