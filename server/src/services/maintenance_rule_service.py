from uuid import UUID
from sqlalchemy.orm import Session

from src.crud import maintenance_record as maintenance_record_crud
from src.crud import maintenance_rule as maintenance_rule_crud
from src.crud import rule_override as rule_override_crud
from src.crud import vehicle as vehicle_crud
from src.crud import reminder as reminder_crud
from src.models.maintenance_rule import MaintenanceRule, RuleScope
from src.models.rule_override import VehicleRuleOverride
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.schemas.maintenance_rule_schema import (
    MaintenanceRuleCreateSchema,
    MaintenanceRuleUpdateSchema,
    RuleOverrideSchema,
    VehicleMaintenanceRuleSchema,
)
from src.utils.app_error import BadRequestError, ConflictError, ForbiddenError, NotFoundError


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

def _get_vehicle_with_access(db: Session, vehicle_id: UUID, current_user: User, message: str) -> Vehicle:
    vehicle = _get_vehicle_or_404(db, vehicle_id)
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError(message)
    return vehicle

def _ensure_no_default_rule_named(db: Session, vehicle: Vehicle, rule_name: str) -> None:
    # Two rules with the same name would track the same job twice; customize the default instead.
    name = rule_name.strip().lower()
    for rule in maintenance_rule_crud.find_applicable_system_maintenance_rules(db, vehicle.fuel_type):
        if rule.rule_name.strip().lower() == name:
            raise ConflictError(f'There is already a default rule named "{rule.rule_name}". Customize its interval instead.')

def _as_vehicle_rule(rule: MaintenanceRule, override: VehicleRuleOverride | None) -> VehicleMaintenanceRuleSchema:
    # Build a new schema rather than changing the ORM rule, which would be saved on the next commit.
    vehicle_rule = VehicleMaintenanceRuleSchema.model_validate(rule)
    defaults = {"default_interval_km": rule.interval_km, "default_interval_months": rule.interval_months}
    if override is None:
        return vehicle_rule.model_copy(update=defaults)
    return vehicle_rule.model_copy(update={
        **defaults,
        "interval_km": override.interval_km,
        "interval_months": override.interval_months,
        "is_customized": True,
    })

def get_effective_rules(db: Session, vehicle: Vehicle) -> list[VehicleMaintenanceRuleSchema]:
    """Every rule that applies to the vehicle, with its own intervals where it has customized a default."""
    system_rules = maintenance_rule_crud.find_applicable_system_maintenance_rules(db, vehicle.fuel_type)
    custom_rules = maintenance_rule_crud.find_custom_maintenance_rules(db, vehicle.id)
    overrides = rule_override_crud.find_overrides_by_vehicle(db, vehicle.id)
    return [_as_vehicle_rule(rule, overrides.get(rule.id)) for rule in system_rules] + [
        _as_vehicle_rule(rule, None) for rule in custom_rules
    ]

def _get_default_rule_for_vehicle(db: Session, rule_id: UUID, vehicle: Vehicle) -> MaintenanceRule:
    rule = maintenance_rule_crud.find_maintenance_rule_by_id(db, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")
    if rule.scope != RuleScope.system:
        raise BadRequestError("Only default rules can be customized; edit your own rules directly")
    if not rule.applies_to_fuel(vehicle.fuel_type):
        raise BadRequestError("This rule is not applicable to this vehicle")
    return rule

def create_system_rule(db: Session, data: MaintenanceRuleCreateSchema, current_user: User) ->MaintenanceRule:
    if current_user.role != RoleEnum.admin:
        raise ForbiddenError(" Only admin has the right to create a system rule")

    rule = MaintenanceRule(scope=RuleScope.system, **data.model_dump())
    return maintenance_rule_crud.create_maintenance_rule(db, rule)

def create_custom_rule(db: Session, vehicle_id: UUID, data: MaintenanceRuleCreateSchema, current_user: User) -> MaintenanceRule:
    vehicle = _get_vehicle_with_access(db, vehicle_id, current_user, "You do not have permission to add rules to this vehicle")
    _ensure_no_default_rule_named(db, vehicle, data.rule_name)

    rule = MaintenanceRule(scope=RuleScope.custom, vehicle_id=vehicle_id, **data.model_dump(exclude={"fuel_types"}))
    return maintenance_rule_crud.create_maintenance_rule(db, rule)

def get_effective_maintenance_rules_for_vehicle(db: Session, vehicle_id: UUID, current_user: User) -> list[VehicleMaintenanceRuleSchema]:
    vehicle = _get_vehicle_with_access(db, vehicle_id, current_user, "You do not have permission to view the rules assigned to this vehicle ")
    return get_effective_rules(db, vehicle)

def customize_rule_for_vehicle(db: Session, vehicle_id: UUID, rule_id: UUID, data: RuleOverrideSchema, current_user: User) -> VehicleMaintenanceRuleSchema:
    vehicle = _get_vehicle_with_access(db, vehicle_id, current_user, "You do not have permission to change the rules of this vehicle")
    rule = _get_default_rule_for_vehicle(db, rule_id, vehicle)

    override = rule_override_crud.find_override(db, vehicle.id, rule.id) or VehicleRuleOverride(vehicle_id=vehicle.id, rule_id=rule.id)
    override.interval_km = data.interval_km
    override.interval_months = data.interval_months
    override = rule_override_crud.save_override(db, override)
    return _as_vehicle_rule(rule, override)

def reset_rule_for_vehicle(db: Session, vehicle_id: UUID, rule_id: UUID, current_user: User) -> VehicleMaintenanceRuleSchema:
    vehicle = _get_vehicle_with_access(db, vehicle_id, current_user, "You do not have permission to change the rules of this vehicle")
    rule = _get_default_rule_for_vehicle(db, rule_id, vehicle)

    override = rule_override_crud.find_override(db, vehicle.id, rule.id)
    if not override:
        raise NotFoundError("This rule is not customized for this vehicle")
    rule_override_crud.delete_override(db, override)
    return _as_vehicle_rule(rule, None)

def update_maintenance_rule(db: Session, rule_id: UUID, data: MaintenanceRuleUpdateSchema, current_user: User) -> MaintenanceRule:
    rule = maintenance_rule_crud.find_maintenance_rule_by_id(db, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")
    _check_write_permission(db, rule, current_user)

    updates = data.model_dump(exclude_unset=True)
    if rule.scope == RuleScope.custom and "fuel_types" in updates:
        raise BadRequestError("Fuel types only apply to default rules")
    if rule.scope == RuleScope.custom and updates.get("rule_name"):
        _ensure_no_default_rule_named(db, _get_vehicle_or_404(db, rule.vehicle_id), updates["rule_name"])

    for field, value in updates.items():
        setattr(rule, field, value)

    return maintenance_rule_crud.update_maintenance_rule(db, rule)

def delete_maintenance_rule(db:Session, rule_id: UUID, current_user: User) -> None:
    rule = maintenance_rule_crud.find_maintenance_rule_by_id(db, rule_id)
    if not rule:
        raise NotFoundError("The rule you are searching doesnt exist")

    _check_write_permission(db, rule, current_user)
    maintenance_record_crud.unlink_rule_from_maintenance_records(db, rule.id)
    reminder_crud.delete_reminders_for_rule(db, rule.id)
    rule_override_crud.delete_overrides_for_rule(db, rule.id)
    maintenance_rule_crud.delete_maintenance_rule(db, rule)

def get_all_maintenance_rules(db: Session, scope: RuleScope | None = None) -> list[MaintenanceRule]:
    return maintenance_rule_crud.find_all_maintenance_rules(db, scope)
