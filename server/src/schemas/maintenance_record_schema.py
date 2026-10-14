from uuid import UUID
from datetime import datetime, date
from decimal import Decimal
from typing import Optional

from pydantic import ConfigDict, Field, field_validator
from src.schemas.base_schema import CamelModel


class MaintenanceRecordSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    vehicle_id: UUID
    rule_id: Optional[UUID] = None
    title: str
    description: Optional[str] = None
    service_date: date
    mileage_at_service: int
    cost: Optional[Decimal] = None
    workshop: Optional[str] = None
    notes: Optional[str] = None
    receipt_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class MaintenanceRecordCreateSchema(CamelModel):
    rule_id: Optional[UUID] = None
    title: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    service_date: date
    mileage_at_service: int = Field(ge=0)
    cost: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    workshop: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=500)
 

class MaintenanceRecordUpdateSchema(CamelModel):
    rule_id: Optional[UUID] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=255)
    service_date: Optional[date] = None
    mileage_at_service: Optional[int] = Field(default=None, ge=0)
    cost: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    workshop: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("title", "service_date", "mileage_at_service")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value
