from uuid import UUID
from sqlalchemy.orm import Session
from src.models.vehicle import Vehicle


def find_vehicle_by_id(db: Session, vehicle_id: UUID) -> Vehicle | None:
    return db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()

def find_all_vehicles(db: Session) -> list[Vehicle]:
    return db.query(Vehicle).all()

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