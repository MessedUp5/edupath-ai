import hashlib
import json
import platform
import subprocess
from contextlib import ExitStack
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_is_fitted

from ml.academic.config import (
    HIGH_RISK_THRESHOLD,
    INPUT_FEATURES,
    LOW_RISK_THRESHOLD,
    MODELS_DIR,
    PROJECT_ROOT,
    RANDOM_STATE,
    RISK_LABELS,
    TRAIN_DATA_PATH,
)
from ml.academic.predict import (
    build_selected_pipeline,
    format_prediction,
    load_model_selection,
    predict_academic,
    validate_features,
)
from ml.academic.prepare_data import pass_rate_to_risk, prepare_dataset
from ml.academic.preprocessing import AcademicFeatureEngineer


MODEL_PATH = MODELS_DIR / "academic_model.joblib"
METADATA_PATH = MODELS_DIR / "academic_model_metadata.json"
PROFILES = {
    "A": dict(zip(INPUT_FEATURES, [6, 1, 7, 5.0, 2], strict=True)),
    "B": dict(zip(INPUT_FEATURES, [6, 4, 8, 12.5, 1], strict=True)),
    "C": dict(zip(INPUT_FEATURES, [6, 6, 8, 16.0, 0], strict=True)),
}


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def git_revision(*args: str) -> str | None:
    """Collect optional provenance when running in a Git checkout."""
    try:
        return subprocess.check_output(
            ["git", *args], cwd=PROJECT_ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def validate_training_data(X: pd.DataFrame, risk: pd.Series, rates: pd.Series) -> dict:
    """Check the frozen cohort and validate every row against the inference rules."""
    if X.shape != (3391, 5) or X.columns.tolist() != INPUT_FEATURES:
        raise ValueError("Expected 3,391 rows with the five ordered first-semester inputs")
    if not X.index.equals(risk.index) or not X.index.equals(rates.index):
        raise ValueError("Feature and target indices differ")
    if not np.isfinite(X.to_numpy()).all() or not np.isfinite(rates).all() or risk.isna().any():
        raise ValueError("Missing or non-finite training values")
    if not pass_rate_to_risk(rates).equals(risk):
        raise ValueError("Training risk labels disagree with the pass rates")
    counts = risk.value_counts().reindex(RISK_LABELS).to_dict()
    if counts != {"high": 743, "medium": 511, "low": 2137}:
        raise ValueError(f"Unexpected risk distribution: {counts}")
    for position, record in enumerate(X.to_dict("records")):
        try:
            validate_features(record)
        except ValueError as exc:
            raise ValueError(f"Training row at position {position} fails validation: {exc}") from exc
    return counts


def verify_pipeline(model: Pipeline, selection: dict, X: pd.DataFrame) -> None:
    """Check the fitted steps, transformed columns and complete estimator settings."""
    if not isinstance(model, Pipeline) or list(model.named_steps) != ["preprocessor", "regressor"]:
        raise ValueError("Expected the complete academic regression pipeline")
    preprocessor = model.named_steps["preprocessor"]
    if list(preprocessor.named_steps) != ["features"]:
        raise ValueError("R07 requires only feature engineering before regression")
    features = preprocessor.named_steps["features"]
    if not isinstance(features, AcademicFeatureEngineer) or not features.engineer_features:
        raise ValueError("Missing academic feature engineering")
    forest = model.named_steps["regressor"]
    if not isinstance(forest, RandomForestRegressor):
        raise ValueError("Unexpected regressor")
    check_is_fitted(forest, "estimators_")
    params = {**selection["fixed_model_parameters"], **selection["selected_hyperparameters"]}
    if forest.get_params() != params or forest.random_state != RANDOM_STATE:
        raise ValueError("Fitted forest differs from the frozen parameters")
    if len(forest.estimators_) != 200:
        raise ValueError("Expected 200 fitted trees")
    transformed = preprocessor.transform(X)
    if (X.columns.tolist() != selection["raw_input_features"]
            or transformed.columns.tolist() != selection["transformed_features"]
            or forest.feature_names_in_.tolist() != transformed.columns.tolist()
            or forest.n_features_in_ != 9):
        raise ValueError("Pipeline feature names or dimensions differ from R07")


def verify_predictions(original: Pipeline, restored: Pipeline, X: pd.DataFrame) -> dict:
    """Compare inference behaviour without scoring predictions against targets."""
    before = original.predict(X)
    after = restored.predict(X)
    for values in (before, after):
        if values.shape != (len(X),) or not np.isfinite(values).all():
            raise ValueError("Unexpected prediction shape or non-finite prediction")
        if (values < 0).any() or (values > 1).any():
            raise ValueError("Raw prediction outside [0, 1]")
    exact = np.array_equal(before, after)
    difference = float(np.abs(before - after).max())
    print(f"Exact prediction equality: {exact} | Maximum absolute difference: {difference}")
    if not exact and not np.allclose(before, after, rtol=0, atol=1e-12):
        raise ValueError(f"Serialization changed predictions by up to {difference}")
    if any(format_prediction(a) != format_prediction(b) for a, b in zip(before, after)):
        raise ValueError("Reported rates or risk labels changed after serialization")
    return {
        "status": "passed",
        "predictions_compared": len(X),
        "raw_predictions_identical": exact,
        "max_absolute_difference": difference,
        "formatted_results_identical": True,
    }


def verify_profiles(original: Pipeline, restored: Pipeline) -> None:
    for name, profile in PROFILES.items():
        result = predict_academic(profile, restored)
        ordered = dict(sorted(profile.items()))
        if result != predict_academic(profile, original) or result != predict_academic(ordered, restored):
            raise ValueError(f"Profile {name} changed after reload or input reordering")
        if set(result) != {"predicted_pass_rate", "risk_level"}:
            raise ValueError("Unexpected academic output fields")
        rate = result["predicted_pass_rate"]
        risk = result["risk_level"]
        if type(rate) is not float or not 0 <= rate <= 1 or rate != round(rate, 4):
            raise ValueError("Invalid reported pass rate")
        if type(risk) is not str or risk != pass_rate_to_risk(pd.Series([rate])).iloc[0]:
            raise ValueError("Inconsistent reported risk")
        print(f"Synthetic profile {name}: {json.dumps(result, allow_nan=False)}")


def build_metadata(selection, model, artifact, training, verification):
    forest = model.named_steps["regressor"]
    policy = selection["prediction_output_policy"].copy()
    policy.pop("status")
    return {
        "schema_version": "1.0",
        **{key: selection[key] for key in (
            "model_name", "model_type", "model_version", "selected_experiment",
            "algorithm", "experimental_source_commit", "engineer_features",
            "scale_features", "fixed_model_parameters", "selected_hyperparameters",
        )},
        "training_status": "trained",
        "independent_test_status": "not_evaluated",
        **training,
        "artifact_filename": MODEL_PATH.name,
        "artifact_format": "joblib",
        "artifact_size_bytes": artifact.stat().st_size,
        "artifact_sha256": sha256(artifact),
        "fitted_tree_count": len(forest.estimators_),
        "transformed_features": forest.feature_names_in_.tolist(),
        "transformed_feature_count": forest.n_features_in_,
        "risk_thresholds": {
            "high_below": HIGH_RISK_THRESHOLD,
            "low_at_or_above": LOW_RISK_THRESHOLD,
        },
        "risk_labels": RISK_LABELS,
        "prediction_output_policy": policy,
        "versions": {
            "python": platform.python_version(),
            **{name: version(name) for name in ("scikit-learn", "pandas", "numpy", "joblib", "scipy")},
        },
        "serialization_verification": verification,
    }


def save_artifacts(pipeline, selection, X_train, training):
    """Stage both files beside their destinations so they inherit directory permissions."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    token = uuid4().hex
    artifact = MODELS_DIR / f".{MODEL_PATH.name}.{token}.tmp"
    metadata_file = MODELS_DIR / f".{METADATA_PATH.name}.{token}.tmp"

    with ExitStack() as cleanup:
        with artifact.open("xb") as output:
            cleanup.callback(artifact.unlink, missing_ok=True)
            joblib.dump(pipeline, output, compress=3)

        restored = joblib.load(artifact)
        verify_pipeline(restored, selection, X_train)
        verification = verify_predictions(pipeline, restored, X_train)
        verify_profiles(pipeline, restored)
        metadata = build_metadata(selection, restored, artifact, training, verification)
        with metadata_file.open("x", encoding="utf-8") as output:
            cleanup.callback(metadata_file.unlink, missing_ok=True)
            json.dump(metadata, output, indent=2, allow_nan=False)

        if json.loads(metadata_file.read_text(encoding="utf-8")) != metadata:
            raise ValueError("Serialized metadata differs from the generated metadata")
        if sha256(artifact) != metadata["artifact_sha256"]:
            raise ValueError("Temporary artifact checksum mismatch")
        artifact.replace(MODEL_PATH)
        metadata_file.replace(METADATA_PATH)

    if sha256(MODEL_PATH) != metadata["artifact_sha256"]:
        raise ValueError("Final artifact checksum mismatch")
    print(f"Saved {MODEL_PATH.name} ({MODEL_PATH.stat().st_size} bytes)")
    print(f"SHA-256: {metadata['artifact_sha256']}")


def main():
    selection = load_model_selection()
    if selection["model_version"] != "1.0.0":
        raise ValueError("Expected academic model version 1.0.0")
    pipeline = build_selected_pipeline()
    script = Path(__file__).resolve()
    training = {
        "repository_head_at_start": git_revision("rev-parse", "HEAD"),
        "model_selection_commit": git_revision("log", "-1", "--format=%H", "--", "ml/academic/model_selection.json"),
        "training_script": script.relative_to(PROJECT_ROOT).as_posix(),
        "training_script_sha256": sha256(script),
        "training_dataset": TRAIN_DATA_PATH.relative_to(PROJECT_ROOT).as_posix(),
    }
    X_train, y_risk, y_pass_rate = prepare_dataset(TRAIN_DATA_PATH)
    counts = validate_training_data(X_train, y_risk, y_pass_rate)
    print(f"Eligible records: {len(X_train)} | Risk distribution: {counts}", flush=True)
    training.update({
        "eligible_training_records": len(X_train),
        "risk_distribution": counts,
        "regression_target": y_pass_rate.name,
        "raw_input_features": X_train.columns.tolist(),
        "raw_input_feature_count": X_train.shape[1],
        "training_timestamp_utc": datetime.now(UTC).isoformat(),
    })
    start = perf_counter()
    pipeline.fit(X_train, y_pass_rate)
    training["fit_duration_seconds"] = perf_counter() - start
    print(f"Fit duration: {training['fit_duration_seconds']:.6f} seconds", flush=True)
    verify_pipeline(pipeline, selection, X_train)

    save_artifacts(pipeline, selection, X_train, training)


if __name__ == "__main__":
    main()
