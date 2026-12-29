import json
import warnings

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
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


def random_forest(class_weight=None) -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features="sqrt",
        class_weight=class_weight,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )


def run_experiments(X, y, splits, experiments):
    summaries = []
    fold_scores = {}
    evaluations = {}
    importances = {}
    for name, classifier, engineer, scale in experiments:
        pipeline = Pipeline([
            ("preprocessor", build_preprocessor(
                engineer_features=engineer, scale_features=scale
            )),
            ("classifier", classifier),
        ])
        scores, evaluations[name], importance = evaluate_pipeline(pipeline, X, y, splits)
        if not importance.empty:
            if importance.isna().any().any() or not (
                (importance.sum(axis=1) - 1).abs() < 1e-9
            ).all():
                raise ValueError(f"Invalid feature importances for {name}")
            importances[name] = pd.DataFrame({
                "importance_mean": importance.mean(),
                "importance_std": importance.std(ddof=0),
            }).sort_values("importance_mean", ascending=False)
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
            "n_estimators": params.get("n_estimators"),
            "max_depth": str(params["max_depth"]) if "max_depth" in params else "",
            "min_samples_split": params.get("min_samples_split"),
            "min_samples_leaf": params.get("min_samples_leaf"),
            "max_features": params.get("max_features"),
            "n_jobs": params.get("n_jobs"),
            **scores.mean().add_suffix("_mean"),
            **scores.std(ddof=0).add_suffix("_std"),
        })

    comparison = pd.DataFrame(summaries).sort_values("macro_f1_mean", ascending=False)
    folds = pd.concat(fold_scores, names=["experiment", "fold"]).reset_index()
    return comparison, folds, evaluations, importances


def display_results(comparison, evaluations, importances):
    ranked = comparison.set_index("experiment")
    columns = {
        "accuracy_mean": "Accuracy",
        "high_risk_recall_mean": "High recall",
        "medium_risk_f1_mean": "Medium F1",
        "roc_auc_mean": "ROC-AUC",
        "train_macro_f1_mean": "Train F1",
        "macro_f1_mean": "Valid F1",
        "macro_f1_gap_mean": "F1 gap",
    }
    table = ranked[list(columns)].rename(columns=columns)
    print("\nFive-fold means ranked by validation macro F1 (gap = train - validation)")
    print(table.to_string(float_format="{:.4f}".format))

    best_logistic = ranked[ranked.classifier == "LogisticRegression"].index[0]
    best_forest = ranked[ranked.classifier == "RandomForestClassifier"].index[0]
    best_overall = ranked.index[0]
    print(f"\nBest Logistic Regression: {best_logistic}")
    print(f"Best Random Forest: {best_forest}")
    print(f"Best overall: {best_overall}")

    severe = pd.DataFrame(
        [evaluations[name]["severe_misclassification"] for name in ranked.index],
        index=ranked.index,
    ).rename(columns={
        "high_as_low_count": "High->Low",
        "low_as_high_count": "Low->High",
        "severe_misclassification_count": "Total",
        "high_as_low_rate": "High->Low %",
        "low_as_high_rate": "Low->High %",
        "severe_misclassification_rate": "Severe %",
    })
    print("\nPooled out-of-fold severe misclassifications")
    print(severe.to_string(float_format="{:.2%}".format))

    result = evaluations[best_forest]
    print(f"\n{best_forest} out-of-fold confusion matrix (rows actual, columns predicted)")
    print(pd.DataFrame(result["confusion_matrix"], index=RISK_LABELS, columns=RISK_LABELS))
    report = result["classification_report"]
    rows = [*RISK_LABELS, "macro avg", "weighted avg"]
    print(f"\n{best_forest} out-of-fold classification report")
    print(pd.DataFrame([report[key] for key in rows], index=rows).round(4))
    print(f"Accuracy: {report['accuracy']:.4f}")
    print(f"\n{best_forest} impurity-based feature importances (not causal effects)")
    print(importances[best_forest].to_string(float_format="{:.5f}".format))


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
        ("E06", random_forest(), False, False),
        ("E07", random_forest("balanced"), False, False),
        ("E08", random_forest(), True, False),
        ("E09", random_forest("balanced"), True, False),
    ]
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        comparison, folds, evaluations, importances = run_experiments(
            X, y_risk, splits, experiments
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(RESULTS_DIR / "classification_comparison.csv", index=False)
    folds.to_csv(RESULTS_DIR / "classification_fold_metrics.csv", index=False)
    pd.concat(importances, names=["experiment", "feature"]).to_csv(
        RESULTS_DIR / "random_forest_feature_importance.csv"
    )
    with (RESULTS_DIR / "classification_evaluation.json").open(
        "w", encoding="utf-8"
    ) as output:
        json.dump({"labels": RISK_LABELS, "experiments": evaluations}, output, indent=2)

    display_results(comparison, evaluations, importances)


if __name__ == "__main__":
    main()
