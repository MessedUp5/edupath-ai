from math import isfinite

import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    root_mean_squared_error,
)
from sklearn.pipeline import Pipeline

from ml.academic.config import RISK_LABELS
from ml.academic.evaluate import severe_misclassification
from ml.academic.prepare_data import pass_rate_to_risk


def predict_rates(model, X):
    raw = pd.Series(model.predict(X), index=X.index)
    if not raw.map(isfinite).all():
        raise ValueError("Non-finite pass rate prediction")
    return raw


def regression_metrics(actual, predicted):
    return {
        "mae": mean_absolute_error(actual, predicted),
        "mse": mean_squared_error(actual, predicted),
        "rmse": root_mean_squared_error(actual, predicted),
        "r2": r2_score(actual, predicted),
    }


def prediction_diagnostics(raw):
    below = int((raw < 0).sum())
    above = int((raw > 1).sum())
    return {
        "below_zero_count": below,
        "above_one_count": above,
        "out_of_range_count": below + above,
        "out_of_range_rate": (below + above) / len(raw),
        "min_raw_prediction": raw.min(),
        "max_raw_prediction": raw.max(),
    }


def evaluate_predictions(actual, risk, raw):
    bounded = raw.clip(0, 1)
    predicted_risk = pass_rate_to_risk(bounded)
    matrix = confusion_matrix(risk, predicted_risk, labels=RISK_LABELS)
    if matrix.sum() != len(actual):
        raise ValueError("Risk confusion matrix does not cover all observations")
    return {
        "raw_regression": regression_metrics(actual, raw),
        "bounded_regression": regression_metrics(actual, bounded),
        "raw_prediction_diagnostics": prediction_diagnostics(raw),
        "confusion_matrix": matrix.tolist(),
        "classification_report": classification_report(
            risk, predicted_risk, labels=RISK_LABELS, output_dict=True, zero_division=0
        ),
        "severe_misclassification": severe_misclassification(matrix),
    }


def fold_metrics(validation, train):
    report = validation["classification_report"]
    severe = validation["severe_misclassification"]
    bounded = validation["bounded_regression"]
    return {
        **{f"raw_{key}": value for key, value in validation["raw_regression"].items()},
        **bounded,
        **validation["raw_prediction_diagnostics"],
        "train_mae": train["mae"],
        "train_rmse": train["rmse"],
        "train_r2": train["r2"],
        "mae_gap": bounded["mae"] - train["mae"],
        "rmse_gap": bounded["rmse"] - train["rmse"],
        "r2_gap": train["r2"] - bounded["r2"],
        "accuracy": report["accuracy"],
        "macro_precision": report["macro avg"]["precision"],
        "macro_recall": report["macro avg"]["recall"],
        "macro_f1": report["macro avg"]["f1-score"],
        "weighted_f1": report["weighted avg"]["f1-score"],
        "high_risk_recall": report["high"]["recall"],
        "high_risk_f1": report["high"]["f1-score"],
        "medium_risk_precision": report["medium"]["precision"],
        "medium_risk_recall": report["medium"]["recall"],
        "medium_risk_f1": report["medium"]["f1-score"],
        "low_risk_f1": report["low"]["f1-score"],
        **{key: value for key, value in severe.items() if key.endswith("_rate")},
    }


def evaluate_pipeline(
    pipeline: Pipeline, X: pd.DataFrame, y_risk: pd.Series, y_pass_rate: pd.Series, splits: list
) -> tuple[pd.DataFrame, dict]:
    if not X.index.equals(y_risk.index) or not X.index.equals(y_pass_rate.index):
        raise ValueError("Feature and target indices must match")

    scores = []
    oof = pd.Series(index=X.index, dtype=float)
    for fold, (train_idx, valid_idx) in enumerate(splits, start=1):
        model = clone(pipeline)
        X_train = X.iloc[train_idx]
        y_train = y_pass_rate.iloc[train_idx]
        model.fit(X_train, y_train)
        train = regression_metrics(y_train, predict_rates(model, X_train).clip(0, 1))
        raw = predict_rates(model, X.iloc[valid_idx])
        oof.iloc[valid_idx] = raw.to_numpy()
        validation = evaluate_predictions(
            y_pass_rate.iloc[valid_idx], y_risk.iloc[valid_idx], raw
        )
        regressor = model.named_steps["regressor"]
        row = {"fold": fold, "number_of_features": regressor.n_features_in_}
        if hasattr(regressor, "rank_"):
            row["matrix_rank"] = int(regressor.rank_)
        scores.append({**row, **fold_metrics(validation, train)})

    if oof.isna().any():
        raise ValueError("Missing out-of-fold predictions")
    evaluation = evaluate_predictions(y_pass_rate, y_risk, oof)
    folds = pd.DataFrame(scores).set_index("fold")
    if "matrix_rank" in folds:
        evaluation["linear_regression_rank"] = {
            "number_of_features": int(folds["number_of_features"].iloc[0]),
            "fold_ranks": folds["matrix_rank"].tolist(),
        }
    return folds, evaluation
