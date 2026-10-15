"""Shared helper for one-off SQLite migrations that drop NOT NULL from a column.

SQLite cannot change a column's constraints in place, so the table is rebuilt with the same data:
create the new table, copy every row, drop the old one, rename, recreate the indexes. A copy of
the database is saved next to it first. Alembic will do this kind of change once we move to it.
"""
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def make_column_nullable(db_path: Path, table: str, old_column_sql: str, new_column_sql: str) -> None:
    if not db_path.exists():
        sys.exit(f"{db_path} not found. Run this from the server folder.")

    conn = sqlite3.connect(db_path)
    table_sql = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()[0]
    conn.close()
    if old_column_sql not in table_sql:
        print(f"{table}: already done. Nothing to do.")
        return

    backup = db_path.with_name(f"{db_path.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}{db_path.suffix}")
    shutil.copy2(db_path, backup)
    print(f"Backup saved to {backup}")

    conn = sqlite3.connect(db_path)
    index_sqls = [sql for (sql,) in conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'index' AND tbl_name = ? AND sql IS NOT NULL", (table,)
    )]
    row_count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.execute("BEGIN")
        new_table_sql = table_sql.replace(f"CREATE TABLE {table}", f"CREATE TABLE {table}_new", 1).replace(old_column_sql, new_column_sql)
        conn.execute(new_table_sql)
        conn.execute(f"INSERT INTO {table}_new SELECT * FROM {table}")
        conn.execute(f"DROP TABLE {table}")
        conn.execute(f"ALTER TABLE {table}_new RENAME TO {table}")
        for sql in index_sqls:
            conn.execute(sql)

        copied = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if copied != row_count:
            raise RuntimeError(f"Copied {copied} rows instead of {row_count}")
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

    print(f"Done: {table} rebuilt ({row_count} rows kept).")
