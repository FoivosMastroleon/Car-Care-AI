from fastapi import Query

from src.schemas.pagination_schema import PaginationParams

MAX_PAGE_SIZE = 100


def get_pagination(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=MAX_PAGE_SIZE, alias="pageSize"),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)
