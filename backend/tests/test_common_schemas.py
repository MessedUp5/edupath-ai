import pytest
from pydantic import ValidationError

from app.schemas.common import (
    ErrorResponse,
    PaginatedResponse,
    PaginationMeta,
    PaginationParams,
)


def test_default_pagination() -> None:
    params = PaginationParams()

    assert params.page == 1
    assert params.page_size == 20
    assert params.offset == 0


def test_pagination_offset() -> None:
    params = PaginationParams(page=3, page_size=20)

    assert params.offset == 40


@pytest.mark.parametrize(
    "values",
    [
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
    ],
)
def test_invalid_pagination(values: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        PaginationParams(**values)


def test_pagination_metadata() -> None:
    params = PaginationParams(page=1, page_size=20)
    metadata = PaginationMeta.from_total(params, 95)

    assert metadata.total_items == 95
    assert metadata.total_pages == 5


def test_empty_pagination() -> None:
    params = PaginationParams()
    metadata = PaginationMeta.from_total(params, 0)

    assert metadata.total_items == 0
    assert metadata.total_pages == 0


def test_paginated_response() -> None:
    response = PaginatedResponse[str](
        items=["student-001", "student-002"],
        pagination=PaginationMeta.from_total(
            PaginationParams(),
            2,
        ),
    )

    assert len(response.items) == 2
    assert response.pagination.total_pages == 1


def test_error_response() -> None:
    response = ErrorResponse(
        code="STUDENT_NOT_FOUND",
        message="Student not found.",
    )

    assert response.code == "STUDENT_NOT_FOUND"
    assert response.details == []
