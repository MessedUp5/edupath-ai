import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from ml.academic.config import RISK_LABELS


def severe_misclassification(matrix) -> dict:
    """Measure high/low errors from a confusion matrix in RISK_LABELS order."""
    high = RISK_LABELS.index("high")
    low = RISK_LABELS.index("low")
    high_as_low = int(matrix[high, low])
    low_as_high = int(matrix[low, high])
    severe = high_as_low + low_as_high
    total = int(matrix.sum())
    actual_high = int(matrix[high].sum())
    actual_low = int(matrix[low].sum())
    return {
        "high_as_low_count": high_as_low,
        "low_as_high_count": low_as_high,
        "severe_misclassification_count": severe,
        "high_as_low_rate": high_as_low / actual_high if actual_high else 0.0,
        "low_as_high_rate": low_as_high / actual_low if actual_low else 0.0,
        "severe_misclassification_rate": severe / total if total else 0.0,
    }


def fold_metrics(y_true, predictions, probabilities, classes) -> dict:
    if probabilities.shape != (len(y_true), len(classes)) or set(classes) != set(RISK_LABELS):
        raise ValueError("Unexpected probability columns or risk classes")
    if not ((probabilities >= 0) & (probabilities <= 1)).all() or not (
        abs(probabilities.sum(axis=1) - 1) < 1e-9
    ).all():
        raise ValueError("Invalid class probabilities")

    report = classification_report(
        y_true, predictions, labels=RISK_LABELS, output_dict=True, zero_division=0
    )
    severe = severe_misclassification(confusion_matrix(y_true, predictions, labels=RISK_LABELS))
    return {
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
        "roc_auc": roc_auc_score(
            y_true, probabilities, labels=classes, multi_class="ovr", average="macro"
        ),
        **{key: value for key, value in severe.items() if key.endswith("_rate")},
    }


def evaluate_pipeline(
    pipeline: Pipeline, X: pd.DataFrame, y: pd.Series, splits: list
) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    scores = []
    importances = []
    oof = pd.Series(index=y.index, dtype=object)
    for fold, (train_idx, valid_idx) in enumerate(splits, start=1):
        if not set(train_idx).isdisjoint(valid_idx):
            raise ValueError(f"Training and validation overlap in fold {fold}")
        if len(set(valid_idx)) != len(valid_idx) or oof.iloc[valid_idx].notna().any():
            raise ValueError(f"Repeated validation rows in fold {fold}")

        model = clone(pipeline)
        X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
        model.fit(X_train, y_train)
        X_valid = X.iloc[valid_idx]
        predictions = model.predict(X_valid)
        oof.iloc[valid_idx] = predictions
        metrics = fold_metrics(
            y.iloc[valid_idx], predictions, model.predict_proba(X_valid), model.classes_
        )
        train_predictions = model.predict(X_train)
        metrics["train_accuracy"] = accuracy_score(y_train, train_predictions)
        metrics["train_macro_f1"] = f1_score(
            y_train, train_predictions, average="macro", zero_division=0
        )
        for metric in ("accuracy", "macro_f1"):
            metrics[f"{metric}_gap"] = metrics[f"train_{metric}"] - metrics[metric]
        scores.append({"fold": fold, **metrics})

        classifier = model.named_steps["classifier"]
        importance = getattr(classifier, "feature_importances_", None)
        if importance is not None:
            # The fitted classifier receives the preprocessor's DataFrame columns.
            importances.append(pd.Series(importance, index=classifier.feature_names_in_))

    if oof.isna().any():
        raise ValueError("Missing out-of-fold predictions")

    matrix = confusion_matrix(y, oof, labels=RISK_LABELS)
    if matrix.sum() != len(y):
        raise ValueError("Confusion matrix does not cover all records")
    evaluation = {
        "confusion_matrix": matrix.tolist(),
        "severe_misclassification": severe_misclassification(matrix),
        "classification_report": classification_report(
            y, oof, labels=RISK_LABELS, output_dict=True, zero_division=0
        ),
    }
    return pd.DataFrame(scores).set_index("fold"), evaluation, pd.DataFrame(importances)
