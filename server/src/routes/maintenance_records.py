from uuid import UUID
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.dependencies.pagination import get_pagination
from src.models.user  import User
from src.schemas.pagination_schema import PageSchema, PaginationParams
from src.schemas.maintenance_record_schema import MaintenanceRecordSchema, MaintenanceRecordCreateSchema, MaintenanceRecordUpdateSchema
from src.services import maintenance_record_service

router = APIRouter(tags=["Maintenance Records"])

@router.post("/api/vehicles/{vehicle_id}/maintenance-records", response_model=MaintenanceRecordSchema)
def create_maintenance_record(vehicle_id: UUID, data: MaintenanceRecordCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_record_service.create_maintenance_record(db, vehicle_id, data, current_user)


@router.get("/api/vehicles/{vehicle_id}/maintenance-records", response_model=PageSchema[MaintenanceRecordSchema])
def list_maintenance_record(vehicle_id: UUID, pagination: PaginationParams = Depends(get_pagination), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_record_service.get_maintenance_records_page_for_vehicle(db, vehicle_id, pagination, current_user)

@router.get("/api/maintenance-records/{record_id}", response_model=MaintenanceRecordSchema)
def get_maintenance_record(record_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_record_service.get_maintenance_record(db, record_id, current_user)

@router.patch("/api/maintenance-records/{record_id}", response_model=MaintenanceRecordSchema)
def update_maintenance_record(record_id: UUID, data: MaintenanceRecordUpdateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_record_service.update_maintenance_record(db, record_id, data, current_user)

@router.delete("/api/maintenance-records/{record_id}", response_model=dict)
def delete_maintenance_record(record_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    maintenance_record_service.delete_maintenance_record(db, record_id, current_user)
    return {"message": "Maintenance Record deleted successfully"}

@router.put("/api/maintenance-records/{record_id}/receipt", response_model=MaintenanceRecordSchema)
def upload_maintenance_record_receipt(record_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_record_service.upload_maintenance_record_receipt(db, record_id, file, current_user)

@router.delete("/api/maintenance-records/{record_id}/receipt", response_model=MaintenanceRecordSchema)
def delete_maintenance_record_receipt(record_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_record_service.delete_maintenance_record_receipt(db, record_id, current_user)

