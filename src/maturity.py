"""Self-check: map yes/no answers to Google's (0-2) and
Microsoft's (0-4) MLOps maturity levels. Levels are cumulative:
each one needs everything the level below it needs."""
QUESTIONS = [  # in the order the levels need them
    ("app_ci", "Is application code built and tested by CI?"),
    ("versioned", "Are code, data and models versioned together?"),
    ("tracked", "Are experiments tracked with params and metrics?"),
    ("pipeline", "Does an automated pipeline retrain the model?"),
    ("validation",
     "Does the pipeline check data and model quality first?"),
    ("model_cd",
     "Are model releases automated, with gated promotion?"),
    ("monitoring",
     "Is production watched for drift and quality, with alerts?"),
    ("pipeline_cicd",
     "Does CI/CD test and deploy the training pipeline itself?"),
    ("auto_retrain",
     "Do monitoring signals retrain and promote automatically?"),
]

GOOGLE = [  # (level, name, what it adds to the level below)
    (1, "ML pipeline automation",
     ["versioned", "tracked", "pipeline", "validation"]),
    (2, "CI/CD pipeline automation",
     ["model_cd", "monitoring", "pipeline_cicd"]),
]
MICROSOFT = [
    (1, "DevOps but no MLOps", ["app_ci"]),
    (2, "Automated training",
     ["versioned", "tracked", "pipeline"]),
    (3, "Automated model deployment", ["validation", "model_cd"]),
    (4, "Full MLOps automated operations",
     ["monitoring", "pipeline_cicd", "auto_retrain"]),
]


def level(answers, ladder, start):
    reached = start
    for number, name, needs in ladder:
        if not all(answers[key] for key in needs):
            break  # a missing step stops the climb here
        reached = (number, name)
    return reached


def assess(answers):
    return (level(answers, GOOGLE, (0, "Manual process")),
            level(answers, MICROSOFT, (0, "No MLOps")))


if __name__ == "__main__":
    answers = {}
    for key, text in QUESTIONS:
        reply = input(f"{text} [y/n] ").strip().lower()
        answers[key] = reply.startswith("y")
    (g, g_name), (m, m_name) = assess(answers)
    print(f"\nGoogle scale (0-2):    level {g} - {g_name}")
    print(f"Microsoft scale (0-4): level {m} - {m_name}")
    gaps = [text for key, text in QUESTIONS if not answers[key]]
    if gaps:
        print("\nNext gaps, in the order the levels need them:")
        for text in gaps[:3]:
            print(f"  - {text}")
