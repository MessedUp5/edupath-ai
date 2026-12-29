import pandas as pd

from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.academic.config import INPUT_FEATURES


class AcademicFeatureEngineer(TransformerMixin, BaseEstimator):
    def __init__(self, engineer_features: bool = True):
        self.engineer_features = engineer_features

    def fit(self, X: pd.DataFrame, y=None):
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        missing_columns = [
            column for column in INPUT_FEATURES
            if column not in X.columns
        ]

        if missing_columns:
            raise ValueError(f"Missing features: {missing_columns}")

        df = X[INPUT_FEATURES].copy()

        if df.isna().any().any():
            raise ValueError("Input features contain missing values")

        enrolled = df["curricular_units_enrolled"]

        if (enrolled <= 0).any():
            raise ValueError("Enrolled units must be greater than zero")

        if not self.engineer_features:
            return df

        approved = df["curricular_units_approved"]
        evaluations = df["curricular_units_evaluations"]
        without_evaluations = df["curricular_units_without_evaluations"]

        df["first_sem_pass_rate"] = approved / enrolled
        df["unapproved_units"] = enrolled - approved
        df["evaluation_ratio"] = evaluations / enrolled
        df["without_evaluation_ratio"] = without_evaluations / enrolled

        return df


def build_preprocessor(
    engineer_features: bool = True,
    scale_features: bool = True,
) -> Pipeline:
    steps = [
        (
            "features",
            AcademicFeatureEngineer(engineer_features=engineer_features),
        )
    ]

    if scale_features:
        steps.append(
            ("scaler", StandardScaler().set_output(transform="pandas"))
        )

    return Pipeline(steps)


if __name__ == "__main__":
    from ml.academic.config import TRAIN_DATA_PATH
    from ml.academic.prepare_data import prepare_dataset

    X_train, _, _ = prepare_dataset(TRAIN_DATA_PATH)

    configurations = [
        ("Original features without scaling", False, False),
        ("Original features with scaling", False, True),
        ("Engineered features without scaling", True, False),
        ("Engineered features with scaling", True, True),
    ]

    for name, engineer, scale in configurations:
        preprocessor = build_preprocessor(
            engineer_features=engineer,
            scale_features=scale,
        )

        X_processed = preprocessor.fit_transform(X_train)

        print(f"\n{name}")
        print("Shape:", X_processed.shape)
        print("Missing values:", X_processed.isna().sum().sum())

        if scale:
            print("Maximum absolute mean:",
                  X_processed.mean().abs().max().round(6))

            print("Standard deviations:",
                  X_processed.std(ddof=0).round(6).unique())

    print("\nPreprocessing verification completed")