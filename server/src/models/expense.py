import enum
import uuid
from datetime import datetime, timezone, date as date_type
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, ForeignKey, DateTime, Date, Numeric, Uuid, Enum, Boolean, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.models.vehicle import Vehicle
    from src.models.maintenance_record import MaintenanceRecord


class ExpenseCategory(str, enum.Enum):
    fuel = "fuel"
    maintenance = "maintenance"
    insurance = "insurance"
    tax = "tax"
    tolls = "tolls"
    parking = "parking"
    inspection = "inspection"
    washing = "washing"
    parts = "parts"
    fines = "fines"
    roadside_assistance = "roadside_assistance"
    other = "other"

class Expense(Base):
    __tablename__= "expenses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id"), nullable=False, index=True)
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="expenses")

    maintenance_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("maintenance_records.id", ondelete="SET NULL"), nullable=True, index=True) 
    maintenance_record: Mapped[Optional["MaintenanceRecord"]] = relationship("MaintenanceRecord")

    category: Mapped[ExpenseCategory] = mapped_column(Enum(ExpenseCategory), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False) 
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    receipt_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    receipt_public_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_from_record: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))