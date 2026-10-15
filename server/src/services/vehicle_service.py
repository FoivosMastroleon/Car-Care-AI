from uuid import UUID
from fastapi import UploadFile
from sqlalchemy.orm import Session

from src.crud import user as user_crud
from src.crud import vehicle as vehicle_crud
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.schemas.pagination_schema import PaginationParams, build_page
from src.schemas.vehicle_schema import VehicleCreateSchema, VehicleUpdateSchema
from src.utils.app_error import ConflictError, NotFoundError, ForbiddenError
from src.utils.cloudinary_upload import IMAGE_TYPES, upload_file, delete_file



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
    if data.vin and vehicle_crud.find_vehicle_by_vin(db, data.vin):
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


def get_vehicles_for_user(db: Session, current_user: User) -> list[Vehicle]:
    return vehicle_crud.find_vehicles_by_owner(db, current_user.id)


def get_vehicles_page(db: Session, pagination: PaginationParams, search: str | None = None) -> dict:
    vehicles, total = vehicle_crud.find_vehicles_page(db, pagination, search)
    return build_page(vehicles, total, pagination)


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

    public_ids = [vehicle.photo_public_id]
    public_ids += [record.receipt_public_id for record in vehicle.maintenance_records]
    public_ids += [expense.receipt_public_id for expense in vehicle.expenses]

    vehicle_crud.delete_vehicle(db, vehicle)

    for public_id in public_ids:
        if public_id:
            delete_file(public_id)


def upload_vehicle_photo(db: Session, vehicle_id: UUID, file: UploadFile, current_user: User) -> Vehicle:
    vehicle = get_vehicle(db, vehicle_id, current_user)
    uploaded = upload_file(file, "vehicles", IMAGE_TYPES)

    old_public_id = vehicle.photo_public_id
    vehicle.photo = uploaded.url
    vehicle.photo_public_id = uploaded.public_id
    vehicle = vehicle_crud.update_vehicle(db, vehicle)

    if old_public_id:
        delete_file(old_public_id)
    return vehicle


def delete_vehicle_photo(db: Session, vehicle_id: UUID, current_user: User) -> Vehicle:
    vehicle = get_vehicle(db, vehicle_id, current_user)
    if not vehicle.photo_public_id:
        raise NotFoundError("This vehicle has no photo")

    old_public_id = vehicle.photo_public_id
    vehicle.photo = None
    vehicle.photo_public_id = None
    vehicle = vehicle_crud.update_vehicle(db, vehicle)

    delete_file(old_public_id)
    return vehicle