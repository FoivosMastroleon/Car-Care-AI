"""One-off migration: encrypt the chat titles and messages already in the database.

Uses CHAT_ENCRYPTION_KEY from .env. Anything that is already encrypted is left alone, so running
it twice is safe. Afterwards the database is VACUUMed: SQLite keeps deleted and overwritten data in
free pages until then, and the point of this script is that no readable copy of the chats is left.

No backup is made on purpose, because a backup would be a plain-text copy of every chat. Older
backups (carcare.backup-*.db) still contain the chats in plain text; delete them once you're done.

Run from the server folder, with uvicorn stopped:
    python scripts/encrypt_chat_history.py            (uses carcare.db)
    python scripts/encrypt_chat_history.py other.db
"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.fernet import Fernet, InvalidToken  # noqa: E402

from src.config import settings  # noqa: E402

COLUMNS = [("conversations", "title"), ("chat_messages", "content")]


def is_encrypted(fernet: Fernet, value: str) -> bool:
    try:
        fernet.decrypt(value.encode())
        return True
    except (InvalidToken, ValueError):
        return False


def main(db_path: Path) -> None:
    if not db_path.exists():
        sys.exit(f"{db_path} not found. Run this from the server folder.")
    fernet = Fernet(settings.CHAT_ENCRYPTION_KEY)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("BEGIN")
        for table, column in COLUMNS:
            encrypted = 0
            rows = conn.execute(f"SELECT id, {column} FROM {table}").fetchall()
            for row_id, value in rows:
                if value is None or is_encrypted(fernet, value):
                    continue
                conn.execute(f"UPDATE {table} SET {column} = ? WHERE id = ?", (fernet.encrypt(value.encode()).decode(), row_id))
                encrypted += 1
            print(f"  {table}.{column}: {encrypted} encrypted, {len(rows) - encrypted} already encrypted or empty")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        print("Something went wrong; nothing was changed.")
        raise

    conn.execute("VACUUM")
    conn.close()
    print("Done. Now delete any carcare.backup-*.db files: they still hold the chats in plain text.")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "carcare.db"))
