from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import ConfigDict
from src.schemas.base_schema import CamelModel


class VehicleSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    make: str
    model: str
    year: int
    fuel_type: str
    license_plate: str
    vin: str
    mileage: int
    color: Optional[str] = None
    photo: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class VehicleOwnerSchema(CamelModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    email: str


class AdminVehicleSchema(VehicleSchema):
    owner: VehicleOwnerSchema


class VehicleCreateSchema(CamelModel):
    make: str
    model: str
    year: int
    fuel_type: str
    license_plate: str
    vin: str
    mileage: int
    color: Optional[str] = None
    owner_id: Optional[UUID] = None  # Optional owner_id for admin users 

class VehicleUpdateSchema(CamelModel):
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    fuel_type: Optional[str] = None
    license_plate: Optional[str] = None
    vin: Optional[str] = None
    mileage: Optional[int] = None
    color: Optional[str] = None
         