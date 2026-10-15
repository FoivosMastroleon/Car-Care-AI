from uuid import UUID
from datetime import datetime, date as date_type
from decimal import Decimal
from typing import Optional

from pydantic import ConfigDict, Field, field_validator
from src.schemas.base_schema import CamelModel

from src.models.expense import ExpenseCategory

class ExpenseSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    vehicle_id: UUID
    maintenance_record_id: Optional[UUID] = None
    category: ExpenseCategory
    amount: Decimal
    date: date_type
    description: Optional[str] = None
    receipt_url: Optional[str] = None
    created_from_record: bool
    created_at: datetime
    updated_at: datetime

class ExpenseCategoryTotalSchema(CamelModel):
    category: ExpenseCategory
    total: Decimal
    count: int

class ExpenseSummarySchema(CamelModel):
    total: Decimal
    count: int
    by_category: list[ExpenseCategoryTotalSchema]

class ExpenseCreateSchema(CamelModel):
    category: ExpenseCategory
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    date: date_type
    description: Optional[str] = Field(default=None, max_length=200)
    maintenance_record_id: Optional[UUID] = None

class ExpenseUpdateSchema(CamelModel):
    category: Optional[ExpenseCategory] = None
    amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    date: Optional[date_type] = None
    description: Optional[str] = Field(default=None, max_length=200)
    maintenance_record_id: Optional[UUID] = None

    @field_validator("category", "amount", "date")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value    
        