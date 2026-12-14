"""Compare the model against simple baselines. A model must beat them to ship."""
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from data import make_station_data
from train import TARGET, train


def rule_of_thumb(df: pd.DataFrame) -> pd.Series:
    """What an experienced operator might do: few bikes at a busy hour = risky."""
    busy = df["hour"].isin([7, 8, 9, 17, 18]) & (df["is_weekend"] == 0)
    return (busy * 2 + (df["bikes_at_start"] <= 3)).astype(float)


if __name__ == "__main__":
    df = make_station_data(20_000, "summer", seed=1)
    _, test = train_test_split(df, test_size=0.25, random_state=42)
    model, metrics = train(df)
    scores = {
        "always the same guess": roc_auc_score(test[TARGET], [0.5] * len(test)),
        "rule of thumb": roc_auc_score(test[TARGET], rule_of_thumb(test)),
        "trained model": metrics["test_auc"],
    }
    for name, auc in scores.items():
        print(f"{name:<22} AUC = {auc:.3f}")
    gain = scores["trained model"] - scores["rule of thumb"]
    print(f"\nModel beats the rule of thumb by {gain:.3f} AUC.")
    print("Ship it." if gain >= 0.02 else "Not worth the complexity yet.")
