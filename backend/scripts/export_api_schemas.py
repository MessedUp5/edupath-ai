import json
from pathlib import Path

from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordResponse,
    AcademicRecordUpdate,
)
from app.schemas.clustering import ClusterDistributionResponse
from app.schemas.common import ErrorResponse, PaginationParams
from app.schemas.dashboard import DashboardSummaryResponse
from app.schemas.prediction import (
    AcademicPredictionResponse,
    DropoutPredictionResponse,
    PredictionExplanationResponse,
    PredictionListResponse,
    PredictionRequest,
    PredictionResponse,
)
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
)

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "docs" / "api" / "schemas"

SCHEMAS = [
    PaginationParams,
    ErrorResponse,
    StudentCreate,
    StudentUpdate,
    StudentResponse,
    StudentListResponse,
    AcademicRecordCreate,
    AcademicRecordUpdate,
    AcademicRecordResponse,
    PredictionRequest,
    PredictionResponse,
    AcademicPredictionResponse,
    DropoutPredictionResponse,
    PredictionExplanationResponse,
    PredictionListResponse,
    ClusterDistributionResponse,
    DashboardSummaryResponse,
]


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for schema in SCHEMAS:
        destination = OUTPUT_DIR / f"{schema.__name__}.json"

        destination.write_text(
            json.dumps(
                schema.model_json_schema(),
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

        print(f"Exported {destination.name}")

    print(f"\nExported {len(SCHEMAS)} API schemas.")


if __name__ == "__main__":
    main()
