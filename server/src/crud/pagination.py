from sqlalchemy.orm import Query

from src.schemas.pagination_schema import PaginationParams

LIKE_ESCAPE = "\\"


def paginate(query: Query, pagination: PaginationParams) -> tuple[list, int]:
    total = query.order_by(None).count()
    items = query.offset(pagination.offset).limit(pagination.page_size).all()
    return items, total


def contains_pattern(term: str) -> str:
    # Escape LIKE wildcards so a search for "50%" or "a_b" matches those characters literally.
    escaped = term.replace(LIKE_ESCAPE, LIKE_ESCAPE * 2).replace("%", LIKE_ESCAPE + "%").replace("_", LIKE_ESCAPE + "_")
    return f"%{escaped}%"
