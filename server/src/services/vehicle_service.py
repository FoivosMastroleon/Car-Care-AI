from sqlalchemy.orm import Session

from src.crud import user as user_crud
from src.crud import vehicle as vehicle_crud
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.schemas.vehicle_schema import VehicleCreateSchema, VehicleUpdateSchema
from src.utils.app_error import ConflictError, NotFoundError, ForbiddenError



def create_vehicle(db: Session, data: VehicleCreateSchema, current_user: User) -> Vehicle:
    if current_user.role == RoleEnum.admin and data.owner_id is not None:
        owner = user_crud.find_user_by_id(db, data.owner_id)
        if not owner:
            raise NotFoundError("Owner not found")
        owner_id = owner.id
    else:
        owner_id = current_user.id

    if vehicle_crud.find_vehicle_by_license_plate(db, data.license_plate):
        raise ConflictError("Vehicle with this license plate already exists")
    if vehicle_crud.find_vehicle_by_vin(db, data.vin):
        raise ConflictError("Vehicle with this VIN already exists")

    new_vehicle = Vehicle(
        owner_id=owner_id,
        make=data.make,
        model=data.model,
        year=data.year,
        fuel_type=data.fuel_type,
        license_plate=data.license_plate,
        vin=data.vin,
        mileage=data.mileage,
        color=data.color,
    )
    return vehicle_crud.create_vehicle(db, new_vehicle)