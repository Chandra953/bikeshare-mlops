"""Model tests: quality gates and behavioral checks a model must pass to ship."""
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from baseline import rule_of_thumb
from data import make_station_data
from train import FEATURES, TARGET, train

MIN_AUC = 0.80        # from project.yaml
MIN_GAIN = 0.02       # required gain over the rule of thumb


def test_meets_minimum_auc(trained):
    _, metrics = trained
    assert metrics["test_auc"] >= MIN_AUC


def test_beats_baseline(summer_df, trained):
    model, _ = trained
    _, test = train_test_split(summer_df, test_size=0.25, random_state=42)
    model_auc = roc_auc_score(test[TARGET], model.predict_proba(test[FEATURES])[:, 1])
    rule_auc = roc_auc_score(test[TARGET], rule_of_thumb(test))
    assert model_auc - rule_auc >= MIN_GAIN


def test_predictions_are_probabilities(summer_df, trained):
    model, _ = trained
    p = model.predict_proba(summer_df[FEATURES])[:, 1]
    assert ((p >= 0) & (p <= 1)).all()


def test_more_bikes_means_lower_risk(trained):
    """Directional expectation: adding bikes should never raise the risk much."""
    model, _ = trained
    probe = make_station_data(500, "summer", seed=9)[FEATURES]
    full = probe.assign(bikes_at_start=15)
    empty = probe.assign(bikes_at_start=0)
    p_full = model.predict_proba(full)[:, 1]
    p_empty = model.predict_proba(empty)[:, 1]
    assert (p_full <= p_empty + 0.02).mean() > 0.98


def test_training_is_deterministic(summer_df):
    _, m1 = train(summer_df)
    _, m2 = train(summer_df)
    assert m1 == m2
