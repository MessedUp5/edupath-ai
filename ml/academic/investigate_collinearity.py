import json
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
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
from ml.academic.evaluate_regression import (
    evaluate_predictions,
    fold_metrics,
    predict_rates,
    regression_metrics,
)
from ml.academic.prepare_data import pass_rate_to_risk, prepare_dataset
from ml.academic.preprocessing import build_preprocessor
from ml.academic.tune import validate_splits


ALL_FEATURES = [
    *INPUT_FEATURES,
    "first_sem_pass_rate",
    "unapproved_units",
    "evaluation_ratio",
    "without_evaluation_ratio",
]
FEATURES = {
    "R02": INPUT_FEATURES,
    "R03": ALL_FEATURES,
    "R06": [column for column in ALL_FEATURES if column != "unapproved_units"],
}


def build_pipeline(experiment: str) -> Pipeline:
    columns = FEATURES[experiment]
    preprocessor = build_preprocessor(
        engineer_features=experiment != "R02", scale_features=True
    )
    if experiment == "R06":
        selector = ColumnTransformer(
            [("retained", "passthrough", columns)], verbose_feature_names_out=False
        ).set_output(transform="pandas")
        preprocessor.steps.insert(-1, ("select", selector))
    return Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", LinearRegression()),
    ])


def stability_diagnostics(model, X_train, experiment):
    preprocessor = model.named_steps["preprocessor"]
    regressor = model.named_steps["regressor"]
    transformed = preprocessor.transform(X_train)
    if (transformed.columns.tolist() != FEATURES[experiment]
            or regressor.feature_names_in_.tolist() != FEATURES[experiment]):
        raise ValueError(f"Unexpected feature names or order for {experiment}")

    matrix = transformed.to_numpy()
    centered = matrix - matrix.mean(axis=0)
    singular = np.linalg.svd(centered, compute_uv=False)
    tolerance = max(centered.shape) * np.finfo(centered.dtype).eps * singular[0]
    condition = float(singular[0]) / float(singular[-1]) if singular[-1] else np.inf
    diagnostics = {
        "number_of_features": centered.shape[1],
        "sklearn_rank": int(regressor.rank_),
        "numerical_rank": int((singular > tolerance).sum()),
        "rank_tolerance": tolerance,
        "smallest_singular_value": singular[-1],
        "largest_singular_value": singular[0],
        "condition_number": condition if np.isfinite(condition) else None,
        "condition_status": "finite" if np.isfinite(condition) else "infinite",
        "max_abs_coefficient": np.abs(regressor.coef_).max(),
    }
    if experiment == "R03":
        unscaled = preprocessor.named_steps["features"].transform(X_train)
        difference = unscaled["curricular_units_enrolled"] - unscaled["curricular_units_approved"]
        residual = (unscaled["unapproved_units"] - difference).abs().max()
        if residual != 0:
            raise ValueError("The expected unapproved_units identity did not hold")
        diagnostics["max_abs_dependency_residual"] = float(residual)
    return diagnostics


def investigate(experiment, X, y_risk, y_pass_rate, splits):
    pipeline = build_pipeline(experiment)
    oof = pd.Series(index=X.index, dtype=float)
    rows = []
    diagnostics = []
    for fold, (train_idx, valid_idx) in enumerate(splits, start=1):
        X_train, y_train = X.iloc[train_idx], y_pass_rate.iloc[train_idx]
        model = clone(pipeline).fit(X_train, y_train)
        stability = stability_diagnostics(model, X_train, experiment)
        diagnostics.append({"fold": fold, **stability})
        train = regression_metrics(y_train, predict_rates(model, X_train).clip(0, 1))
        raw = predict_rates(model, X.iloc[valid_idx])
        oof.iloc[valid_idx] = raw.to_numpy()
        validation = evaluate_predictions(
            y_pass_rate.iloc[valid_idx], y_risk.iloc[valid_idx], raw
        )
        rows.append({"fold": fold, **stability, **fold_metrics(validation, train)})

    if oof.isna().any():
        raise ValueError("Incomplete out-of-fold predictions")
    evaluation = evaluate_predictions(y_pass_rate, y_risk, oof)
    evaluation["feature_names"] = FEATURES[experiment]
    evaluation["fold_diagnostics"] = diagnostics
    return pd.DataFrame(rows).set_index("fold"), evaluation, oof


def paired_comparison(predictions, comparison, evaluations):
    raw = predictions["R06"] - predictions["R03"]
    r03 = predictions["R03"].clip(0, 1)
    r06 = predictions["R06"].clip(0, 1)
    bounded = r06 - r03
    changed = pass_rate_to_risk(r06) != pass_rate_to_risk(r03)
    metrics = ["mae_mean", "rmse_mean", "r2_mean", "macro_f1_mean", "high_risk_recall_mean"]
    delta = comparison.loc["R06", metrics] - comparison.loc["R03", metrics]
    counts = {
        name: result["severe_misclassification"]["severe_misclassification_count"]
        for name, result in evaluations.items()
    }
    return {
        "mean_absolute_raw_difference": raw.abs().mean(),
        "max_absolute_raw_difference": raw.abs().max(),
        "mean_absolute_bounded_difference": bounded.abs().mean(),
        "max_absolute_bounded_difference": bounded.abs().max(),
        "changed_risk_count": int(changed.sum()),
        "changed_risk_percent": 100 * changed.mean(),
        "R06_minus_R03": {
            **delta.to_dict(),
            "severe_misclassification_count": counts["R06"] - counts["R03"],
        },
    }


def main():
    start = perf_counter()
    X, y_risk, y_pass_rate = prepare_dataset(TRAIN_DATA_PATH)
    if X.shape != (3391, 5) or X.columns.tolist() != INPUT_FEATURES:
        raise ValueError("Unexpected first-semester input data")
    if y_risk.value_counts().to_dict() != {"high": 743, "medium": 511, "low": 2137}:
        raise ValueError("Unexpected risk distribution")
    if not X.index.equals(y_risk.index) or not X.index.equals(y_pass_rate.index):
        raise ValueError("Feature and target indices must match")
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    splits = list(cv.split(X, y_risk))
    validate_splits(splits, len(X))

    folds, evaluations, predictions = {}, {}, {}
    summaries = []
    for name, features in FEATURES.items():
        scores, evaluations[name], predictions[name] = investigate(
            name, X, y_risk, y_pass_rate, splits
        )
        folds[name] = scores
        numeric = scores.drop(columns=["number_of_features", "condition_status"])
        summaries.append({
            "experiment": name,
            "regressor": "LinearRegression",
            "engineer_features": name != "R02",
            "exclude_unapproved_units": name == "R06",
            "scale_features": True,
            "number_of_features": len(features),
            "infinite_condition_folds": int((scores["condition_status"] == "infinite").sum()),
            **numeric.mean().add_suffix("_mean"),
            **numeric.std(ddof=0).add_suffix("_std"),
        })
    comparison = pd.DataFrame(summaries).set_index("experiment").sort_values("mae_mean")
    paired = paired_comparison(predictions, comparison, evaluations)
    results = {
        "labels": RISK_LABELS,
        "risk_thresholds": {
            "high_below": HIGH_RISK_THRESHOLD,
            "low_at_or_above": LOW_RISK_THRESHOLD,
            "medium": "Between thresholds, inclusive at the lower boundary only",
        },
        "methodology": {
            "cv": "Shared shuffled StratifiedKFold on actual risk",
            "folds": CV_FOLDS,
            "random_state": RANDOM_STATE,
            "primary_metric": "Mean validation MAE after clipping predictions to [0, 1]",
            "aggregation": "CSV fold means and population SD. JSON pooled out-of-fold scores.",
            "rank": "Count singular values of centered standardized training X above "
                    "max(X.shape) * machine epsilon * largest singular value.",
            "condition": "Largest / smallest singular value. Infinite values are null "
                         "with status infinite. CSV summaries use finite values only.",
            "dependency": "R03 unscaled unapproved_units equals enrolled minus approved.",
        },
        "experiments": evaluations,
        "paired_comparison": paired,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    comparison.to_csv(RESULTS_DIR / "collinearity_comparison.csv")
    pd.concat(folds, names=["experiment", "fold"]).to_csv(
        RESULTS_DIR / "collinearity_fold_metrics.csv"
    )
    with (RESULTS_DIR / "collinearity_evaluation.json").open("w", encoding="utf-8") as output:
        json.dump(results, output, indent=2, allow_nan=False)

    columns = [
        "mae_mean", "macro_f1_mean", "sklearn_rank_mean", "numerical_rank_mean",
        "condition_number_mean", "max_abs_coefficient_mean",
    ]
    print(comparison[columns].to_string())
    print(json.dumps(paired, indent=2))
    print(f"Elapsed time: {perf_counter() - start:.2f} seconds")


if __name__ == "__main__":
    main()
