import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, Integer, ForeignKey, DateTime, Date, Numeric, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.models.vehicle import Vehicle
    from src.models.maintenance_rule import MaintenanceRule



class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id"), nullable=False, index=True)
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="maintenance_records")

    rule_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("maintenance_rules.id", ondelete="SET NULL"),nullable=True, index=True)
    rule: Mapped[Optional["MaintenanceRule"]] = relationship("MaintenanceRule")

    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    mileage_at_service: Mapped[int] = mapped_column(Integer, nullable=False)

    cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(10,2), nullable=True)
    workshop: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    receipt_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    receipt_public_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    