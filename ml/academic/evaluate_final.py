"""Independent evaluation of the frozen R07 pipeline."""

import json
from collections import Counter
from datetime import UTC, datetime
from math import isclose, sqrt

import joblib
import numpy as np
import pandas as pd

from ml.academic.config import (
    FEATURE_MAPPING, HIGH_RISK_THRESHOLD, INPUT_FEATURES, LOW_RISK_THRESHOLD,
    PASS_RATE_TARGET, PROJECT_ROOT, RESULTS_DIR, RISK_LABELS, RISK_TARGET,
    SECOND_SEM_ENROLLED, TEST_DATA_PATH,
)
from ml.academic.evaluate_regression import evaluate_predictions, predict_rates
from ml.academic.predict import (
    format_prediction, load_model_selection, predict_academic, validate_features,
)
from ml.academic.prepare_data import (
    create_targets, load_dataset, pass_rate_to_risk, validate_dataset,
)
from ml.academic.train_final import (
    METADATA_PATH, MODEL_PATH, PROFILES, sha256, verify_pipeline,
)


EXPECTED_SHA256 = "bed1beab941c2e6a26ee94530d76f08b8706b0a3118dc97bfa69f051b6fad352"
IDENTITY = {
    "model_name": "EduPath Academic Performance Predictor",
    "model_version": "1.0.0",
    "model_type": "academic",
    "selected_experiment": "R07",
    "algorithm": "RandomForestRegressor",
}
CV_METRICS = [
    "mae", "mse", "rmse", "r2", "accuracy", "macro_precision", "macro_recall",
    "macro_f1", "weighted_f1", "high_risk_recall", "medium_risk_f1",
    "severe_misclassification_rate",
]


def load_verified_model():
    selection = load_model_selection()
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    for key, value in IDENTITY.items():
        if metadata.get(key) != value or selection.get(key) != value:
            raise ValueError(f"Unexpected R07 identity field {key}")
    for key in (
        "raw_input_features", "transformed_features", "engineer_features",
        "scale_features", "selected_hyperparameters", "fixed_model_parameters",
        "risk_thresholds", "risk_labels",
    ):
        if metadata.get(key) != selection[key]:
            raise ValueError(f"Training metadata disagrees with selection for {key}")
    if metadata.get("training_status") != "trained":
        raise ValueError("Expected a trained model")
    if not (metadata.get("artifact_size_bytes") == MODEL_PATH.stat().st_size == 744438
            and metadata.get("artifact_sha256") == EXPECTED_SHA256 == sha256(MODEL_PATH)):
        raise ValueError("R07 artifact integrity check failed")

    model = joblib.load(MODEL_PATH)
    verify_pipeline(model, selection, validate_features(PROFILES["B"]))
    return model


def prepare_test_data(df):
    if len(df) != 885:
        raise ValueError(f"Expected 885 observations, received {len(df)}")
    first_zero = df.rename(columns=FEATURE_MAPPING)["curricular_units_enrolled"].eq(0)
    second_zero = df[SECOND_SEM_ENROLLED].eq(0)
    excluded = int(second_zero.sum())
    population = {
        "original": len(df),
        "excluded_zero_second_semester": excluded,
        "exclusion_rate": excluded / len(df),
        "exclusion_percentage": 100 * excluded / len(df),
        "zero_first_semester": int(first_zero.sum()),
        "zero_first_only": int((first_zero & ~second_zero).sum()),
        "zero_second_only": int((second_zero & ~first_zero).sum()),
    }
    inputs = df.rename(columns=FEATURE_MAPPING).loc[~second_zero, INPUT_FEATURES]
    errors = Counter()
    for row in inputs.to_dict("records"):
        try:
            validate_features(row)
        except ValueError as exc:
            errors[str(exc)] += 1
    if errors:
        raise ValueError(f"Incompatible eligible inputs: {dict(errors)}. Counts: {population}")

    validate_dataset(df)
    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Non-finite academic data")
    eligible = create_targets(df)
    risk, rates = eligible[RISK_TARGET], eligible[PASS_RATE_TARGET]
    if (len(inputs) + excluded != len(df) or not inputs.index.is_unique
            or not inputs.index.equals(rates.index) or not inputs.index.equals(risk.index)
            or not pass_rate_to_risk(rates).equals(risk)):
        raise ValueError("Eligibility, alignment or target consistency check failed")
    population.update({
        "eligible": len(inputs),
        "risk_distribution": risk.value_counts(sort=False).to_dict(),
        "min_pass_rate": rates.min(),
        "max_pass_rate": rates.max(),
        "missing_values": int(df.isna().sum().sum()),
        "non_finite_values": int((~np.isfinite(df.to_numpy())).sum()),
    })
    return inputs, risk, rates, population


def reported_predictions(model, inputs, raw):
    results = [format_prediction(value) for value in raw]
    for row, result in zip(inputs.to_dict("records"), results, strict=True):
        if predict_academic(row, model) != result:
            raise ValueError("Batch and individual inference disagree")
    reported = pd.DataFrame(results, index=inputs.index)
    rates = reported["predicted_pass_rate"]
    labels = pass_rate_to_risk(rates)
    if not raw.index.equals(inputs.index) or not (labels == reported["risk_level"]).all():
        raise ValueError("Prediction alignment or reported risk mismatch")
    return rates


def check_regression(scores):
    if (min(scores["mae"], scores["mse"], scores["rmse"]) < 0
            or not isclose(sqrt(scores["mse"]), scores["rmse"])):
        raise ValueError("Inconsistent regression errors")
    return {**scores, "mae_percentage_points": 100 * scores["mae"]}


def risk_summary(evaluation, counts):
    matrix = evaluation["confusion_matrix"]
    report = evaluation["classification_report"]
    severe = evaluation["severe_misclassification"]
    total = sum(counts.values())
    for label, row in zip(RISK_LABELS, matrix, strict=True):
        if sum(row) != counts[label] or report[label]["support"] != counts[label]:
            raise ValueError(f"Incorrect support for {label}")
    if not isclose(report["accuracy"], np.trace(matrix) / total):
        raise ValueError("Accuracy disagrees with confusion matrix")
    high, medium, low = matrix
    for name, count, denominator in (
        ("high_as_low", high[2], counts["high"]),
        ("low_as_high", low[0], counts["low"]),
        ("severe_misclassification", high[2] + low[0], total),
    ):
        if (severe[f"{name}_count"] != count
                or not isclose(severe[f"{name}_rate"], count / max(1, denominator))):
            raise ValueError(f"Incorrect {name} count or rate")
    return {
        "confusion_matrix": matrix,
        "classification_report": report,
        "severe_misclassification": severe,
        "high_correct": high[0],
        "high_as_medium": high[1],
        "high_as_low": high[2],
        "missed_high": high[1] + high[2],
        "medium_correct": medium[1],
    }


def metric_row(regression, classification):
    report = classification["classification_report"]
    scores = {"accuracy": report["accuracy"]}
    for group in [*RISK_LABELS, "macro avg", "weighted avg"]:
        prefix = group.removesuffix(" avg") if group.endswith(" avg") else f"{group}_risk"
        for key in ("precision", "recall", "f1-score"):
            scores[f"{prefix}_{key.removesuffix('-score')}"] = report[group][key]
    if not all(0 <= value <= 1 for value in scores.values()):
        raise ValueError("Invalid classification metric")
    return {**regression, **scores, **classification["severe_misclassification"]}


def evaluate(model, inputs, risk, actual, population):
    raw = predict_rates(model, inputs)
    bounded = raw.clip(0, 1)
    reported = reported_predictions(model, inputs, raw)
    original = evaluate_predictions(actual, risk, raw)
    formatted = evaluate_predictions(actual, risk, reported)
    counts = population["risk_distribution"]
    if sum(counts.values()) != len(inputs):
        raise ValueError("Risk distribution does not cover the eligible population")

    regression = {
        "raw": check_regression(original["raw_regression"]),
        "bounded_unrounded": check_regression(original["bounded_regression"]),
        "reported": check_regression(formatted["bounded_regression"]),
    }
    classification = {
        "bounded_unrounded": risk_summary(original, counts),
        "reported": risk_summary(formatted, counts),
    }
    before = metric_row(regression["bounded_unrounded"], classification["bounded_unrounded"])
    after = metric_row(regression["reported"], classification["reported"])
    difference = (reported - bounded).abs()
    changed = int((pass_rate_to_risk(bounded) != pass_rate_to_risk(reported)).sum())
    diagnostics = original["raw_prediction_diagnostics"]
    diagnostics["out_of_range_percentage"] = 100 * diagnostics["out_of_range_rate"]
    return {
        **IDENTITY,
        "artifact_sha256": EXPECTED_SHA256,
        "independent_test_status": "evaluated",
        "evaluation_timestamp_utc": datetime.now(UTC).isoformat(),
        "dataset": TEST_DATA_PATH.relative_to(PROJECT_ROOT).as_posix(),
        "population": population,
        "input_features": inputs.columns.tolist(),
        "risk_labels": RISK_LABELS,
        "risk_thresholds": {"high_below": HIGH_RISK_THRESHOLD, "low_at_or_above": LOW_RISK_THRESHOLD},
        "methodology": {
            "population": "Held-out records with positive second-semester enrolment.",
            "primary": "Clip to [0, 1], round to four decimals, then derive risk. Targets unchanged.",
            "individual_predictions_verified": len(inputs),
            "matrix": "Actual rows and predicted columns in risk label order.",
            "comparison": "Bounded unrounded test scores versus five-fold means, pooling CV severe errors.",
        },
        "limitations": [
            "R07 cross-validation reused tuning folds and may be optimistic.",
            "This split from one dataset cannot establish performance at other universities or in future cohorts.",
        ],
        "regression": regression,
        "classification": classification,
        "raw_prediction_diagnostics": diagnostics,
        "rounding": {
            "changed_rates": int((difference > 0).sum()),
            "mean_absolute_difference": difference.mean(),
            "max_absolute_difference": difference.max(),
            "changed_risk_count": changed,
            "changed_risk_percentage": 100 * changed / len(inputs),
            "threshold_crossings": {
                str(t): int(((bounded < t) != (reported < t)).sum())
                for t in (HIGH_RISK_THRESHOLD, LOW_RISK_THRESHOLD)
            },
            "reported_minus_unrounded": {
                key: after[key] - before[key]
                for key in (*CV_METRICS, "severe_misclassification_count")
            },
        },
    }


def compare_cv(unrounded, reported):
    means = pd.read_csv(
        RESULTS_DIR / "tuned_regression_comparison.csv", float_precision="round_trip",
        index_col="experiment",
    ).loc["R07"]
    history = json.loads((RESULTS_DIR / "tuned_regression_evaluation.json").read_text(encoding="utf-8"))
    severe = history["experiments"]["R07"]["severe_misclassification"]
    rows = []
    for metric in CV_METRICS:
        pooled = metric == "severe_misclassification_rate"
        cv = severe[metric] if pooled else means[f"{metric}_mean"]
        rows.append({
            "metric": metric,
            "preferred": "lower" if pooled or metric in ("mae", "mse", "rmse") else "higher",
            "cv_basis": "pooled out-of-fold" if pooled else "five-fold mean",
            "cv": cv,
            "test_unrounded": unrounded[metric],
            "test_reported": reported[metric],
            "unrounded_minus_cv": unrounded[metric] - cv,
            "reported_minus_cv": reported[metric] - cv,
            "reported_minus_unrounded": reported[metric] - unrounded[metric],
        })
    return pd.DataFrame(rows)


def result_tables(evidence):
    regression = evidence["regression"]
    classification = evidence["classification"]
    rows = {"raw": regression["raw"]}
    for name, result in classification.items():
        rows[name] = metric_row(regression[name], result)
    metrics = pd.DataFrame.from_dict(rows, orient="index").rename_axis("prediction")
    metrics.insert(0, "eligible", evidence["population"]["eligible"])

    primary = classification["reported"]
    matrix = pd.DataFrame(primary["confusion_matrix"], index=RISK_LABELS,
                          columns=[f"predicted_{label}" for label in RISK_LABELS])
    report = pd.DataFrame.from_dict({
        key: primary["classification_report"][key]
        for key in [*RISK_LABELS, "macro avg", "weighted avg"]
    }, orient="index")
    return {
        "final_test_metrics.csv": metrics.reset_index(),
        "final_test_confusion_matrix.csv": matrix.rename_axis("actual").reset_index(),
        "final_test_classification_report.csv": report.rename_axis("class").reset_index(),
        "cv_test_comparison.csv": compare_cv(rows["bounded_unrounded"], rows["reported"]),
    }


def save_results(evidence, tables):
    path = RESULTS_DIR / "final_test_evaluation.json"
    path.write_text(json.dumps(evidence, indent=2, allow_nan=False), encoding="utf-8")
    if json.loads(path.read_text(encoding="utf-8")) != evidence:
        raise ValueError("Saved evaluation differs from calculated results")
    for name, table in tables.items():
        path = RESULTS_DIR / name
        table.to_csv(path, index=False)
        saved = pd.read_csv(path, float_precision="round_trip")
        pd.testing.assert_frame_equal(saved, table, check_dtype=False, check_exact=True)


def main():
    model = load_verified_model()
    inputs, risk, actual, population = prepare_test_data(load_dataset(TEST_DATA_PATH))
    evidence = evaluate(model, inputs, risk, actual, population)
    tables = result_tables(evidence)
    save_results(evidence, tables)
    print("Verified independent R07 evaluation")
    print(population)
    print(tables["cv_test_comparison.csv"].to_string(index=False))
    print(tables["final_test_confusion_matrix.csv"].to_string(index=False))


if __name__ == "__main__":
    main()
