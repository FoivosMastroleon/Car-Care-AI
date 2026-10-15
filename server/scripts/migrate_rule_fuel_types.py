"""One-off migration: maintenance_rules.fuel_type (one fuel) becomes fuel_types (a JSON list).

Adds the new column, fills it from the old one (diesel -> ["diesel"], empty stays empty, which
means every fuel type), then drops the old column. A copy of the database is saved next to it first.

Run from the server folder, with uvicorn stopped:
    python scripts/migrate_rule_fuel_types.py            (uses carcare.db)
    python scripts/migrate_rule_fuel_types.py other.db
"""
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def main(db_path: Path) -> None:
    if not db_path.exists():
        sys.exit(f"{db_path} not found. Run this from the server folder.")

    conn = sqlite3.connect(db_path)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(maintenance_rules)")}
    conn.close()
    if "fuel_types" in columns and "fuel_type" not in columns:
        print("maintenance_rules already uses fuel_types. Nothing to do.")
        return

    backup = db_path.with_name(f"{db_path.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}{db_path.suffix}")
    shutil.copy2(db_path, backup)
    print(f"Backup saved to {backup}")

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("BEGIN")
        if "fuel_types" not in columns:
            conn.execute("ALTER TABLE maintenance_rules ADD COLUMN fuel_types JSON")
        if "fuel_type" in columns:
            conn.execute("UPDATE maintenance_rules SET fuel_types = json_array(fuel_type) WHERE fuel_type IS NOT NULL")
            conn.execute("ALTER TABLE maintenance_rules DROP COLUMN fuel_type")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        print("Something went wrong; nothing was changed. The backup is still there.")
        raise
    finally:
        conn.close()

    conn = sqlite3.connect(db_path)
    for name, fuel_types in conn.execute("SELECT rule_name, fuel_types FROM maintenance_rules WHERE scope = 'system'"):
        print(f"  {name}: {fuel_types or 'every fuel type'}")
    conn.close()
    print("Done.")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "carcare.db"))
