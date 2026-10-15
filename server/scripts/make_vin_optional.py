"""One-off migration: make vehicles.vin nullable in an existing SQLite database.

SQLite cannot drop NOT NULL from a column, so the table is rebuilt with the same data:
create the new table, copy every row, drop the old one, rename, recreate the indexes.
A copy of the database is saved next to it first.

Run from the server folder, with uvicorn stopped:
    python scripts/make_vin_optional.py            (uses carcare.db)
    python scripts/make_vin_optional.py other.db
"""
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

OLD_COLUMN = "vin VARCHAR(17) NOT NULL"
NEW_COLUMN = "vin VARCHAR(17)"


def main(db_path: Path) -> None:
    if not db_path.exists():
        sys.exit(f"{db_path} not found. Run this from the server folder.")

    conn = sqlite3.connect(db_path)
    table_sql = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'vehicles'").fetchone()[0]
    if OLD_COLUMN not in table_sql:
        print("vehicles.vin is already optional. Nothing to do.")
        return

    backup = db_path.with_name(f"{db_path.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}{db_path.suffix}")
    conn.close()
    shutil.copy2(db_path, backup)
    print(f"Backup saved to {backup}")

    conn = sqlite3.connect(db_path)
    index_sqls = [sql for (sql,) in conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'index' AND tbl_name = 'vehicles' AND sql IS NOT NULL"
    )]
    row_count = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]

    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.execute("BEGIN")
        conn.execute(table_sql.replace("CREATE TABLE vehicles", "CREATE TABLE vehicles_new", 1).replace(OLD_COLUMN, NEW_COLUMN))
        conn.execute("INSERT INTO vehicles_new SELECT * FROM vehicles")
        conn.execute("DROP TABLE vehicles")
        conn.execute("ALTER TABLE vehicles_new RENAME TO vehicles")
        for sql in index_sqls:
            conn.execute(sql)

        copied = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        if copied != row_count:
            raise RuntimeError(f"Copied {copied} vehicles instead of {row_count}")
        broken = conn.execute("PRAGMA foreign_key_check").fetchall()
        if broken:
            raise RuntimeError(f"Foreign key problems after the rebuild: {broken}")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        print("Something went wrong; nothing was changed. The backup is still there.")
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.close()

    print(f"Done: vehicles.vin is now optional ({row_count} vehicles kept).")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "carcare.db"))
