from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    StringConstraints,
    model_validator,
)

from app.schemas.common import PaginatedResponse

StudentCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=64,
    ),
]

StudentName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]

ProgrammeName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=150,
    ),
]


class StudentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_code: StudentCode
    first_name: StudentName | None = None
    last_name: StudentName | None = None
    email: EmailStr | None = None
    programme: ProgrammeName | None = None


class StudentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    student_code: StudentCode | None = None
    first_name: StudentName | None = None
    last_name: StudentName | None = None
    email: EmailStr | None = None
    programme: ProgrammeName | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_update(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        for field in ("student_code", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_code: str
    first_name: str | None
    last_name: str | None
    email: str | None
    programme: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StudentListResponse(PaginatedResponse[StudentResponse]):
    pass
