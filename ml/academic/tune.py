import json
from math import isclose
from time import perf_counter

import pandas as pd
from joblib import parallel_config
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline

from ml.academic.config import (
    CV_FOLDS,
    INPUT_FEATURES,
    RANDOM_STATE,
    RESULTS_DIR,
    RISK_LABELS,
    TRAIN_DATA_PATH,
)
from ml.academic.evaluate import evaluate_pipeline
from ml.academic.prepare_data import prepare_dataset
from ml.academic.preprocessing import build_preprocessor
from ml.academic.train import logistic_regression, random_forest


COMMON_GRID = {
    "preprocessor__features__engineer_features": [False, True],
    "classifier__class_weight": [None, "balanced"],
}
LOGISTIC_GRID = {
    **COMMON_GRID,
    "classifier__C": [0.01, 0.1, 1, 10, 100],
}
FOREST_GRID = {
    **COMMON_GRID,
    "classifier__max_depth": [4, 8, 12],
    "classifier__min_samples_leaf": [5, 10, 20],
    "classifier__max_features": ["sqrt", 0.8],
}
ESTIMATE_NOTE = (
    "Post-selection cross-validation estimates reuse the tuning folds "
    "and may be optimistic."
)


def validate_splits(splits, size):
    validation_rows = []
    for train, valid in splits:
        if not set(train).isdisjoint(valid):
            raise ValueError("Training and validation rows overlap")
        validation_rows.extend(valid)
    if len(splits) != CV_FOLDS or sorted(validation_rows) != list(range(size)):
        raise ValueError("Expected exactly one validation prediction per record")


def grid_table(results):
    table = pd.DataFrame(results["params"])
    table.columns = [key.split("__")[-1] for key in table.columns]
    table["class_weight"] = table["class_weight"].map(str)
    table.insert(0, "rank", results["rank_test_score"])
    for source, label in [("train", "train"), ("test", "validation")]:
        for stat in ("mean", "std"):
            table[f"{label}_macro_f1_{stat}"] = results[f"{stat}_{source}_score"]
        for i in range(CV_FOLDS):
            table[f"fold_{i + 1}_{label}_macro_f1"] = results[f"split{i}_{source}_score"]
    table["macro_f1_gap"] = table["train_macro_f1_mean"] - table["validation_macro_f1_mean"]
    return table.sort_values("rank", kind="stable")


def search_grid(classifier, scale, grid, X, y, splits):
    pipeline = Pipeline([
        ("preprocessor", build_preprocessor(scale_features=scale)),
        ("classifier", classifier),
    ])
    search = GridSearchCV(
        pipeline, grid, scoring="f1_macro", cv=splits, n_jobs=2,
        return_train_score=True, error_score="raise", refit=False, verbose=1,
    )
    with parallel_config(backend="loky", inner_max_num_threads=1):
        search.fit(X, y)
    return search


def selected_parameters(name, search, scale):
    classifier = search.estimator.named_steps["classifier"]
    selected = {key.split("__")[-1]: value for key, value in search.best_params_.items()}
    engineer = selected.pop("engineer_features")
    fixed = {
        key: value for key, value in classifier.get_params().items()
        if key not in selected
    }
    return {
        "experiment": name,
        "algorithm": type(classifier).__name__,
        "selected_hyperparameters": selected,
        "fixed_model_parameters": fixed,
        "scale_features": scale,
        "engineer_features": engineer,
        "number_of_features": len(INPUT_FEATURES) + (4 if engineer else 0),
        "cv_folds": search.n_splits_,
        "random_state": RANDOM_STATE,
        "selection_metric": search.scoring,
        "best_mean_validation_macro_f1": float(search.best_score_),
        "evaluated_configurations": len(search.cv_results_["params"]),
    }


def display_comparison(comparison, evaluations):
    columns = {
        "accuracy_mean": "Accuracy",
        "macro_f1_mean": "Valid F1",
        "macro_f1_std": "F1 std",
        "train_macro_f1_mean": "Train F1",
        "macro_f1_gap_mean": "F1 gap",
        "high_risk_recall_mean": "High recall",
        "medium_risk_f1_mean": "Medium F1",
        "roc_auc_mean": "ROC-AUC",
    }
    table = comparison.set_index("experiment")[list(columns)]
    baseline_csv = RESULTS_DIR / "classification_comparison.csv"
    baseline_json = RESULTS_DIR / "classification_evaluation.json"
    if baseline_csv.is_file() and baseline_json.is_file():
        baseline = pd.read_csv(baseline_csv, index_col="experiment", float_precision="round_trip")
        table = pd.concat([baseline.loc[["E05", "E08"], list(columns)], table])
        historical = json.loads(baseline_json.read_text(encoding="utf-8"))
        evaluations = {**historical["experiments"], **evaluations}

    table = table.rename(columns=columns)
    severe = [evaluations[name]["severe_misclassification"] for name in table.index]
    table["Severe"] = [s["severe_misclassification_count"] for s in severe]
    table["Severe rate"] = [s["severe_misclassification_rate"] for s in severe]
    print(f"\n{ESTIMATE_NOTE}")
    print("Fold means and pooled severe errors. Changes are tuned minus baseline.")
    for baseline, tuned in [("E05", "E10"), ("E08", "E11")]:
        if baseline in table.index:
            table.loc[f"{tuned}-{baseline}"] = table.loc[tuned] - table.loc[baseline]
    print(table.to_string(float_format="{:.5f}".format, formatters={"Severe": "{:.0f}".format}))


def main():
    start = perf_counter()
    X, y_risk, _ = prepare_dataset(TRAIN_DATA_PATH)
    if X.shape != (3391, 5) or X.columns.tolist() != INPUT_FEATURES:
        raise ValueError("Expected 3,391 eligible records and five first-semester features")
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    splits = list(cv.split(X, y_risk))
    validate_splits(splits, len(X))
    print(f"Training shape: {X.shape} | Shared folds: {len(splits)}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    experiments = [
        ("E10", "logistic_regression", logistic_regression(), True, LOGISTIC_GRID),
        ("E11", "random_forest", random_forest().set_params(n_jobs=1), False, FOREST_GRID),
    ]
    summaries = []
    parameters = {}
    folds = {}
    evaluations = {}
    for name, prefix, classifier, scale, grid in experiments:
        print(f"\n{name} grid search for {type(classifier).__name__}", flush=True)
        search = search_grid(classifier, scale, grid, X, y_risk, splits)
        grid_table(search.cv_results_).to_csv(
            RESULTS_DIR / f"{prefix}_grid_search.csv", index=False
        )
        params = selected_parameters(name, search, scale)
        parameters[name] = params
        print(f"{name} best macro F1: {search.best_score_:.6f} | {search.best_params_}", flush=True)
        selected = clone(search.estimator).set_params(**search.best_params_)
        scores, evaluations[name], _ = evaluate_pipeline(selected, X, y_risk, splits)
        if not isclose(scores["macro_f1"].mean(), search.best_score_, abs_tol=1e-12):
            raise ValueError(f"{name} evaluation and grid search macro F1 differ")
        folds[name] = scores
        summaries.append({
            "experiment": name,
            "classifier": params["algorithm"],
            "engineer_features": params["engineer_features"],
            "scale_features": scale,
            "number_of_features": params["number_of_features"],
            **params["fixed_model_parameters"],
            **params["selected_hyperparameters"],
            **scores.mean().add_suffix("_mean"),
            **scores.std(ddof=0).add_suffix("_std"),
        })

    comparison = pd.DataFrame(summaries).sort_values("macro_f1_mean", ascending=False)
    comparison.to_csv(RESULTS_DIR / "tuned_classification_comparison.csv", index=False)
    pd.concat(folds, names=["experiment", "fold"]).to_csv(
        RESULTS_DIR / "tuned_classification_fold_metrics.csv"
    )
    evaluation = {"labels": RISK_LABELS, "estimate": ESTIMATE_NOTE, "experiments": evaluations}
    for filename, data in [
        ("best_classification_parameters.json", parameters),
        ("tuned_classification_evaluation.json", evaluation),
    ]:
        with (RESULTS_DIR / filename).open("w", encoding="utf-8") as output:
            json.dump(data, output, indent=2, allow_nan=False, default=lambda value: value.item())

    display_comparison(comparison, evaluations)
    print(f"Elapsed time: {perf_counter() - start:.1f} seconds")


if __name__ == "__main__":
    main()
