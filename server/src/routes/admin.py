from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user, is_admin
from src.models.user import User
from src.schemas.user_schema import AdminUserCreateSchema, UserSchema, UserRoleUpdateSchema
from src.schemas.vehicle_schema import VehicleSchema
from src.schemas.maintenance_rule_schema import MaintenanceRuleSchema
from src.schemas.maintenance_record_schema import MaintenanceRecordSchema
from src.schemas.expense_schema import ExpenseSchema
from src.schemas.stats_schema import AdminStatsSchema
from src.services import user_service, vehicle_service, maintenance_rule_service, maintenance_record_service, expense_service, stats_service

router = APIRouter(prefix="/api/admin", tags=["Admin"], dependencies=[Depends(is_admin)])

@router.get("/stats", response_model=AdminStatsSchema)
def get_stats(db: Session = Depends(get_db)):
    return stats_service.get_admin_stats(db)

@router.get("/users", response_model=list[UserSchema])
def list_users(db: Session = Depends(get_db)):
    return user_service.get_all_users(db)

@router.post("/users", response_model=UserSchema)
def create_user(data: AdminUserCreateSchema, db: Session = Depends(get_db)):
    return user_service.create_user_as_admin(db, data)

@router.patch("/users/{user_id}/role", response_model=UserSchema)
def update_user_role(user_id: UUID, data: UserRoleUpdateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return user_service.update_user_role(db, user_id, data.role, current_user)

@router.get("/vehicles", response_model=list[VehicleSchema])
def list_vehicles(db: Session = Depends(get_db)):
    return vehicle_service.get_all_vehicles(db)

@router.get("/maintenance-rules", response_model=list[MaintenanceRuleSchema])
def list_maintenance_rules(db: Session = Depends(get_db)):
    return maintenance_rule_service.get_all_maintenance_rules(db)

@router.get("/maintenance-records", response_model=list[MaintenanceRecordSchema])
def list_maintenance_records(db: Session = Depends(get_db)):
    return maintenance_record_service.get_all_maintenance_records(db)

@router.get("/expenses", response_model=list[ExpenseSchema])
def list_expenses(db: Session = Depends(get_db)):
    return expense_service.get_all_expenses(db)
