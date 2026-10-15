import uuid
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.vehicle import Vehicle


class VehicleRuleOverride(Base):
    """Intervals one vehicle uses for a system rule instead of the rule's defaults.

    The rule itself is unchanged, so records stay linked to it and its name and description
    still come from the admin. Deleting the override brings the defaults back.
    """
    __tablename__ = "vehicle_rule_overrides"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id"), nullable=False, index=True)
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="rule_overrides")

    rule_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("maintenance_rules.id"), nullable=False, index=True)

    interval_km: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    interval_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (UniqueConstraint("vehicle_id", "rule_id", name="uq_override_per_vehicle_rule"),)
