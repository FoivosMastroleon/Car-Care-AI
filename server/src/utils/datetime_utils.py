from datetime import datetime, timezone


def as_utc(value: datetime) -> datetime:
    # SQLite drops the timezone, so a naive datetime read back from the database is UTC.
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
