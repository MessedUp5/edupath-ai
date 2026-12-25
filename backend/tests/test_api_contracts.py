import json
import re
import textwrap
from pathlib import Path

import pytest
from pydantic import BaseModel

from app.schemas.academic_record import (
    AcademicRecordCreate,
    AcademicRecordResponse,
)
from app.schemas.clustering import ClusterDistributionResponse
from app.schemas.common import ErrorResponse
from app.schemas.dashboard import DashboardSummaryResponse
from app.schemas.prediction import (
    AcademicPredictionResponse,
    DropoutPredictionResponse,
    PredictionExplanationResponse,
    PredictionRequest,
)
from app.schemas.student import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
)
from scripts.export_api_schemas import SCHEMAS

DOCS_DIR = Path(__file__).resolve().parents[2] / "docs" / "api"

EXAMPLE_SCHEMAS = [
    StudentCreate,
    StudentResponse,
    StudentListResponse,
    StudentUpdate,
    AcademicRecordCreate,
    AcademicRecordResponse,
    PredictionRequest,
    AcademicPredictionResponse,
    PredictionRequest,
    DropoutPredictionResponse,
    PredictionExplanationResponse,
    DashboardSummaryResponse,
    ClusterDistributionResponse,
    ErrorResponse,
]


def load_documented_examples() -> list[str]:
    content = (DOCS_DIR / "examples.md").read_text(
        encoding="utf-8",
    )

    blocks = re.findall(
        r"(?m)(?:^ {4}[^\n]*(?:\n|$))+",
        content,
    )

    return [
        textwrap.dedent(block).strip()
        for block in blocks
        if textwrap.dedent(block).strip().startswith("{")
    ]


def test_documented_example_count() -> None:
    examples = load_documented_examples()

    assert len(examples) == len(EXAMPLE_SCHEMAS)


@pytest.mark.parametrize(
    ("index", "schema"),
    list(enumerate(EXAMPLE_SCHEMAS)),
    ids=[f"{index + 1}-{schema.__name__}" for index, schema in enumerate(EXAMPLE_SCHEMAS)],
)
def test_documented_example(
    index: int,
    schema: type[BaseModel],
) -> None:
    examples = load_documented_examples()

    payload = json.loads(examples[index])
    validated = schema.model_validate(payload)

    assert isinstance(validated, schema)


@pytest.mark.parametrize(
    "schema",
    SCHEMAS,
    ids=[schema.__name__ for schema in SCHEMAS],
)
def test_exported_schema_matches_source(
    schema: type[BaseModel],
) -> None:
    schema_path = DOCS_DIR / "schemas" / f"{schema.__name__}.json"

    exported = json.loads(
        schema_path.read_text(encoding="utf-8"),
    )

    assert exported == schema.model_json_schema()


def test_exported_schema_inventory() -> None:
    expected = {f"{schema.__name__}.json" for schema in SCHEMAS}

    actual = {path.name for path in (DOCS_DIR / "schemas").glob("*.json")}

    assert actual == expected
