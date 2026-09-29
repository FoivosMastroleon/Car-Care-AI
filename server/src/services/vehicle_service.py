from uuid import UUID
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

def get_vehicle(db: Session, vehicle_id: UUID, current_user: User) -> Vehicle:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to access this vehicle")
    return vehicle


def get_all_vehicles(db: Session, current_user: User, show_all: bool = False) -> list[Vehicle]:
    if current_user.role == RoleEnum.admin and show_all:
        return vehicle_crud.find_all_vehicles(db)
    else:
        return vehicle_crud.find_vehicles_by_owner(db, current_user.id)


def update_vehicle(db: Session, vehicle_id: UUID, data: VehicleUpdateSchema, current_user: User) -> Vehicle:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to update this vehicle")

    if data.license_plate and data.license_plate != vehicle.license_plate:
        if vehicle_crud.find_vehicle_by_license_plate(db, data.license_plate):
            raise ConflictError("Vehicle with this license plate already exists")
        vehicle.license_plate = data.license_plate

    if data.vin and data.vin != vehicle.vin:
        if vehicle_crud.find_vehicle_by_vin(db, data.vin):
            raise ConflictError("Vehicle with this VIN already exists")
        vehicle.vin = data.vin

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(vehicle, field, value)

    return vehicle_crud.update_vehicle(db, vehicle)


def delete_vehicle(db: Session, vehicle_id: UUID, current_user: User) -> None:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to delete this vehicle")
    vehicle_crud.delete_vehicle(db, vehicle)