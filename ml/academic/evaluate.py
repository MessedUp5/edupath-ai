import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from ml.academic.config import RISK_LABELS


def fold_metrics(y_true, predictions, probabilities, classes) -> dict:
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, predictions, average="macro", zero_division=0
    )
    return {
        "accuracy": accuracy_score(y_true, predictions),
        "macro_precision": precision,
        "macro_recall": recall,
        "macro_f1": f1,
        "weighted_f1": f1_score(
            y_true, predictions, average="weighted", zero_division=0
        ),
        "high_risk_recall": recall_score(
            y_true, predictions, labels=["high"], average="macro", zero_division=0
        ),
        "roc_auc": roc_auc_score(
            y_true, probabilities, labels=classes, multi_class="ovr", average="macro"
        ),
    }


def evaluate_pipeline(
    pipeline: Pipeline, X: pd.DataFrame, y: pd.Series, splits: list
) -> tuple[pd.DataFrame, dict]:
    scores = []
    oof = pd.Series(index=y.index, dtype=object)
    for fold, (train_idx, valid_idx) in enumerate(splits, start=1):
        model = clone(pipeline)
        model.fit(X.iloc[train_idx], y.iloc[train_idx])
        X_valid = X.iloc[valid_idx]
        predictions = model.predict(X_valid)
        oof.iloc[valid_idx] = predictions
        metrics = fold_metrics(
            y.iloc[valid_idx], predictions, model.predict_proba(X_valid), model.classes_
        )
        scores.append({"fold": fold, **metrics})

    if oof.isna().any():
        raise ValueError("Missing out-of-fold predictions")

    evaluation = {
        "confusion_matrix": confusion_matrix(y, oof, labels=RISK_LABELS).tolist(),
        "classification_report": classification_report(
            y, oof, labels=RISK_LABELS, output_dict=True, zero_division=0
        ),
    }
    return pd.DataFrame(scores).set_index("fold"), evaluation
