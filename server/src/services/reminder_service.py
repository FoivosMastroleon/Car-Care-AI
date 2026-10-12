from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from src.crud import reminder as reminder_crud
from src.models.reminder import Reminder, ReminderStatus
from src.crud import vehicle as vehicle_crud
from src.crud import reminder as reminder_crud
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.utils.app_error import BadRequestError, ForbiddenError, NotFoundError
from src.schemas.maintenance_status_schema import MaintenanceDueStatus
from src.services import maintenance_status_service


STATUS_SEVERITY = {
    ReminderStatus.due_soon: 0,
    ReminderStatus.overdue: 1,
}

DUE_STATUSES = {MaintenanceDueStatus.due_soon, MaintenanceDueStatus.overdue}

def _get_vehicle_with_access(db: Session, vehicle_id: UUID, current_user: User) -> Vehicle:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to access the reminders of this vehicle")
    return vehicle

def _create_reminder(db: Session, vehicle_id: UUID, rule_id: UUID, status: ReminderStatus, baseline_record_id: UUID) -> None:
    reminder = Reminder(
        vehicle_id=vehicle_id,
        maintenance_rule_id=rule_id,
        status=status,
        baseline_record_id=baseline_record_id,
    )
    reminder_crud.create_reminder(db, reminder)

def get_reminders_for_vehicle(db: Session, vehicle_id: UUID, current_user: User, include_dismissed: bool) -> list[Reminder]:
    _get_vehicle_with_access(db, vehicle_id, current_user)
    _sync_reminders_for_vehicle(db, vehicle_id, current_user)
    return reminder_crud.find_reminders_by_vehicle(db, vehicle_id, include_dismissed)


def dismiss_reminder(db: Session, vehicle_id: UUID, reminder_id: UUID, current_user: User) -> Reminder:
    _get_vehicle_with_access(db, vehicle_id, current_user)

    reminder = reminder_crud.find_reminder_by_id(db, reminder_id)
    if not reminder or reminder.vehicle_id != vehicle_id:
        raise NotFoundError("Reminder not found")
    if reminder.dismissed:
        raise BadRequestError("Reminder already dismissed")

    reminder.dismissed = True
    reminder.dismissed_by_user = True
    reminder.dismissed_at = datetime.now(timezone.utc)
    return reminder_crud.update_reminder(db, reminder)    


def _sync_reminders_for_vehicle(db: Session, vehicle_id: UUID, current_user: User) -> None:
    statuses = maintenance_status_service.get_maintenance_status_for_vehicle(db, vehicle_id, current_user)

    for rule_status in statuses:
        latest = reminder_crud.find_latest_reminder_by_vehicle_and_rule(db, vehicle_id, rule_status.rule_id)

        if rule_status.status not in DUE_STATUSES:
            if latest and not latest.dismissed:
                latest.dismissed = True
                latest.dismissed_at = datetime.now(timezone.utc)
                reminder_crud.update_reminder(db, latest)
            continue

        new_status = ReminderStatus(rule_status.status.value)

        if latest is None:
            _create_reminder(db, vehicle_id, rule_status.rule_id, new_status, rule_status.last_record_id)
            continue

        is_escalation = STATUS_SEVERITY[new_status] > STATUS_SEVERITY[latest.status]

        if not latest.dismissed:
            if is_escalation:
                latest.status = new_status
                reminder_crud.update_reminder(db, latest)
            continue

        is_new_cycle = latest.baseline_record_id != rule_status.last_record_id
        was_auto_dismissed = not latest.dismissed_by_user
        if is_new_cycle or is_escalation or was_auto_dismissed:
            _create_reminder(db, vehicle_id, rule_status.rule_id, new_status, rule_status.last_record_id)

