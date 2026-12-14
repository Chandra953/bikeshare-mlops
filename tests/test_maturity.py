from maturity import QUESTIONS, assess

KEYS = [key for key, _ in QUESTIONS]


def answers(*yes):
    return {key: key in yes for key in KEYS}


def test_nothing_scores_zero():
    expected = ((0, "Manual process"), (0, "No MLOps"))
    assert assess(answers()) == expected


def test_everything_scores_top():
    (g, _), (m, _) = assess(answers(*KEYS))
    assert (g, m) == (2, 4)


def test_top_signals_without_basics_do_not_count():
    # the review's case: CD, monitoring and auto-retrain, nothing else
    (g, _), (m, _) = assess(
        answers("model_cd", "monitoring", "auto_retrain"))
    assert (g, m) == (0, 0)


def test_versioning_tracking_and_ci_is_microsoft_1():
    (g, _), (m, _) = assess(answers("app_ci", "versioned", "tracked"))
    assert (g, m) == (0, 1)


def test_book_platform():
    built = [k for k in KEYS if k not in ("pipeline_cicd",
                                          "auto_retrain")]
    (g, _), (m, _) = assess(answers(*built))
    assert (g, m) == (1, 3)
