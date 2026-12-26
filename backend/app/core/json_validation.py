import math

from pydantic import JsonValue


def validate_finite_json(value: JsonValue) -> None:
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(
                "JSON numbers must be finite.",
            )

    elif isinstance(value, dict):
        for item in value.values():
            validate_finite_json(item)

    elif isinstance(value, list):
        for item in value:
            validate_finite_json(item)
