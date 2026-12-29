import json
from time import perf_counter

import numpy as np
import pandas as pd
from joblib import parallel_config
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline

from ml.academic.config import (
    CV_FOLDS,
    HIGH_RISK_THRESHOLD,
    INPUT_FEATURES,
    LOW_RISK_THRESHOLD,
    RANDOM_STATE,
    RESULTS_DIR,
    RISK_LABELS,
    TRAIN_DATA_PATH,
)
from ml.academic.evaluate_regression import evaluate_pipeline
from ml.academic.prepare_data import prepare_dataset
from ml.academic.preprocessing import build_preprocessor
from ml.academic.train_regression import random_forest
from ml.academic.tune import ESTIMATE_NOTE, validate_splits


GRID = {
    "preprocessor__features__engineer_features": [False, True],
    "regressor__max_depth": [4, 8, 12],
    "regressor__min_samples_leaf": [5, 10, 20],
    "regressor__max_features": ["sqrt", 0.8, 1.0],
}


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("preprocessor", build_preprocessor(scale_features=False)),
        ("regressor", random_forest().set_params(n_jobs=1)),
    ])


def search_grid(X, y_pass_rate, splits):
    search = GridSearchCV(
        build_pipeline(), GRID, scoring="neg_mean_absolute_error", cv=splits,
        n_jobs=2, return_train_score=True, error_score="raise", refit=False, verbose=1,
    )
    with parallel_config(backend="loky", inner_max_num_threads=1):
        search.fit(X, y_pass_rate)
    return search


def grid_table(search):
    results = search.cv_results_
    table = pd.DataFrame(results["params"])
    table.columns = [key.split("__")[-1] for key in table.columns]
    table.insert(0, "rank", results["rank_test_score"])
    table["number_of_features"] = table["engineer_features"].map({False: 5, True: 9})
    forest = search.estimator.named_steps["regressor"]
    table["n_estimators"] = forest.n_estimators
    table["random_state"] = forest.random_state
    for source, label in [("train", "train"), ("test", "validation")]:
        table[f"{label}_mae_mean"] = -results[f"mean_{source}_score"]
        table[f"{label}_mae_std"] = results[f"std_{source}_score"]
        for i in range(search.n_splits_):
            table[f"fold_{i + 1}_{label}_mae"] = -results[f"split{i}_{source}_score"]
    table["mae_gap"] = table["validation_mae_mean"] - table["train_mae_mean"]
    return table.sort_values("rank", kind="stable")


def selected_parameters(search, selected, sample):
    # Without scaling the only transformer is the stateless feature engineer.
    features = selected.named_steps["preprocessor"].named_steps["features"]
    names = features.transform(sample).columns.tolist()
    regressor = selected.named_steps["regressor"]
    tuned = {
        key.removeprefix("regressor__"): value
        for key, value in search.best_params_.items() if key.startswith("regressor__")
    }
    return {
        "experiment": "R07",
        "algorithm": type(regressor).__name__,
        "selected_hyperparameters": tuned,
        "fixed_model_parameters": {
            key: value for key, value in regressor.get_params().items() if key not in tuned
        },
        "engineer_features": features.engineer_features,
        "scale_features": False,
        "number_of_features": len(names),
        "feature_names": names,
        "cv_folds": search.n_splits_,
        "random_state": RANDOM_STATE,
        "selection_metric": "mean_absolute_error",
        "best_mean_validation_mae": -float(search.best_score_),
        "evaluated_configurations": len(search.cv_results_["params"]),
    }


def save_results(grid, params, scores, evaluation):
    metrics = scores.drop(columns="number_of_features")
    summary = {
        "experiment": "R07",
        "regressor": params["algorithm"],
        "engineer_features": params["engineer_features"],
        "scale_features": params["scale_features"],
        "number_of_features": params["number_of_features"],
        **params["fixed_model_parameters"],
        **params["selected_hyperparameters"],
        **metrics.mean().add_suffix("_mean"),
        **metrics.std(ddof=0).add_suffix("_std"),
    }
    results = {
        "experiment": "R07",
        "labels": RISK_LABELS,
        "risk_thresholds": {
            "high": f"[0, {HIGH_RISK_THRESHOLD})",
            "medium": f"[{HIGH_RISK_THRESHOLD}, {LOW_RISK_THRESHOLD})",
            "low": f"[{LOW_RISK_THRESHOLD}, 1]",
        },
        "estimate": ESTIMATE_NOTE,
        "methodology": {
            "cv": "Shared shuffled StratifiedKFold on actual academic risk",
            "folds": CV_FOLDS,
            "random_state": RANDOM_STATE,
            "selection": "Lowest mean validation MAE",
            "aggregation": "Pooled out-of-fold predictions. CSV means and population "
                           "standard deviations summarize individual folds.",
            "risk_conversion": "Clip predicted pass rates to [0, 1] before applying thresholds.",
        },
        "experiments": {"R07": evaluation},
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    grid.to_csv(RESULTS_DIR / "regression_grid_search.csv", index=False)
    pd.DataFrame([summary]).to_csv(RESULTS_DIR / "tuned_regression_comparison.csv", index=False)
    folds = scores.reset_index()
    folds.insert(0, "experiment", "R07")
    folds.to_csv(RESULTS_DIR / "tuned_regression_fold_metrics.csv", index=False)
    for filename, data in [
        ("best_regression_parameters.json", params),
        ("tuned_regression_evaluation.json", results),
    ]:
        with (RESULTS_DIR / filename).open("w", encoding="utf-8") as output:
            json.dump(data, output, indent=2, allow_nan=False)
    return summary


def display_comparison(summary, evaluation):
    scores = {"R07": summary}
    pooled = {"R07": evaluation}
    for prefix, names in [
        ("regression", ["R02", "R04", "R05"]),
        ("collinearity", ["R06"]),
        ("tuned_classification", ["E10", "E11"]),
    ]:
        csv_path = RESULTS_DIR / f"{prefix}_comparison.csv"
        json_path = RESULTS_DIR / f"{prefix}_evaluation.json"
        if csv_path.is_file() and json_path.is_file():
            history = pd.read_csv(csv_path, index_col="experiment", float_precision="round_trip")
            results = json.loads(json_path.read_text(encoding="utf-8"))["experiments"]
            for name in names:
                scores[name] = history.loc[name].to_dict()
                pooled[name] = results[name]

    table = pd.DataFrame.from_dict(scores, orient="index")
    columns = ["mae_mean", "mae_std", "rmse_mean", "r2_mean", "train_mae_mean", "mae_gap_mean"]
    regression = table.loc[table.index.intersection(["R04", "R05", "R06", "R07"]), columns].sort_index()
    regression["outside"] = [
        pooled[name]["raw_prediction_diagnostics"]["out_of_range_count"] for name in regression.index
    ]
    for name in ["R05", "R06"]:
        if name in regression.index:
            regression.loc[f"R07-{name}"] = regression.loc["R07"] - regression.loc[name]
    print(f"\nR07 and tuned classifiers: {ESTIMATE_NOTE}")
    print("Regression fold means and pooled out-of-range counts")
    print(regression.to_string(float_format="{:.6f}".format, formatters={"outside": "{:.0f}".format}))

    columns = ["accuracy_mean", "macro_f1_mean", "high_risk_recall_mean", "medium_risk_f1_mean"]
    risk = table.drop(index="R04", errors="ignore")[columns].sort_index()
    severe = [pooled[name]["severe_misclassification"] for name in risk.index]
    risk["severe_count"] = [s["severe_misclassification_count"] for s in severe]
    risk["severe_rate"] = [s["severe_misclassification_rate"] for s in severe]
    print("\nRisk classification fold means and pooled severe errors")
    print(risk.to_string(float_format="{:.6f}".format))


def main():
    start = perf_counter()
    X, y_risk, y_pass_rate = prepare_dataset(TRAIN_DATA_PATH)
    if X.shape != (3391, 5) or X.columns.tolist() != INPUT_FEATURES:
        raise ValueError("Unexpected first-semester input data")
    if not X.index.equals(y_risk.index) or not X.index.equals(y_pass_rate.index):
        raise ValueError("Feature and target indices must match")
    if y_risk.value_counts().to_dict() != {"high": 743, "medium": 511, "low": 2137}:
        raise ValueError("Unexpected risk distribution")
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    splits = list(cv.split(X, y_risk))
    validate_splits(splits, len(X))

    print(f"R07 Random Forest regression grid search on {len(X)} records", flush=True)
    search = search_grid(X, y_pass_rate, splits)
    grid = grid_table(search)
    selected = clone(search.estimator).set_params(**search.best_params_)
    params = selected_parameters(search, selected, X.iloc[splits[0][0][:1]])
    print(f"Selected parameters: {search.best_params_}", flush=True)
    scores, evaluation = evaluate_pipeline(selected, X, y_risk, y_pass_rate, splits)
    if not scores["number_of_features"].eq(params["number_of_features"]).all():
        raise ValueError("Unexpected transformed feature count")
    if scores["out_of_range_count"].any():
        raise ValueError("Random Forest predicted a pass rate outside [0, 1]")
    np.testing.assert_allclose(scores["raw_mae"], scores["mae"], rtol=0, atol=1e-12)
    np.testing.assert_allclose(scores["mae"].mean(), -search.best_score_, rtol=0, atol=1e-12)
    summary = save_results(grid, params, scores, evaluation)
    display_comparison(summary, evaluation)
    print(f"Elapsed time: {perf_counter() - start:.2f} seconds")


if __name__ == "__main__":
    main()
