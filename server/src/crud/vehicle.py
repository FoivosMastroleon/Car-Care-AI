from uuid import UUID
from sqlalchemy import or_
from sqlalchemy.orm import Session, contains_eager
from src.crud.pagination import LIKE_ESCAPE, contains_pattern, paginate
from src.models.user import User
from src.models.vehicle import Vehicle
from src.schemas.pagination_schema import PaginationParams


def find_vehicle_by_id(db: Session, vehicle_id: UUID) -> Vehicle | None:
    return db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()

def find_vehicles_page(db: Session, pagination: PaginationParams, search: str | None = None) -> tuple[list[Vehicle], int]:
    # Join the owner once and fill vehicle.owner from that join, so the list does not run one query per vehicle.
    query = db.query(Vehicle).join(Vehicle.owner).options(contains_eager(Vehicle.owner))
    if search:
        pattern = contains_pattern(search)
        query = query.filter(or_(*(
            column.ilike(pattern, escape=LIKE_ESCAPE)
            for column in (Vehicle.make, Vehicle.model, Vehicle.license_plate, Vehicle.vin, User.username, User.email)
        )))
    return paginate(query.order_by(Vehicle.created_at.desc()), pagination)

def find_vehicle_by_license_plate(db: Session, license_plate: str) -> Vehicle | None:
    return db.query(Vehicle).filter(Vehicle.license_plate == license_plate).first()

def find_vehicle_by_vin(db: Session, vin: str) -> Vehicle | None:
    return db.query(Vehicle).filter(Vehicle.vin == vin).first()

def find_vehicles_by_owner(db: Session, owner_id: UUID) -> list[Vehicle]:
    return db.query(Vehicle).filter(Vehicle.owner_id == owner_id).all()

def create_vehicle(db: Session, vehicle: Vehicle) -> Vehicle:
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle

def update_vehicle(db: Session, vehicle: Vehicle) -> Vehicle:
    db.commit()
    db.refresh(vehicle)
    return vehicle

def delete_vehicle(db: Session, vehicle: Vehicle) -> None:
    db.delete(vehicle)
    db.commit()