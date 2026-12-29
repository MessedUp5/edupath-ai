import json
from math import isfinite
from numbers import Real

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline

from ml.academic.config import (
    ACADEMIC_DIR,
    HIGH_RISK_THRESHOLD,
    INPUT_FEATURES,
    LOW_RISK_THRESHOLD,
    RISK_LABELS,
)
from ml.academic.prepare_data import pass_rate_to_risk
from ml.academic.tune_regression import build_pipeline


_PRECISION = 4
_TRANSFORMED_FEATURES = [
    *INPUT_FEATURES,
    "first_sem_pass_rate",
    "unapproved_units",
    "evaluation_ratio",
    "without_evaluation_ratio",
]


def _check_fields(record: dict, expected: dict, section: str) -> None:
    if not isinstance(record, dict):
        raise ValueError(f"Missing or invalid {section}")
    for key, value in expected.items():
        if key not in record or type(record[key]) is not type(value) or record[key] != value:
            raise ValueError(f"Missing or incompatible {section}.{key}")


def load_model_selection() -> dict:
    """Read the frozen R07 record and check its compatibility with inference."""
    with (ACADEMIC_DIR / "model_selection.json").open(encoding="utf-8") as source:
        selection = json.load(source)

    _check_fields(selection, {
        "selected_experiment": "R07",
        "algorithm": "RandomForestRegressor",
        "model_type": "academic",
        "raw_input_features": INPUT_FEATURES,
        "transformed_features": _TRANSFORMED_FEATURES,
        "engineer_features": True,
        "scale_features": False,
        "risk_labels": RISK_LABELS,
        "risk_thresholds": {
            "high_below": HIGH_RISK_THRESHOLD,
            "low_at_or_above": LOW_RISK_THRESHOLD,
        },
    }, "model_selection")
    _check_fields(selection.get("prediction_output_policy"), {
        "reject_non_finite_prediction": True,
        "clip_before_rounding": [0, 1],
        "reported_pass_rate_decimal_places": _PRECISION,
        "derive_risk_from_reported_pass_rate": True,
        "output_fields": ["predicted_pass_rate", "risk_level"],
    }, "prediction_output_policy")

    selected = selection.get("selected_hyperparameters")
    fixed = selection.get("fixed_model_parameters")
    if not isinstance(selected, dict) or not isinstance(fixed, dict):
        raise ValueError("Expected selected_hyperparameters and fixed_model_parameters")
    overlap = selected.keys() & fixed.keys()
    if overlap:
        raise ValueError(f"Conflicting regressor parameters: {sorted(overlap)}")

    expected_selected = {"max_depth": 12, "min_samples_leaf": 20, "max_features": 0.8}
    base = build_pipeline().named_steps["regressor"].get_params()
    expected_fixed = {key: value for key, value in base.items() if key not in expected_selected}
    _check_fields(selected, expected_selected, "selected_hyperparameters")
    _check_fields(fixed, expected_fixed, "fixed_model_parameters")
    if selected.keys() != expected_selected.keys() or fixed.keys() != expected_fixed.keys():
        raise ValueError("Unexpected regressor parameters in the R07 selection")
    return selection


def build_selected_pipeline() -> Pipeline:
    """Construct the unfitted academic pipeline using all frozen R07 settings."""
    selection = load_model_selection()
    pipeline = build_pipeline()
    params = {**selection["fixed_model_parameters"], **selection["selected_hyperparameters"]}
    pipeline.set_params(
        preprocessor__features__engineer_features=selection["engineer_features"],
        **{f"regressor__{name}": value for name, value in params.items()},
    )
    if list(pipeline.named_steps["preprocessor"].named_steps) != ["features"]:
        raise ValueError("R07 requires feature engineering without scaling")
    forest = pipeline.named_steps["regressor"]
    if not isinstance(forest, RandomForestRegressor) or forest.get_params() != params:
        raise ValueError("Configured regressor does not match the frozen R07 parameters")
    return pipeline


def _finite_float(value: object, field: str) -> float:
    if isinstance(value, (bool, np.bool_, np.timedelta64)) or not isinstance(value, Real):
        raise ValueError(f"{field} must be a real numeric scalar")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"{field} cannot be represented as a float") from exc
    if not isfinite(number):
        raise ValueError(f"{field} must be finite")
    return number


def validate_features(features: dict[str, object]) -> pd.DataFrame:
    """Validate one first-semester record and return raw inputs in training order."""
    if not isinstance(features, dict):
        raise ValueError("Academic features must be a dictionary")
    missing = [name for name in INPUT_FEATURES if name not in features]
    if missing:
        raise ValueError(f"Missing academic features: {missing}")
    unexpected = [name for name in features if name not in INPUT_FEATURES]
    if unexpected:
        raise ValueError(f"Unexpected academic features: {unexpected}")

    row = {}
    for name in INPUT_FEATURES:
        value = _finite_float(features[name], name)
        if value < 0:
            raise ValueError(f"{name} cannot be negative")
        # Scikit-learn forests convert prediction inputs to float32.
        if value > float(np.finfo(np.float32).max):
            raise ValueError(f"{name} exceeds the finite model input range")
        if name != "curricular_units_grade" and not value.is_integer():
            raise ValueError(f"{name} must be a whole number")
        row[name] = value

    enrolled = row["curricular_units_enrolled"]
    if enrolled <= 0:
        raise ValueError("curricular_units_enrolled must be greater than zero")
    if row["curricular_units_approved"] > enrolled:
        raise ValueError("curricular_units_approved cannot exceed curricular_units_enrolled")
    return pd.DataFrame([row], columns=INPUT_FEATURES)


def format_prediction(raw_prediction: Real) -> dict[str, float | str]:
    """Clip and round one pass rate before deriving its reported risk level."""
    value = _finite_float(raw_prediction, "Prediction")
    rate = round(min(1.0, max(0.0, value)), _PRECISION)
    risk = pass_rate_to_risk(pd.Series([rate])).iloc[0]
    return {"predicted_pass_rate": rate, "risk_level": str(risk)}


def predict_academic(features: dict[str, object], model: Pipeline) -> dict[str, float | str]:
    """Predict one academic result using a fitted pipeline supplied by the caller."""
    row = validate_features(features)
    predict = getattr(model, "predict", None)
    if not callable(predict):
        raise ValueError("A model with a callable predict method is required")
    predictions = predict(row)
    if not isinstance(predictions, (np.ndarray, list, tuple, pd.Series)):
        raise ValueError("Expected a one-dimensional sequence of predictions")
    if np.shape(predictions) != (1,):
        raise ValueError("Expected exactly one prediction with shape (1,)")
    value = predictions.iloc[0] if isinstance(predictions, pd.Series) else predictions[0]
    return format_prediction(value)
