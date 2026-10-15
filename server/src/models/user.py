import uuid
from typing import Optional
import enum
from datetime import datetime, timezone


from sqlalchemy import String, Enum, DateTime, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base


class RoleEnum(str, enum.Enum):
    owner = "owner"
    admin = "admin"
    mechanic = "mechanic"

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Optional: people sign up with email and password, and can pick a username later.
    # Unique when present; a unique index allows any number of NULLs.
    username: Mapped[Optional[str]] = mapped_column(String(50), unique=True, index=True, nullable=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), default=RoleEnum.owner)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)

    )
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="owner")
    
