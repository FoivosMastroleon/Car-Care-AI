from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.models.user import User
from src.schemas.maintenance_status_schema import MaintenanceStatusSchema
from src.services import maintenance_status_service

router = APIRouter(tags=["Maintenance Status"])

@router.get("/api/vehicles/{vehicle_id}/maintenance-status", response_model=list[MaintenanceStatusSchema])
def get_maintenance_status(vehicle_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_status_service.get_maintenance_status_for_vehicle(db, vehicle_id, current_user)