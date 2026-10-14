from uuid import UUID
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.models.user import User
from src.schemas.vehicle_schema import VehicleCreateSchema, VehicleUpdateSchema, VehicleSchema
from src.services import vehicle_service

router = APIRouter(prefix="/api/vehicles", tags=["Vehicles"])

@router.post("", response_model=VehicleSchema)
def create_vehicle(data: VehicleCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return vehicle_service.create_vehicle(db, data, current_user)

@router.get("", response_model=list[VehicleSchema])
def list_vehicles(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return vehicle_service.get_vehicles_for_user(db, current_user)

@router.get("/{vehicle_id}", response_model=VehicleSchema)
def get_vehicle(vehicle_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return vehicle_service.get_vehicle(db, vehicle_id, current_user)


@router.patch("/{vehicle_id}", response_model=VehicleSchema)
def update_vehicle(vehicle_id: UUID, data: VehicleUpdateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return vehicle_service.update_vehicle(db, vehicle_id, data, current_user)

@router.delete("/{vehicle_id}", response_model=dict)
def delete_vehicle(vehicle_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    vehicle_service.delete_vehicle(db, vehicle_id, current_user)
    return {"message": "Vehicle deleted successfully"}

@router.put("/{vehicle_id}/photo", response_model=VehicleSchema)
def upload_vehicle_photo(vehicle_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return vehicle_service.upload_vehicle_photo(db, vehicle_id, file, current_user)

@router.delete("/{vehicle_id}/photo", response_model=VehicleSchema)
def delete_vehicle_photo(vehicle_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return vehicle_service.delete_vehicle_photo(db, vehicle_id, current_user)