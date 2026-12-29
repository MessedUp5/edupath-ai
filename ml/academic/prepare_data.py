from pathlib import Path

import pandas as pd

from ml.academic.config import (
    CSV_SEPARATOR,
    FEATURE_MAPPING,
    HIGH_RISK_THRESHOLD,
    INPUT_FEATURES,
    LOW_RISK_THRESHOLD,
    PASS_RATE_TARGET,
    RISK_LABELS,
    RISK_TARGET,
    SECOND_SEM_APPROVED,
    SECOND_SEM_ENROLLED,
    TRAIN_DATA_PATH,
)


def load_dataset(file_path: Path) -> pd.DataFrame:
    if not file_path.is_file():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    df = pd.read_csv(file_path, sep=CSV_SEPARATOR)

    required_columns = [
        *FEATURE_MAPPING.keys(),
        SECOND_SEM_ENROLLED,
        SECOND_SEM_APPROVED,
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    return df[required_columns].copy()


def validate_dataset(df: pd.DataFrame) -> None:
    if df.empty:
        raise ValueError("Dataset is empty")

    if df.isna().any().any():
        raise ValueError("Dataset contains missing values")

    if not all(pd.api.types.is_numeric_dtype(df[col]) for col in df):
        raise ValueError("Dataset contains non-numeric values")

    if (df < 0).any().any():
        raise ValueError("Dataset contains negative values")

    if (
        df["Curricular units 1st sem (approved)"]
        > df["Curricular units 1st sem (enrolled)"]
    ).any():
        raise ValueError("Invalid first-semester approved units")

    if (df[SECOND_SEM_APPROVED] > df[SECOND_SEM_ENROLLED]).any():
        raise ValueError("Invalid second-semester approved units")


def pass_rate_to_risk(pass_rates: pd.Series) -> pd.Series:
    if pass_rates.isna().any() or not pass_rates.between(0, 1).all():
        raise ValueError("Pass rates must be finite values between 0 and 1")

    return pd.cut(
        pass_rates,
        bins=[
            0,
            HIGH_RISK_THRESHOLD,
            LOW_RISK_THRESHOLD,
            float("inf"),
        ],
        labels=RISK_LABELS,
        right=False,
    )


def create_targets(df: pd.DataFrame) -> pd.DataFrame:
    df = df.loc[df[SECOND_SEM_ENROLLED] > 0].copy()

    if df.empty:
        raise ValueError("No eligible academic records")

    df[PASS_RATE_TARGET] = (
        df[SECOND_SEM_APPROVED] / df[SECOND_SEM_ENROLLED]
    )
    df[RISK_TARGET] = pass_rate_to_risk(df[PASS_RATE_TARGET])

    return df


def prepare_dataset(
    file_path: Path,
) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    df = load_dataset(file_path)
    validate_dataset(df)

    df = create_targets(df)
    df = df.rename(columns=FEATURE_MAPPING)

    X = df[INPUT_FEATURES].copy()
    y_risk = df[RISK_TARGET].copy()
    y_pass_rate = df[PASS_RATE_TARGET].copy()

    return X, y_risk, y_pass_rate


if __name__ == "__main__":
    X_train, y_train_risk, y_train_pass_rate = prepare_dataset(
        TRAIN_DATA_PATH
    )

    print("Input features shape:", X_train.shape)
    print("Classification target shape:", y_train_risk.shape)
    print("Regression target shape:", y_train_pass_rate.shape)

    print("\nInput features:")
    print(X_train.columns.tolist())

    print("\nAcademic risk distribution:")
    print(y_train_risk.value_counts(sort=False))

    print("\nPass rate range:")
    print("Minimum:", y_train_pass_rate.min())
    print("Maximum:", y_train_pass_rate.max())

    print("\nMissing values:")
    print("Features:", X_train.isna().sum().sum())
    print("Classification target:", y_train_risk.isna().sum())
    print("Regression target:", y_train_pass_rate.isna().sum())

    print("\nDataset preparation successful")
