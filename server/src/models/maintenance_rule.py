import uuid
import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, String, Integer, ForeignKey, DateTime, Enum, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

from typing import TYPE_CHECKING


#Added to avoid circulart import of vehicle
if TYPE_CHECKING:
    from src.models.vehicle import Vehicle



'''
Added this RuleScope enum to define the scope of maintenance rules. 
The RuleScope enum has two possible values: "system" and "custom". 
This allows for categorizing maintenance rules based on whether they are predefined by 
the system or created by users.
'''

class RuleScope(str, enum.Enum):
    system = "system"
    custom = "custom"

class MaintenanceRule(Base):
    __tablename__ = "maintenance_rules"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scope: Mapped[RuleScope] = mapped_column(Enum(RuleScope), nullable=False, default=RuleScope.system)


    vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("vehicles.id"), nullable=True)
    vehicle: Mapped[Optional["Vehicle"]] = relationship("Vehicle", back_populates="custom_rules")


    # Which fuel types a system rule applies to, e.g. ["petrol", "diesel"]. None means every fuel type.
    fuel_types: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)

    category: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    rule_name: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    interval_km: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    interval_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def applies_to_fuel(self, fuel_type: str) -> bool:
        return not self.fuel_types or fuel_type in self.fuel_types

