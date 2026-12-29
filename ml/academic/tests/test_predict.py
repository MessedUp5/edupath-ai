import json
import unittest
from copy import deepcopy
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline

from ml.academic.config import (
    HIGH_RISK_THRESHOLD,
    INPUT_FEATURES,
    LOW_RISK_THRESHOLD,
    RISK_LABELS,
)
from ml.academic.predict import (
    build_selected_pipeline,
    format_prediction,
    load_model_selection,
    predict_academic,
    validate_features,
)


FEATURES = {
    "curricular_units_enrolled": 6,
    "curricular_units_approved": 4,
    "curricular_units_evaluations": 8,
    "curricular_units_grade": 12.5,
    "curricular_units_without_evaluations": 1,
}
INVALID_NUMBERS = (
    None, pd.NA, np.nan, np.inf, -np.inf, True, False, np.bool_(True),
    np.bool_(False), "6", "invalid", [1], {"value": 1}, 1j, np.array(1),
    np.timedelta64(1, "D"), 10**400,
)


class FrozenPipelineTests(unittest.TestCase):
    def test_selection(self):
        record = load_model_selection()
        self.assertEqual(record["selected_experiment"], "R07")
        self.assertEqual(record["algorithm"], "RandomForestRegressor")
        self.assertEqual(record["model_type"], "academic")
        self.assertEqual(record["raw_input_features"], INPUT_FEATURES)
        self.assertEqual(record["risk_labels"], RISK_LABELS)
        self.assertEqual(record["risk_thresholds"], {
            "high_below": HIGH_RISK_THRESHOLD,
            "low_at_or_above": LOW_RISK_THRESHOLD,
        })

    def test_unfitted_forest_parameters(self):
        record = load_model_selection()
        with patch.object(Pipeline, "fit") as fit:
            pipeline = build_selected_pipeline()
            fit.assert_not_called()
        self.assertIsInstance(pipeline, Pipeline)
        forest = pipeline.named_steps["regressor"]
        self.assertIsInstance(forest, RandomForestRegressor)
        self.assertFalse(hasattr(forest, "estimators_"))
        self.assertFalse(hasattr(forest, "n_features_in_"))
        self.assertEqual(forest.get_params(), {
            **record["fixed_model_parameters"], **record["selected_hyperparameters"],
        })
        self.assertEqual(forest.max_depth, 12)
        self.assertEqual(forest.min_samples_leaf, 20)
        self.assertEqual(forest.max_features, 0.8)
        self.assertEqual(forest.n_estimators, 200)
        self.assertEqual(forest.min_samples_split, 2)
        self.assertEqual(forest.random_state, 42)
        self.assertEqual(forest.n_jobs, 1)
        self.assertTrue(forest.bootstrap)
        self.assertEqual(forest.criterion, "squared_error")

    def test_stateless_feature_order(self):
        preprocessor = build_selected_pipeline().named_steps["preprocessor"]
        self.assertEqual(list(preprocessor.named_steps), ["features"])
        transformer = preprocessor.named_steps["features"]
        self.assertTrue(transformer.engineer_features)
        transformed = transformer.transform(validate_features(FEATURES))
        expected = [
            *INPUT_FEATURES, "first_sem_pass_rate", "unapproved_units",
            "evaluation_ratio", "without_evaluation_ratio",
        ]
        self.assertEqual(transformed.columns.tolist(), expected)
        self.assertEqual(load_model_selection()["transformed_features"], expected)

    def test_incompatible_selection(self):
        record = load_model_selection()
        cases = {
            "selected_experiment": "R05",
            "algorithm": "LinearRegression",
            "model_type": "dropout",
            "raw_input_features": sorted(INPUT_FEATURES),
            "transformed_features": record["transformed_features"][::-1],
            "engineer_features": False,
            "scale_features": True,
            "risk_labels": RISK_LABELS[::-1],
            "risk_thresholds": {"high_below": 0.3, "low_at_or_above": 0.7},
            "prediction_output_policy.reported_pass_rate_decimal_places": 2,
            "prediction_output_policy.derive_risk_from_reported_pass_rate": False,
            "selected_hyperparameters.max_depth": 8,
            "fixed_model_parameters.n_estimators": 100,
            "fixed_model_parameters.n_jobs": True,
            "fixed_model_parameters.max_depth": 12,
            "fixed_model_parameters.unknown": 1,
        }
        for path, value in cases.items():
            with self.subTest(path=path):
                invalid = deepcopy(record)
                section, _, key = path.rpartition(".")
                target = invalid[section] if section else invalid
                target[key] = value
                with patch("ml.academic.predict.json.load", return_value=invalid):
                    with self.assertRaises(ValueError):
                        load_model_selection()

    def test_missing_parameters(self):
        record = load_model_selection()
        for section in ("selected_hyperparameters", "fixed_model_parameters"):
            for key in [None, *record[section]]:
                with self.subTest(section=section, key=key):
                    invalid = deepcopy(record)
                    if key is None:
                        del invalid[section]
                    else:
                        del invalid[section][key]
                    with patch("ml.academic.predict.json.load", return_value=invalid):
                        with self.assertRaisesRegex(ValueError, section):
                            load_model_selection()


class FeatureValidationTests(unittest.TestCase):
    def test_input_order_and_immutability(self):
        expected = pd.DataFrame([FEATURES], dtype=float)
        for keys in (list(FEATURES), sorted(FEATURES), INPUT_FEATURES[::-1]):
            with self.subTest(keys=keys):
                features = {key: FEATURES[key] for key in keys}
                before = list(features.items())
                row = validate_features(features)
                self.assertEqual(row.shape, (1, 5))
                self.assertEqual(row.columns.tolist(), INPUT_FEATURES)
                pd.testing.assert_frame_equal(row, expected)
                self.assertEqual(list(features.items()), before)

    def test_valid_numeric_values(self):
        examples = [
            {key: float(value) for key, value in FEATURES.items()},
            dict(zip(INPUT_FEATURES, [np.int64(6), np.uint32(4), np.float32(8),
                                      np.float64(12.5), np.int16(1)])),
            dict(zip(INPUT_FEATURES, [6, 0, 0, 0, 0])),
            {**FEATURES, "curricular_units_grade": 125.75},
        ]
        for features in examples:
            with self.subTest(features=features):
                row = validate_features(features)
                self.assertEqual(row.iloc[0].tolist(), list(features.values()))

    def assert_rejected(self, features, message):
        model = Mock()
        with self.assertRaisesRegex(ValueError, message):
            predict_academic(features, model)
        model.predict.assert_not_called()

    def test_invalid_containers_and_keys(self):
        for value in (None, [], "features", 42, pd.Series(FEATURES)):
            with self.subTest(value=value):
                self.assert_rejected(value, "dictionary")
        self.assert_rejected({}, "Missing")
        for key in INPUT_FEATURES:
            with self.subTest(missing=key):
                features = FEATURES.copy()
                del features[key]
                self.assert_rejected(features, key)
        for key in ("extra", "second_sem_pass_rate", "second_sem_approved", "academic_risk"):
            with self.subTest(extra=key):
                self.assert_rejected({**FEATURES, key: 1}, key)

    def test_invalid_values_in_every_field(self):
        for key in INPUT_FEATURES:
            for value in (*INVALID_NUMBERS, -1, 1e100):
                with self.subTest(key=key, value=value):
                    self.assert_rejected({**FEATURES, key: value}, key)

    def test_fractional_counts(self):
        for key in INPUT_FEATURES:
            if key != "curricular_units_grade":
                with self.subTest(key=key):
                    self.assert_rejected({**FEATURES, key: 3.5}, key)

    def test_enrolment_constraints(self):
        self.assert_rejected({**FEATURES, "curricular_units_enrolled": 0}, "enrolled")
        self.assert_rejected({**FEATURES, "curricular_units_approved": 7}, "approved")


class PredictionFormattingTests(unittest.TestCase):
    def test_boundaries_and_output_contract(self):
        cases = [
            (-0.10, 0.0, "high"),
            (0.00, 0.0, "high"),
            (0.25, 0.25, "high"),
            (0.39994, 0.3999, "high"),
            (0.39998, 0.4, "medium"),
            (0.40, 0.4, "medium"),
            (0.55, 0.55, "medium"),
            (0.69994, 0.6999, "medium"),
            (0.69998, 0.7, "low"),
            (0.70, 0.7, "low"),
            (0.85, 0.85, "low"),
            (1.00, 1.0, "low"),
            (1.20, 1.0, "low"),
        ]
        for raw, rate, risk in cases:
            with self.subTest(raw=raw):
                result = format_prediction(raw)
                self.assertEqual(result, {"predicted_pass_rate": rate, "risk_level": risk})
                self.assertIs(type(result["predicted_pass_rate"]), float)
                self.assertIs(type(result["risk_level"]), str)
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_invalid_predictions(self):
        for raw in (*INVALID_NUMBERS, np.array([0.5]), pd.Series([0.5])):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    format_prediction(raw)


class AcademicPredictionTests(unittest.TestCase):
    def test_single_prediction(self):
        for features in (FEATURES, dict(sorted(FEATURES.items()))):
            with self.subTest(keys=list(features)):
                model = Mock()
                model.predict.return_value = np.array([0.78236])
                result = predict_academic(features, model)
                self.assertEqual(result, {"predicted_pass_rate": 0.7824, "risk_level": "low"})
                model.predict.assert_called_once()
                row = model.predict.call_args.args[0]
                pd.testing.assert_frame_equal(row, pd.DataFrame([FEATURES], dtype=float))
                model.fit.assert_not_called()
                model.predict_proba.assert_not_called()

    def test_invalid_model(self):
        for model in (None, object(), Mock(predict=42)):
            with self.subTest(model=model):
                with self.assertRaisesRegex(ValueError, "predict"):
                    predict_academic(FEATURES, model)

    def test_invalid_model_output(self):
        outputs = [
            None, 0.5, "5", {}, np.array(0.5), np.array([]), np.array([0.1, 0.2]),
            np.array([[0.5]]), np.array([[[0.5]]]), np.array([np.nan]),
            np.array([np.inf]), np.array([-np.inf]), np.array([True]), ["0.5"],
        ]
        for output in outputs:
            with self.subTest(output=output):
                model = Mock()
                model.predict.return_value = output
                with self.assertRaises(ValueError):
                    predict_academic(FEATURES, model)

    def test_prediction_failure_propagates(self):
        model = Mock()
        model.predict.side_effect = RuntimeError("Inference failed")
        with self.assertRaisesRegex(RuntimeError, "Inference failed"):
            predict_academic(FEATURES, model)
        model.predict.assert_called_once()
        model.fit.assert_not_called()
