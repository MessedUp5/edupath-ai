import json
from time import perf_counter

import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import StratifiedKFold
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
from ml.academic.tune import validate_splits


def random_forest():
    return RandomForestRegressor(
        n_estimators=200,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features=1.0,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )


def run_experiments(X, y_risk, y_pass_rate, splits):
    # Experiment ID, regressor, engineer features, scale features
    experiments = [
        ("R01", DummyRegressor(strategy="mean"), False, False),
        ("R02", LinearRegression(), False, True),
        ("R03", LinearRegression(), True, True),
        ("R04", random_forest(), False, False),
        ("R05", random_forest(), True, False),
    ]
    summaries = []
    folds = {}
    evaluations = {}
    for name, regressor, engineer, scale in experiments:
        pipeline = Pipeline([
            ("preprocessor", build_preprocessor(
                engineer_features=engineer, scale_features=scale
            )),
            ("regressor", regressor),
        ])
        scores, evaluations[name] = evaluate_pipeline(
            pipeline, X, y_risk, y_pass_rate, splits
        )
        folds[name] = scores
        if not scores["number_of_features"].eq(9 if engineer else 5).all():
            raise ValueError(f"Unexpected feature count for {name}")
        metrics = scores.drop(columns=["number_of_features", "matrix_rank"], errors="ignore")
        params = regressor.get_params()
        summaries.append({
            "experiment": name,
            "regressor": type(regressor).__name__,
            "engineer_features": engineer,
            "scale_features": scale,
            "number_of_features": scores["number_of_features"].iloc[0],
            "strategy": params.get("strategy"),
            "fit_intercept": params.get("fit_intercept"),
            "n_estimators": params.get("n_estimators"),
            "max_depth": str(params["max_depth"]) if "max_depth" in params else "",
            "min_samples_split": params.get("min_samples_split"),
            "min_samples_leaf": params.get("min_samples_leaf"),
            "max_features": params.get("max_features"),
            "random_state": params.get("random_state"),
            "n_jobs": params.get("n_jobs"),
            **metrics.mean().add_suffix("_mean"),
            **metrics.std(ddof=0).add_suffix("_std"),
        })
    comparison = pd.DataFrame(summaries).sort_values("mae_mean")
    return comparison, pd.concat(folds, names=["experiment", "fold"]), evaluations


def save_results(comparison, folds, evaluations):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(RESULTS_DIR / "regression_comparison.csv", index=False)
    folds.to_csv(RESULTS_DIR / "regression_fold_metrics.csv")
    results = {
        "labels": RISK_LABELS,
        "risk_thresholds": {
            "high": f"[0, {HIGH_RISK_THRESHOLD})",
            "medium": f"[{HIGH_RISK_THRESHOLD}, {LOW_RISK_THRESHOLD})",
            "low": f"[{LOW_RISK_THRESHOLD}, 1]",
        },
        "primary_selection_metric": "Mean bounded validation MAE (lower is better)",
        "methodology": {
            "splitter": "StratifiedKFold on actual risk",
            "folds": CV_FOLDS,
            "shuffle": True,
            "random_state": RANDOM_STATE,
            "aggregation": "Pooled out-of-fold predictions. CSV means and population "
                           "standard deviations summarize individual folds.",
            "risk_conversion": "Clip predictions to [0, 1] before applying risk thresholds.",
        },
        "experiments": evaluations,
    }
    with (RESULTS_DIR / "regression_evaluation.json").open("w", encoding="utf-8") as output:
        json.dump(results, output, indent=2, allow_nan=False)


def display_results(comparison, evaluations):
    ranked = comparison.set_index("experiment")
    columns = ["mae_mean", "mae_std", "rmse_mean", "r2_mean", "train_mae_mean", "mae_gap_mean"]
    print("\nBounded regression scores ranked by mean validation MAE")
    print(ranked[columns].to_string(float_format="{:.5f}".format))

    columns = ["accuracy_mean", "macro_f1_mean", "high_risk_recall_mean", "medium_risk_f1_mean"]
    risk = ranked[columns].sort_index()
    csv_path = RESULTS_DIR / "tuned_classification_comparison.csv"
    json_path = RESULTS_DIR / "tuned_classification_evaluation.json"
    if csv_path.is_file() and json_path.is_file():
        tuned = pd.read_csv(csv_path, index_col="experiment", float_precision="round_trip")
        risk = pd.concat([tuned.loc[["E10", "E11"], columns], risk])
        historical = json.loads(json_path.read_text(encoding="utf-8"))
        evaluations = {**historical["experiments"], **evaluations}
        print("\nE10 and E11 are post-selection CV estimates and may be optimistic.")
    severe = [evaluations[name]["severe_misclassification"] for name in risk.index]
    risk["severe_count"] = [s["severe_misclassification_count"] for s in severe]
    risk["severe_rate"] = [s["severe_misclassification_rate"] for s in severe]
    print("\nRisk classification fold means and pooled out-of-fold severe errors")
    print(risk.to_string(float_format="{:.5f}".format))


def main():
    start = perf_counter()
    X, y_risk, y_pass_rate = prepare_dataset(TRAIN_DATA_PATH)
    if X.shape != (3391, 5) or X.columns.tolist() != INPUT_FEATURES:
        raise ValueError("Expected 3,391 eligible records and five first-semester features")
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    splits = list(cv.split(X, y_risk))
    validate_splits(splits, len(X))
    comparison, folds, evaluations = run_experiments(X, y_risk, y_pass_rate, splits)
    save_results(comparison, folds, evaluations)
    display_results(comparison, evaluations)
    print(f"Elapsed time: {perf_counter() - start:.1f} seconds")


if __name__ == "__main__":
    main()
