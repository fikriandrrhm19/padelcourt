"""Shared Pydantic v2 schemas (pagination, error envelope, whole-IDR helper)."""

from typing import Annotated, Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

WholeIdr = Annotated[int, Field(ge=0, description="Whole Indonesian Rupiah amount (no decimals).")]
PositiveWholeIdr = Annotated[int, Field(gt=0, description="Positive whole IDR amount.")]


class StrictInputModel(BaseModel):
    """Base model for client requests that forbids unknown/tampered fields."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ErrorResponse(BaseModel):
    """Standardized error envelope matching Decision D-020."""

    detail: str
    code: str
    errors: list[dict[str, Any]] | None = None


class PaginatedResponse(BaseModel, Generic[T]):
    """Consistent pagination envelope across list endpoints."""

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
