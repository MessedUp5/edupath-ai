from app.core.config import get_settings
from app.main import create_app

EXPECTED_OPERATIONS = {
    ("GET", "/health"),
    ("GET", "/ready"),
    ("GET", "/students"),
    ("POST", "/students"),
    ("GET", "/students/{student_id}"),
    ("PATCH", "/students/{student_id}"),
    ("DELETE", "/students/{student_id}"),
    ("GET", "/students/{student_id}/academic-records"),
    ("POST", "/students/{student_id}/academic-records"),
    ("PATCH", "/academic-records/{record_id}"),
    ("POST", "/predictions/academic"),
    ("POST", "/predictions/dropout"),
    ("GET", "/students/{student_id}/predictions"),
    ("GET", "/predictions/{prediction_id}"),
    ("GET", "/predictions/{prediction_id}/explanation"),
    ("GET", "/dashboard/summary"),
    ("GET", "/clusters"),
    ("GET", "/clusters/{cluster_id}/students"),
}

HTTP_METHODS = {
    "get",
    "post",
    "put",
    "patch",
    "delete",
}


def test_complete_api_inventory():
    prefix = get_settings().api_v1_prefix

    schema = create_app().openapi()

    actual = {
        (method.upper(), path)
        for path, methods in schema["paths"].items()
        for method in methods
        if method in HTTP_METHODS
    }

    expected = {(method, f"{prefix}{path}") for method, path in EXPECTED_OPERATIONS}

    assert actual == expected


def test_unique_operation_ids():
    schema = create_app().openapi()

    operation_ids = [
        operation["operationId"]
        for methods in schema["paths"].values()
        for method, operation in methods.items()
        if method in HTTP_METHODS
    ]

    assert len(operation_ids) == len(
        set(operation_ids),
    )
