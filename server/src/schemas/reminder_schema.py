from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import ConfigDict
from src.schemas.base_schema import CamelModel

from src.models.reminder import ReminderStatus


class ReminderSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    vehicle_id: UUID
    maintenance_rule_id: UUID
    baseline_record_id: UUID
    status: ReminderStatus
    dismissed: bool
    dismissed_by_user: bool
    dismissed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
