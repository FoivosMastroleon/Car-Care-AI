"""One-off migration: make users.username nullable, so people can sign up with only email and password.

Existing usernames are kept. Run from the server folder, with uvicorn stopped:
    python scripts/make_username_optional.py            (uses carcare.db)
    python scripts/make_username_optional.py other.db

Afterwards delete the carcare.backup-*.db file it creates once you've checked the app: like any copy
of the database, it holds everything the database holds.
"""
import sys
from pathlib import Path

from sqlite_rebuild import make_column_nullable

if __name__ == "__main__":
    make_column_nullable(
        Path(sys.argv[1] if len(sys.argv) > 1 else "carcare.db"),
        table="users",
        old_column_sql="username VARCHAR(50) NOT NULL",
        new_column_sql="username VARCHAR(50)",
    )
