import pandas as pd

from ml.academic.config import RESULTS_DIR


def verify_baseline():
    experiments = ["E01", "E02", "E03", "E04", "E05"]
    baseline = pd.read_csv(
        RESULTS_DIR / "logistic_regression_comparison.csv",
        index_col="experiment", float_precision="round_trip",
    ).loc[experiments].filter(regex="_(mean|std)$")
    current = pd.read_csv(
        RESULTS_DIR / "classification_comparison.csv",
        index_col="experiment", float_precision="round_trip",
    ).loc[experiments, baseline.columns]
    pd.testing.assert_frame_equal(
        current, baseline, check_exact=False, atol=1e-12, rtol=1e-12
    )
    print("E01-E05 validation means and standard deviations match the baseline.")


if __name__ == "__main__":
    verify_baseline()
