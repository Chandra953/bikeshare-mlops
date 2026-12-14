"""Self-assessment: map yes/no answers to Google's (0-2) and Microsoft's (0-4) MLOps levels."""
QUESTIONS = [
    ("versioned", "Are code, data and models versioned together (lineage)?"),
    ("tracked", "Are experiments tracked automatically with parameters and metrics?"),
    ("app_ci", "Is application code built and tested automatically (CI)?"),
    ("pipeline", "Does an automated pipeline retrain the model (not a person running notebooks)?"),
    ("validation", "Does the pipeline validate data and model quality before registering a model?"),
    ("model_cd", "Are model releases automated with tests (CI/CD for models, gated promotion)?"),
    ("pipeline_cicd", "Are changes to the training pipeline itself built, tested and deployed by CI/CD?"),
    ("monitoring", "Is production monitored for drift and quality, with alerts?"),
    ("auto_retrain", "Do monitoring signals trigger retraining and policy-based promotion automatically?"),
]


def google_level(a):
    if a["pipeline"] and a["validation"] and a["pipeline_cicd"] and a["model_cd"]:
        return 2, "CI/CD pipeline automation"
    if a["pipeline"] and a["validation"]:
        return 1, "ML pipeline automation"
    return 0, "Manual process"


def microsoft_level(a):
    if a["model_cd"] and a["monitoring"] and a["auto_retrain"]:
        return 4, "Full MLOps automated operations"
    if a["model_cd"] and a["versioned"]:
        return 3, "Automated model deployment"
    if a["pipeline"] and a["tracked"] and a["versioned"]:
        return 2, "Automated training"
    if a["app_ci"]:
        return 1, "DevOps but no MLOps"
    return 0, "No MLOps"


def assess(answers):
    return google_level(answers), microsoft_level(answers)


if __name__ == "__main__":
    answers = {}
    for key, text in QUESTIONS:
        answers[key] = input(f"{text} [y/n] ").strip().lower().startswith("y")
    (g, g_name), (m, m_name) = assess(answers)
    print(f"\nGoogle scale (0-2):    level {g} - {g_name}")
    print(f"Microsoft scale (0-4): level {m} - {m_name}")
    gaps = [text for key, text in QUESTIONS if not answers[key]]
    if gaps:
        print("\nNext gaps to close, in order:")
        for text in gaps[:3]:
            print(f"  - {text}")
