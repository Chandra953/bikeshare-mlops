"""Compare the model with simple baselines. It must beat them
to ship."""
import pandas as pd
import yaml
from sklearn.metrics import roc_auc_score

from data import make_station_data
from train import TARGET, split, train


def rule_of_thumb(df: pd.DataFrame) -> pd.Series:
    """What an experienced operator might do: a busy hour scores
    2, three or fewer bikes scores 1. Higher means riskier."""
    busy = (df["hour"].isin([7, 8, 9, 17, 18])
            & (df["is_weekend"] == 0))
    low_stock = df["bikes_at_start"] <= 3
    return (busy * 2 + low_stock).astype(float)


if __name__ == "__main__":
    with open("project.yaml") as f:
        required_gain = yaml.safe_load(f)["baseline"]["required_gain"]
    df = make_station_data(20_000, "summer", seed=1)
    _, test = split(df)
    model, metrics = train(df)
    y = test[TARGET]
    scores = {
        "always the same guess": roc_auc_score(y, [0.5] * len(y)),
        "rule of thumb": roc_auc_score(y, rule_of_thumb(test)),
        "trained model": metrics["test_auc"],
    }
    for name, auc in scores.items():
        print(f"{name:<22} AUC = {auc:.3f}")
    gain = scores["trained model"] - scores["rule of thumb"]
    print(f"\nModel beats the rule of thumb by {gain:.3f} AUC.")
    if gain >= required_gain:
        print("Ship it.")
    else:
        print("Not worth the complexity yet.")
