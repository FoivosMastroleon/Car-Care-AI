import calendar
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from src.crud import maintenance_record as maintenance_record_crud
from src.crud import vehicle as vehicle_crud
from src.models.maintenance_record import MaintenanceRecord
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.schemas.maintenance_rule_schema import VehicleMaintenanceRuleSchema
from src.schemas.maintenance_status_schema import MaintenanceStatusSchema, MaintenanceDueStatus
from src.services import maintenance_rule_service
from src.utils.app_error import ForbiddenError, NotFoundError


KM_DUE_SOON_THRESHOLD = 500
DAYS_DUE_SOON_THRESHOLD = 14

STATUS_SEVERITY = {
    MaintenanceDueStatus.ok: 0,
    MaintenanceDueStatus.due_soon: 1,
    MaintenanceDueStatus.overdue: 2,
}

def _get_vehicle_with_access(db: Session, vehicle_id: UUID, current_user: User) -> Vehicle:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to view the maintenance status for this vehicle")
    return vehicle

def _add_months(start: date, months: int) -> date:
    month_index = start.month -1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)

def _status_from_remaining(remaining: int, threshold: int) -> MaintenanceDueStatus:
    if remaining <= 0:
        return MaintenanceDueStatus.overdue
    if remaining <= threshold:
        return MaintenanceDueStatus.due_soon
    return MaintenanceDueStatus.ok


def _build_status(rule: VehicleMaintenanceRuleSchema, record: MaintenanceRecord | None, vehicle: Vehicle) -> MaintenanceStatusSchema:
    base = {
        "rule_id": rule.id,
        "rule_name": rule.rule_name,
        "scope": rule.scope,
        "is_customized": rule.is_customized,
        "category": rule.category,
        "interval_km": rule.interval_km,
        "interval_months": rule.interval_months,
    }

    if record is None:
        return MaintenanceStatusSchema(**base, status = MaintenanceDueStatus.no_history)

    remaining_km = None
    km_status = MaintenanceDueStatus.ok
    if rule.interval_km is not None:
        remaining_km = rule.interval_km - (vehicle.mileage - record.mileage_at_service)
        km_status = _status_from_remaining(remaining_km, KM_DUE_SOON_THRESHOLD)

    remaining_days = None
    date_status = MaintenanceDueStatus.ok
    if rule.interval_months is not None:
        due_date = _add_months(record.service_date, rule.interval_months)
        remaining_days = (due_date - date.today()).days
        date_status = _status_from_remaining(remaining_days, DAYS_DUE_SOON_THRESHOLD)

    status = max(km_status, date_status, key=STATUS_SEVERITY.get)

    return MaintenanceStatusSchema(
        **base,
        last_service_date=record.service_date,
        last_mileage=record.mileage_at_service,
        last_record_id=record.id,
        remaining_km=remaining_km,
        remaining_days=remaining_days,
        status=status,      
     )

def get_maintenance_status_for_vehicle(db: Session, vehicle_id: UUID, current_user: User) -> list[MaintenanceStatusSchema]:
    vehicle = _get_vehicle_with_access(db, vehicle_id, current_user)

    # Uses the vehicle's own intervals for any default rule it has customized.
    rules = maintenance_rule_service.get_effective_rules(db, vehicle)

    return [
        _build_status(rule, maintenance_record_crud.find_latest_maintenance_record_for_rule(db, vehicle.id, rule.id), vehicle)
        for rule in rules
    ]