"""Score the saved model on winter data (Chapter 3 lab)."""
import joblib
import pandas as pd
from sklearn.metrics import roc_auc_score

from train import FEATURES, TARGET

model = joblib.load("models/model.joblib")
winter = pd.read_csv("data/winter.csv")
scores = model.predict_proba(winter[FEATURES])[:, 1]
auc = roc_auc_score(winter[TARGET], scores)
print(f"Winter AUC: {auc:.3f}")
