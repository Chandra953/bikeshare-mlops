"""Model tests: the gates a model must pass to ship."""
import pytest
from sklearn.metrics import roc_auc_score

from baseline import rule_of_thumb
from data import make_station_data
from train import FEATURES, TARGET, split, train


def test_meets_minimum_auc(trained, charter):
    _, metrics = trained
    assert metrics["test_auc"] >= charter["ml_metric"]["minimum"]


def test_beats_baseline(summer_df, trained, charter):
    model, _ = trained
    _, test = split(summer_df)  # the rows train() held out
    scores = model.predict_proba(test[FEATURES])[:, 1]
    model_auc = roc_auc_score(test[TARGET], scores)
    rule_auc = roc_auc_score(test[TARGET], rule_of_thumb(test))
    gain = charter["baseline"]["required_gain"]
    assert model_auc - rule_auc >= gain


def test_predictions_are_probabilities(summer_df, trained):
    model, _ = trained
    p = model.predict_proba(summer_df[FEATURES])[:, 1]
    assert ((p >= 0) & (p <= 1)).all()


def test_more_bikes_means_lower_risk(trained):
    """More bikes should never raise the risk by much."""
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
    assert m1 == pytest.approx(m2)
