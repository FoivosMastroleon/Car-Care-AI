import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, Integer, ForeignKey, DateTime, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.maintenance_rule import MaintenanceRule
from src.models.maintenance_record import MaintenanceRecord
from src.models.user import User
from src.models.reminder import Reminder
from src.database import Base
from src.models.expense import Expense
from src.models.conversation import Conversation
from src.models.rule_override import VehicleRuleOverride



class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    owner: Mapped[User] = relationship("User", back_populates="vehicles")
    make: Mapped[str] = mapped_column(String(100), index=True)
    model: Mapped[str] = mapped_column(String(100), index=True)
    year: Mapped[int] = mapped_column(Integer)
    fuel_type: Mapped[str] = mapped_column(String(50))
    license_plate: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    # Optional, so a car can be added without the registration papers at hand. Unique when present:
    # a unique index allows any number of NULLs.
    vin: Mapped[Optional[str]] = mapped_column(String(17), unique=True, index=True, nullable=True)
    mileage: Mapped[int] = mapped_column(Integer)
    color: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    photo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    photo_public_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    custom_rules: Mapped[list["MaintenanceRule"]] = relationship("MaintenanceRule", back_populates="vehicle", cascade="all, delete-orphan")
    maintenance_records: Mapped[list["MaintenanceRecord"]] = relationship("MaintenanceRecord", back_populates="vehicle", cascade="all, delete-orphan")
    expenses: Mapped[list["Expense"]] = relationship("Expense", back_populates="vehicle", cascade="all, delete-orphan")
    reminders: Mapped[list["Reminder"]] = relationship("Reminder", back_populates="vehicle", cascade="all, delete-orphan")
    conversations: Mapped[list["Conversation"]] = relationship("Conversation", back_populates="vehicle", cascade="all, delete-orphan")
    rule_overrides: Mapped[list["VehicleRuleOverride"]] = relationship("VehicleRuleOverride", back_populates="vehicle", cascade="all, delete-orphan")


