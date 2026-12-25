from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PaginationMeta(BaseModel):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)

    @classmethod
    def from_total(
        cls,
        params: PaginationParams,
        total_items: int,
    ) -> "PaginationMeta":
        return cls(
            page=params.page,
            page_size=params.page_size,
            total_items=total_items,
            total_pages=(total_items + params.page_size - 1) // params.page_size,
        )


class PaginatedResponse[T](BaseModel):
    items: list[T]
    pagination: PaginationMeta


class ErrorDetail(BaseModel):
    field: str | None = None
    message: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
