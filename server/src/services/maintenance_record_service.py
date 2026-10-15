from uuid import UUID
from datetime import date

from fastapi import UploadFile
from sqlalchemy.orm import Session

from src.crud import maintenance_record as maintenance_record_crud
from src.crud import maintenance_rule as maintenance_rule_crud
from src.crud import vehicle as vehicle_crud
from src.crud import expense as expense_crud
from src.crud import reminder as reminder_crud
from src.models.expense import Expense, ExpenseCategory
from src.models.maintenance_record import MaintenanceRecord
from src.models.maintenance_rule import RuleScope
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.schemas.maintenance_record_schema import MaintenanceRecordCreateSchema, MaintenanceRecordUpdateSchema
from src.schemas.pagination_schema import PaginationParams, build_page
from src.utils.app_error import BadRequestError, ForbiddenError, NotFoundError
from src.utils.cloudinary_upload import DOCUMENT_TYPES, upload_file, delete_file

def _get_vehicle_or_404(db:Session, vehicle_id: UUID) -> Vehicle:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    return vehicle

def _check_vehicle_access(vehicle: Vehicle, current_user: User) -> None:
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to access the records of this vehicle")

def _get_record_with_access(db: Session, record_id: UUID, current_user: User) -> MaintenanceRecord:
    record = maintenance_record_crud.find_maintenance_record_by_id(db, record_id)
    if not record:
        raise NotFoundError("Maintenance record not found")
    _check_vehicle_access(record.vehicle, current_user)
    return record

def _validate_rule_for_vehicle(db: Session, rule_id: UUID, vehicle: Vehicle) -> None:
    rule = maintenance_rule_crud.find_maintenance_rule_by_id(db, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")

    if rule.scope == RuleScope.system:
        if rule.fuel_type is not None and rule.fuel_type != vehicle.fuel_type:
            raise BadRequestError("This rule is not applicable to this vehicle")
    elif rule.vehicle_id != vehicle.id:
        raise NotFoundError("Rule not found")


def _validate_service_date(service_date: date) -> None:
    if service_date > date.today():
        raise BadRequestError("The date of service cannot be a future date")

def _sync_vehicle_mileage(vehicle: Vehicle, mileage_at_service: int) -> None:
    if mileage_at_service > vehicle.mileage:
        vehicle.mileage = mileage_at_service    

def create_maintenance_record(db: Session, vehicle_id: UUID, data: MaintenanceRecordCreateSchema, current_user: User) -> MaintenanceRecord:
    vehicle = _get_vehicle_or_404(db, vehicle_id)
    _check_vehicle_access(vehicle, current_user)

    if data.rule_id is not None:
        _validate_rule_for_vehicle(db, data.rule_id, vehicle)
    _validate_service_date(data.service_date)

    record = MaintenanceRecord(vehicle_id=vehicle_id, **data.model_dump())
    _sync_vehicle_mileage(vehicle, data.mileage_at_service)
    record = maintenance_record_crud.create_maintenance_record(db, record)

    if record.cost:
        expense = Expense(
            vehicle_id=vehicle_id,
            maintenance_record_id=record.id,
            category=ExpenseCategory.maintenance,
            amount=record.cost,
            date=record.service_date,
            description=record.title,
            created_from_record=True,
        )
        expense_crud.create_expense(db, expense)

    return record

def get_maintenance_records_page_for_vehicle(db: Session, vehicle_id: UUID, pagination: PaginationParams, current_user: User) -> dict:
    vehicle = _get_vehicle_or_404(db, vehicle_id)
    _check_vehicle_access(vehicle, current_user)
    records, total = maintenance_record_crud.find_maintenance_records_page_by_vehicle(db, vehicle_id, pagination)
    return build_page(records, total, pagination)


def get_maintenance_record(db: Session, record_id: UUID, current_user: User) -> MaintenanceRecord:
    return _get_record_with_access(db, record_id, current_user)


def update_maintenance_record(db: Session, record_id: UUID, data: MaintenanceRecordUpdateSchema, current_user: User) -> MaintenanceRecord:
    record = _get_record_with_access(db, record_id, current_user)
    updates = data.model_dump(exclude_unset=True)

    if updates.get("rule_id") is not None:
        _validate_rule_for_vehicle(db, updates["rule_id"], record.vehicle)
    if updates.get("service_date") is not None:
        _validate_service_date(updates["service_date"])

    for field, value in updates.items():
        setattr(record, field, value)

    if updates.get("mileage_at_service") is not None:
        _sync_vehicle_mileage(record.vehicle, updates["mileage_at_service"])

    return maintenance_record_crud.update_maintenance_record(db, record)

def delete_maintenance_record(db: Session, record_id: UUID, current_user: User) -> None:
    record = _get_record_with_access(db, record_id, current_user)

    auto_expenses = expense_crud.find_auto_expenses_for_record(db, record.id)
    public_ids = [record.receipt_public_id] + [expense.receipt_public_id for expense in auto_expenses]

    expense_crud.delete_auto_expenses_for_record(db, record.id)
    expense_crud.unlink_maintenance_record_from_expenses(db, record.id)
    reminder_crud.delete_reminders_for_record(db, record.id)
    maintenance_record_crud.delete_maintenance_record(db, record)

    for public_id in public_ids:
        if public_id:
            delete_file(public_id)

def upload_maintenance_record_receipt(db: Session, record_id: UUID, file: UploadFile, current_user: User) -> MaintenanceRecord:
    record = _get_record_with_access(db, record_id, current_user)
    uploaded = upload_file(file, "maintenance-records", DOCUMENT_TYPES)

    old_public_id = record.receipt_public_id
    record.receipt_url = uploaded.url
    record.receipt_public_id = uploaded.public_id
    record = maintenance_record_crud.update_maintenance_record(db, record)

    if old_public_id:
        delete_file(old_public_id)
    return record

def delete_maintenance_record_receipt(db: Session, record_id: UUID, current_user: User) -> MaintenanceRecord:
    record = _get_record_with_access(db, record_id, current_user)
    if not record.receipt_public_id:
        raise NotFoundError("This maintenance record has no receipt")

    old_public_id = record.receipt_public_id
    record.receipt_url = None
    record.receipt_public_id = None
    record = maintenance_record_crud.update_maintenance_record(db, record)

    delete_file(old_public_id)
    return record

def get_maintenance_records_page(db: Session, pagination: PaginationParams) -> dict:
    records, total = maintenance_record_crud.find_maintenance_records_page(db, pagination)
    return build_page(records, total, pagination)


