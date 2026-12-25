from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)

AcademicYear = Annotated[int, Field(ge=1)]
Semester = Annotated[int, Field(ge=1)]


class AcademicRecordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    academic_year: AcademicYear
    semester: Semester
    metrics: dict[str, JsonValue] = Field(default_factory=dict)


class AcademicRecordUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    academic_year: AcademicYear | None = None
    semester: Semester | None = None
    metrics: dict[str, JsonValue] | None = None

    @model_validator(mode="after")
    def validate_update(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self


class AcademicRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    academic_year: int
    semester: int
    metrics: dict[str, JsonValue]
    created_at: datetime
    updated_at: datetime
