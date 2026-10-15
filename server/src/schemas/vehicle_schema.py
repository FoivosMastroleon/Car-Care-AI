from uuid import UUID
from datetime import datetime
from typing import Annotated, Optional

from pydantic import BeforeValidator, ConfigDict, Field
from src.schemas.base_schema import CamelModel


def _normalize_vin(value):
    # "" (an empty form field) means no VIN; a VIN is stored in capitals.
    if value is None:
        return None
    value = str(value).strip().upper()
    return value or None


OptionalVin = Annotated[
    Optional[Annotated[str, Field(min_length=17, max_length=17)]],
    BeforeValidator(_normalize_vin),
]


class VehicleSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    make: str
    model: str
    year: int
    fuel_type: str
    license_plate: str
    vin: Optional[str] = None
    mileage: int
    color: Optional[str] = None
    photo: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class VehicleOwnerSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: Optional[str] = None
    email: str


class AdminVehicleSchema(VehicleSchema):
    owner: VehicleOwnerSchema


class VehicleCreateSchema(CamelModel):
    make: str
    model: str
    year: int
    fuel_type: str
    license_plate: str
    vin: OptionalVin = None
    mileage: int
    color: Optional[str] = None
    owner_id: Optional[UUID] = None  # Optional owner_id for admin users 

class VehicleUpdateSchema(CamelModel):
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    fuel_type: Optional[str] = None
    license_plate: Optional[str] = None
    vin: OptionalVin = None
    mileage: Optional[int] = None
    color: Optional[str] = None
         