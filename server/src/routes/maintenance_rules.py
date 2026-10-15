from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.models.user import User
from src.schemas.maintenance_rule_schema import (
    MaintenanceRuleSchema,
    MaintenanceRuleCreateSchema,
    MaintenanceRuleUpdateSchema,
    RuleOverrideSchema,
    VehicleMaintenanceRuleSchema,
)
from src.services import maintenance_rule_service

router = APIRouter(tags=["Maintenance Rules"])


@router.post("/api/maintenance-rules", response_model=MaintenanceRuleSchema)
def create_system_maintenance_rule(data: MaintenanceRuleCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_rule_service.create_system_rule(db, data, current_user)


@router.post("/api/vehicles/{vehicle_id}/maintenance-rules", response_model=MaintenanceRuleSchema)
def create_custom_maintenance_rule(vehicle_id: UUID, data: MaintenanceRuleCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_rule_service.create_custom_rule(db, vehicle_id, data, current_user)

@router.get("/api/vehicles/{vehicle_id}/maintenance-rules", response_model=list[VehicleMaintenanceRuleSchema])
def get_effective_rules(vehicle_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_rule_service.get_effective_maintenance_rules_for_vehicle(db, vehicle_id, current_user)

# PUT because there is at most one override per vehicle and rule: it creates it or replaces it.
@router.put("/api/vehicles/{vehicle_id}/maintenance-rules/{rule_id}/override", response_model=VehicleMaintenanceRuleSchema)
def customize_rule(vehicle_id: UUID, rule_id: UUID, data: RuleOverrideSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_rule_service.customize_rule_for_vehicle(db, vehicle_id, rule_id, data, current_user)

@router.delete("/api/vehicles/{vehicle_id}/maintenance-rules/{rule_id}/override", response_model=VehicleMaintenanceRuleSchema)
def reset_rule(vehicle_id: UUID, rule_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return maintenance_rule_service.reset_rule_for_vehicle(db, vehicle_id, rule_id, current_user)

@router.patch("/api/maintenance-rules/{rule_id}", response_model=MaintenanceRuleSchema)
def update_maintenance_rule(rule_id: UUID, data: MaintenanceRuleUpdateSchema, db: Session = Depends (get_db), current_user : User = Depends(get_current_user)):
    return maintenance_rule_service.update_maintenance_rule(db, rule_id, data, current_user)

@router.delete("/api/maintenance-rules/{rule_id}", response_model=dict)
def delete_rule(rule_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    maintenance_rule_service.delete_maintenance_rule(db, rule_id, current_user)
    return {"message":"Maintenance rule deleted successfully"}