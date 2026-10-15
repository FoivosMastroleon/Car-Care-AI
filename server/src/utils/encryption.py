from cryptography.fernet import Fernet
from sqlalchemy.types import Text, TypeDecorator

from src.config import settings

# Created once at import, so a missing or malformed key stops the app at startup, not at the first chat.
_fernet = Fernet(settings.CHAT_ENCRYPTION_KEY)


def encrypt(text: str) -> str:
    return _fernet.encrypt(text.encode()).decode()


def decrypt(token: str) -> str:
    return _fernet.decrypt(token.encode()).decode()


class EncryptedText(TypeDecorator):
    """A text column stored encrypted. The app reads and writes plain strings; the database only
    ever sees ciphertext, so a leaked database file or backup doesn't reveal the content.
    It can't be searched or sorted in SQL, so use it only for columns that never are."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else encrypt(value)

    def process_result_value(self, value, dialect):
        return None if value is None else decrypt(value)
