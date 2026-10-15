import uuid
import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import ForeignKey, DateTime, Uuid, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base
from src.utils.encryption import EncryptedText

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.models.user import User
    from src.models.vehicle import Vehicle


class MessageRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    user: Mapped["User"] = relationship("User")

    vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("vehicles.id"), nullable=True, index=True)
    vehicle: Mapped[Optional["Vehicle"]] = relationship("Vehicle", back_populates="conversations")

    # The title is the start of the first question, so it is as private as the messages.
    title: Mapped[str] = mapped_column(EncryptedText)

    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at"
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id"), nullable=False, index=True)
    conversation: Mapped["Conversation"] = relationship("Conversation", back_populates="messages")

    role: Mapped[MessageRole] = mapped_column(Enum(MessageRole), nullable=False)
    content: Mapped[str] = mapped_column(EncryptedText, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
