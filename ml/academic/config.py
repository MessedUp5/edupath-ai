from pathlib import Path

# Project directories

ACADEMIC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ACADEMIC_DIR.parent.parent

DATA_DIR = PROJECT_ROOT / "data" / "processed"

TRAIN_DATA_PATH = DATA_DIR / "train.csv"
TEST_DATA_PATH = DATA_DIR / "test.csv"

MODELS_DIR = ACADEMIC_DIR / "models"
RESULTS_DIR = ACADEMIC_DIR / "results"


# Dataset configuration

CSV_SEPARATOR = ";"

RANDOM_STATE = 42
CV_FOLDS = 5


# Input feature mapping

FEATURE_MAPPING = {
    "Curricular units 1st sem (enrolled)":
        "curricular_units_enrolled",

    "Curricular units 1st sem (approved)":
        "curricular_units_approved",

    "Curricular units 1st sem (evaluations)":
        "curricular_units_evaluations",

    "Curricular units 1st sem (grade)":
        "curricular_units_grade",

    "Curricular units 1st sem (without evaluations)":
        "curricular_units_without_evaluations",
}

INPUT_FEATURES = list(FEATURE_MAPPING.values())


# Target construction columns

SECOND_SEM_ENROLLED = "Curricular units 2nd sem (enrolled)"
SECOND_SEM_APPROVED = "Curricular units 2nd sem (approved)"

PASS_RATE_TARGET = "second_sem_pass_rate"
RISK_TARGET = "academic_risk"

# Project-defined academic risk thresholds

HIGH_RISK_THRESHOLD = 0.40
LOW_RISK_THRESHOLD = 0.70

RISK_LABELS = ["high", "medium", "low"]