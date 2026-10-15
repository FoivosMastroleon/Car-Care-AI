from uuid import UUID
from enum import Enum
from typing import Optional
from datetime import date

from src.schemas.base_schema import CamelModel
from src.models.maintenance_rule import RuleScope

class MaintenanceDueStatus(str, Enum):
    ok = "ok"
    due_soon = "due_soon"
    overdue = "overdue"
    no_history = "no_history"

class MaintenanceStatusSchema(CamelModel):
    rule_id: UUID
    rule_name: str
    scope: RuleScope
    is_customized: bool = False
    category: Optional[str] = None
    interval_km: Optional[int] = None
    interval_months: Optional[int] = None
    last_service_date: Optional[date] = None
    last_mileage: Optional[int] = None
    last_record_id: Optional[UUID] = None
    remaining_km: Optional[int] = None
    remaining_days: Optional[int] = None
    status: MaintenanceDueStatus