import enum
import uuid
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING

from sqlalchemy import ForeignKey, DateTime, Boolean, Uuid, Enum, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.vehicle import Vehicle
    from src.models.maintenance_rule import MaintenanceRule
    from src.models.maintenance_record import MaintenanceRecord

class ReminderStatus(str, enum.Enum):
    due_soon = "due_soon"
    overdue = "overdue"


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id"), nullable=False, index=True)
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="reminders")

    maintenance_rule_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("maintenance_rules.id"), nullable=False, index=True)
    maintenance_rule: Mapped["MaintenanceRule"] = relationship("MaintenanceRule")

    baseline_record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("maintenance_records.id"), nullable=False, index=True)
    baseline_record: Mapped["MaintenanceRecord"] = relationship("MaintenanceRecord")

    status: Mapped[ReminderStatus] = mapped_column(Enum(ReminderStatus), nullable=False)
    dismissed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dismissed_by_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dismissed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    __table_args__ = (
        Index(
            "uq_active_reminder_per_rule",
            "vehicle_id",
            "maintenance_rule_id",
            unique=True,
            sqlite_where=text("dismissed = 0"),
        ),
    )
