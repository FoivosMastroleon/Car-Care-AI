from dataclasses import dataclass
from typing import Generic, TypeVar

from src.schemas.base_schema import CamelModel

T = TypeVar("T")


@dataclass
class PaginationParams:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PageSchema(CamelModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


def build_page(items: list, total: int, pagination: PaginationParams) -> dict:
    return {"items": items, "total": total, "page": pagination.page, "page_size": pagination.page_size}
