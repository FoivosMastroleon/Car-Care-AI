from uuid import UUID
from datetime import datetime
from typing import Annotated, Optional

from pydantic import BeforeValidator, ConfigDict, Field, model_validator
from src.schemas.base_schema import CamelModel

from src.models.maintenance_rule import RuleScope


def _normalize_fuel_types(value):
    # An empty list means "every fuel type", the same as None. Duplicates and case are cleaned up.
    if value is None:
        return None
    cleaned = sorted({str(fuel).strip().lower() for fuel in value if str(fuel).strip()})
    return cleaned or None


FuelTypes = Annotated[Optional[list[Annotated[str, Field(max_length=50)]]], BeforeValidator(_normalize_fuel_types)]



class MaintenanceRuleSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scope: RuleScope
    vehicle_id: Optional[UUID] = None
    fuel_types: Optional[list[str]] = None
    category: Optional[str] = None
    rule_name: str
    description: Optional[str] = None
    interval_km: Optional[int] = None
    interval_months: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class VehicleMaintenanceRuleSchema(MaintenanceRuleSchema):
    """A rule as it applies to one vehicle: interval_km / interval_months are the ones in effect,
    and the default_* fields keep the admin's values so the client can show both."""
    is_customized: bool = False
    default_interval_km: Optional[int] = None
    default_interval_months: Optional[int] = None


class RuleOverrideSchema(CamelModel):
    interval_km: Optional[int] = Field(default=None, gt=0)
    interval_months: Optional[int] = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check_interval_present(self):
        if self.interval_km is None and self.interval_months is None:
            raise ValueError("Either interval_km or interval_months must be provided")
        return self


class MaintenanceRuleCreateSchema(CamelModel):
    # Only used for system rules; a custom rule belongs to one vehicle, so its fuel is already known.
    fuel_types: FuelTypes = None
    category:  str
    rule_name: str
    description: Optional[str] = None
    interval_km: Optional[int] = None
    interval_months: Optional[int] = None

    @model_validator(mode="after")
    def check_interval_present(self):
        if self.interval_km is None and self.interval_months is None:
            raise ValueError("Either interval_km or interval_months must be provided")
        return self

class MaintenanceRuleUpdateSchema(CamelModel):
    fuel_types: FuelTypes = None
    category: Optional[str] = None
    rule_name: Optional[str] = None
    description: Optional[str] = None
    interval_km: Optional[int] = None
    interval_months: Optional[int] = None    