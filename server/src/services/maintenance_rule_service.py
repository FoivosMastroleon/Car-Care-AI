from uuid import UUID
from sqlalchemy.orm import Session

from src.crud import maintenance_record as maintenance_record_crud
from src.crud import maintenance_rule as maintenance_rule_crud
from src.crud import vehicle as vehicle_crud
from src.crud import reminder as reminder_crud
from src.models.maintenance_rule import MaintenanceRule, RuleScope
from src.models.user import User, RoleEnum
from src.schemas.maintenance_rule_schema import MaintenanceRuleCreateSchema, MaintenanceRuleUpdateSchema
from src.utils.app_error import ForbiddenError, NotFoundError


def _check_write_permission(db:Session, rule: MaintenanceRule, current_user: User) -> None:
    if rule.scope == RuleScope.system:
        if current_user.role != RoleEnum.admin:
            raise ForbiddenError("Only admin can modify system rules")
    else:
        vehicle = _get_vehicle_or_404(db, rule.vehicle_id)   
        if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
            raise ForbiddenError("You do not have permission to modify this rule") 

def _get_vehicle_or_404(db: Session, vehicle_id: UUID):
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    return vehicle

def create_system_rule(db: Session, data: MaintenanceRuleCreateSchema, current_user: User) ->MaintenanceRule:
    if current_user.role != RoleEnum.admin:
        raise ForbiddenError(" Only admin has the right to create a system rule")

    rule = MaintenanceRule(scope=RuleScope.system, **data.model_dump())
    return maintenance_rule_crud.create_maintenance_rule(db, rule)

def create_custom_rule(db: Session, vehicle_id: UUID, data: MaintenanceRuleCreateSchema, current_user: User) -> MaintenanceRule:
    vehicle = _get_vehicle_or_404(db, vehicle_id)
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to add rules to this vehicle")

    rule = MaintenanceRule(scope=RuleScope.custom, vehicle_id=vehicle_id, **data.model_dump())
    return maintenance_rule_crud.create_maintenance_rule(db, rule)

def get_effective_maintenance_rules_for_vehicle(db: Session, vehicle_id: UUID, current_user: User) -> list[MaintenanceRule]:
    vehicle = _get_vehicle_or_404(db, vehicle_id)
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to view the rules assigned to this vehicle ")

    system_rules = maintenance_rule_crud.find_applicable_system_maintenance_rules(db, vehicle.fuel_type)
    custom_rules = maintenance_rule_crud.find_custom_maintenance_rules(db, vehicle_id)
    return system_rules + custom_rules

def update_maintenance_rule(db: Session, rule_id: UUID, data: MaintenanceRuleUpdateSchema, current_user: User) -> MaintenanceRule:
    rule = maintenance_rule_crud.find_maintenance_rule_by_id(db, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")
    _check_write_permission(db, rule, current_user)

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)

    return maintenance_rule_crud.update_maintenance_rule(db, rule)

def delete_maintenance_rule(db:Session, rule_id: UUID, current_user: User) -> None:
    rule = maintenance_rule_crud.find_maintenance_rule_by_id(db, rule_id)
    if not rule:
        raise NotFoundError("The rule you are searching doesnt exist")

    _check_write_permission(db, rule, current_user)
    maintenance_record_crud.unlink_rule_from_maintenance_records(db, rule.id)
    reminder_crud.delete_reminders_for_rule(db, rule.id)
    maintenance_rule_crud.delete_maintenance_rule(db, rule)

def get_all_maintenance_rules(db: Session, scope: RuleScope | None = None) -> list[MaintenanceRule]:
    return maintenance_rule_crud.find_all_maintenance_rules(db, scope)
