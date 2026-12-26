"""
Validate data.csv, split it, and only then fit scaling/encoding.

Run from any directory:
    python prepare_dataset.py

Outputs are written to data/processed/ and raw train/test CSV files are
left without preprocessing.
"""

from pathlib import Path
import json

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


DATA_DIR = Path(__file__).resolve().parent
DATA_FILE = DATA_DIR / "data.csv"
OUTPUT_DIR = DATA_DIR / "processed"
RANDOM_STATE = 42

TARGET = "Target"

FEATURE_COLUMNS = [
    "Marital status",
    "Application mode",
    "Application order",
    "Course",
    "Daytime/evening attendance",
    "Previous qualification",
    "Previous qualification (grade)",
    "Nacionality",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
    "Admission grade",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "Age at enrollment",
    "International",
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (credited)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)",
    "Unemployment rate",
    "Inflation rate",
    "GDP",
]

ALLOWED_CODES = {
    "Marital status": {1, 2, 3, 4, 5, 6},
    "Application mode": {1, 2, 5, 7, 10, 15, 16, 17, 18, 26, 27, 39, 42, 43, 44, 51, 53, 57},
    "Course": {33, 171, 8014, 9003, 9070, 9085, 9119, 9130, 9147, 9238, 9254, 9500, 9556, 9670, 9773, 9853, 9991},
    "Previous qualification": {1, 2, 3, 4, 5, 6, 9, 10, 12, 14, 15, 19, 38, 39, 40, 42, 43},
    "Nacionality": {1, 2, 6, 11, 13, 14, 17, 21, 22, 24, 25, 26, 32, 41, 62, 100, 101, 103, 105, 108, 109},
    "Mother's qualification": {1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 14, 18, 19, 22, 26, 27, 29, 30, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44},
    "Father's qualification": {1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 18, 19, 20, 22, 25, 26, 27, 29, 30, 31, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44},
    "Mother's occupation": {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 90, 99, 122, 123, 125, 131, 132, 134, 141, 143, 144, 151, 152, 153, 171, 173, 175, 191, 192, 193, 194},
    "Father's occupation": {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 90, 99, 101, 102, 103, 112, 114, 121, 122, 123, 124, 131, 132, 134, 135, 141, 143, 144, 151, 152, 153, 154, 161, 163, 171, 172, 174, 175, 181, 182, 183, 192, 193, 194, 195},
}

BINARY_COLUMNS = [
    "Daytime/evening attendance",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "International",
]

CATEGORICAL_COLUMNS = [
    "Marital status",
    "Application mode",
    "Course",
    "Daytime/evening attendance",
    "Previous qualification",
    "Nacionality",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "International",
]


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, sep=";", encoding="utf-8-sig")
    df.columns = [column.strip() for column in df.columns]
    return df


def validate_schema(df: pd.DataFrame) -> None:
    expected_columns = set(FEATURE_COLUMNS + [TARGET])
    actual_columns = set(df.columns)

    missing = sorted(expected_columns - actual_columns)
    unexpected = sorted(actual_columns - expected_columns)
    if missing or unexpected:
        raise ValueError(
            f"Dataset schema mismatch; missing columns: {missing}; "
            f"unexpected columns: {unexpected}"
        )

    if not set(CATEGORICAL_COLUMNS).issubset(FEATURE_COLUMNS):
        raise ValueError("Categorical-column classification contains unknown features")


def unusual_value_checks(df: pd.DataFrame) -> dict:
    report = {
        "missing_values": df.isna().sum()[lambda s: s > 0].to_dict(),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "negative_numeric_values": {},
        "negative_macro_values_expected": {},
        "invalid_binary_values": {},
        "invalid_categorical_codes": {},
        "out_of_range_grades": {},
        "cross_field_unusual_values": {},
    }

    numeric = df.select_dtypes(include="number").drop(
        columns=["Inflation rate", "GDP"], errors="ignore"
    )
    report["negative_numeric_values"] = {
        column: int((numeric[column] < 0).sum())
        for column in numeric.columns
        if (numeric[column] < 0).any()
    }
    report["negative_macro_values_expected"] = {
        column: int((df[column] < 0).sum())
        for column in ["Inflation rate", "GDP"]
        if (df[column] < 0).any()
    }

    for column in BINARY_COLUMNS:
        invalid = (~df[column].isin({0, 1})).sum()
        if invalid:
            report["invalid_binary_values"][column] = int(invalid)

    for column, allowed in ALLOWED_CODES.items():
        invalid = (~df[column].isin(allowed)).sum()
        if invalid:
            report["invalid_categorical_codes"][column] = int(invalid)

    for column in ["Previous qualification (grade)", "Admission grade"]:
        invalid = ((df[column] < 0) | (df[column] > 200)).sum()
        if invalid:
            report["out_of_range_grades"][column] = int(invalid)

    for semester in ["1st", "2nd"]:
        approved = f"Curricular units {semester} sem (approved)"
        enrolled = f"Curricular units {semester} sem (enrolled)"
        report["cross_field_unusual_values"][f"{approved} > {enrolled}"] = int(
            (df[approved] > df[enrolled]).sum()
        )

    report["unknown_target_values"] = sorted(
        set(df[TARGET].dropna()) - {"Dropout", "Enrolled", "Graduate"}
    )
    report["target_counts"] = df[TARGET].value_counts().to_dict()
    report["shape"] = list(df.shape)
    return report


def main() -> None:
    df = load_data()
    validate_schema(df)
    report = unusual_value_checks(df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "data_quality_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    X = df[FEATURE_COLUMNS]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    # These are intentionally raw: no scaling or encoding is applied here.
    train = X_train.copy()
    train[TARGET] = y_train
    test = X_test.copy()
    test[TARGET] = y_test
    train.to_csv(OUTPUT_DIR / "train.csv", sep=";", index=False)
    test.to_csv(OUTPUT_DIR / "test.csv", sep=";", index=False)

    numerical_columns = [column for column in X.columns if column not in CATEGORICAL_COLUMNS]

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "categorical",
                Pipeline([
                    ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ]),
                CATEGORICAL_COLUMNS,
            ),
            (
                "numerical",
                Pipeline([
                    ("scale", StandardScaler()),
                ]),
                numerical_columns,
            ),
        ]
    )

    # Fit is called only after train_test_split.
    X_train_processed = preprocessor.fit_transform(X_train)
    X_test_processed = preprocessor.transform(X_test)

    joblib.dump(preprocessor, OUTPUT_DIR / "preprocessor.joblib")
    joblib.dump(
        {
            "X_train": X_train_processed,
            "X_test": X_test_processed,
            "y_train": y_train,
            "y_test": y_test,
            "categorical_columns": CATEGORICAL_COLUMNS,
            "numerical_columns": numerical_columns,
        },
        OUTPUT_DIR / "processed_arrays.joblib",
    )

    print(json.dumps(report, indent=2))
    print(f"Train shape: {X_train.shape}; test shape: {X_test.shape}")
    print(f"Processed train shape: {X_train_processed.shape}")
    print(f"Outputs written to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
