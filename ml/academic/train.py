import json
import warnings

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline

from ml.academic.config import (
    CV_FOLDS,
    RANDOM_STATE,
    RESULTS_DIR,
    RISK_LABELS,
    TRAIN_DATA_PATH,
)
from ml.academic.evaluate import evaluate_pipeline
from ml.academic.prepare_data import prepare_dataset
from ml.academic.preprocessing import build_preprocessor


def logistic_regression(class_weight=None) -> LogisticRegression:
    return LogisticRegression(
        solver="lbfgs", max_iter=2000, random_state=RANDOM_STATE,
        class_weight=class_weight,
    )


def run_experiments(X, y, splits, experiments):
    summaries = []
    fold_scores = {}
    evaluations = {}
    for name, classifier, engineer, scale in experiments:
        pipeline = Pipeline([
            ("preprocessor", build_preprocessor(
                engineer_features=engineer, scale_features=scale
            )),
            ("classifier", classifier),
        ])
        scores, evaluations[name] = evaluate_pipeline(pipeline, X, y, splits)
        fold_scores[name] = scores
        params = classifier.get_params()
        summaries.append({
            "experiment": name,
            "classifier": type(classifier).__name__,
            "engineer_features": engineer,
            "scale_features": scale,
            "strategy": params.get("strategy"),
            "class_weight": str(params.get("class_weight")),
            "solver": params.get("solver"),
            "max_iter": params.get("max_iter"),
            "random_state": params.get("random_state"),
            **scores.mean().add_suffix("_mean"),
            **scores.std(ddof=0).add_suffix("_std"),
        })

    comparison = pd.DataFrame(summaries).sort_values("macro_f1_mean", ascending=False)
    folds = pd.concat(fold_scores, names=["experiment", "fold"]).reset_index()
    return comparison, folds, evaluations


def display_results(comparison, evaluations):
    table = comparison.set_index("experiment").filter(regex="_mean$").copy()
    table.columns = table.columns.str.removesuffix("_mean")
    print("\nMean validation scores")
    print(table.to_string(float_format="{:.4f}".format))

    best = table.index[0]
    result = evaluations[best]
    print(f"\n{best} out-of-fold confusion matrix (rows actual, columns predicted)")
    print(pd.DataFrame(result["confusion_matrix"], index=RISK_LABELS, columns=RISK_LABELS))
    report = result["classification_report"]
    rows = [*RISK_LABELS, "macro avg", "weighted avg"]
    print(f"\n{best} out-of-fold classification report")
    print(pd.DataFrame([report[key] for key in rows], index=rows).round(4))
    print(f"Accuracy: {report['accuracy']:.4f}")


def main():
    X, y_risk, _ = prepare_dataset(TRAIN_DATA_PATH)
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    splits = list(cv.split(X, y_risk))
    print(f"Eligible training records: {len(X)} | Shared folds: {len(splits)}")

    # Experiment ID, classifier, engineer features, scale features
    experiments = [
        ("E01", DummyClassifier(strategy="most_frequent"), False, False),
        ("E02", logistic_regression(), False, True),
        ("E03", logistic_regression("balanced"), False, True),
        ("E04", logistic_regression(), True, True),
        ("E05", logistic_regression("balanced"), True, True),
    ]
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        comparison, folds, evaluations = run_experiments(X, y_risk, splits, experiments)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(RESULTS_DIR / "logistic_regression_comparison.csv", index=False)
    folds.to_csv(RESULTS_DIR / "logistic_regression_fold_metrics.csv", index=False)
    with (RESULTS_DIR / "logistic_regression_evaluation.json").open(
        "w", encoding="utf-8"
    ) as output:
        json.dump({"labels": RISK_LABELS, "experiments": evaluations}, output, indent=2)

    display_results(comparison, evaluations)


if __name__ == "__main__":
    main()
