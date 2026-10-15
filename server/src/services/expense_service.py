from uuid import UUID
from decimal import Decimal
from fastapi import UploadFile
from sqlalchemy.orm import Session

from src.crud import expense as expense_crud
from src.crud import maintenance_record as maintenance_record_crud
from src.crud import vehicle as vehicle_crud
from src.models.expense import Expense
from src.models.user import User, RoleEnum
from src.models.vehicle import Vehicle
from src.schemas.expense_schema import ExpenseCreateSchema, ExpenseUpdateSchema, ExpenseCategoryTotalSchema, ExpenseSummarySchema
from src.schemas.pagination_schema import PaginationParams, build_page

CENTS = Decimal("0.01")
from src.utils.app_error import BadRequestError, ForbiddenError, NotFoundError
from src.utils.cloudinary_upload import DOCUMENT_TYPES, upload_file, delete_file


def _get_vehicle_with_access(db: Session, vehicle_id: UUID, current_user: User) -> Vehicle:
    vehicle = vehicle_crud.find_vehicle_by_id(db, vehicle_id)
    if not vehicle:
        raise NotFoundError("Vehicle not found")
    if current_user.role != RoleEnum.admin and vehicle.owner_id != current_user.id:
        raise ForbiddenError("You do not have permission to access the expenses of this vehicle")
    return vehicle

def _get_expense_for_vehicle(db: Session, vehicle_id: UUID, expense_id: UUID, current_user: User) -> Expense:
    _get_vehicle_with_access(db, vehicle_id, current_user)
    expense = expense_crud.find_expense_by_id(db, expense_id)
    if not expense or expense.vehicle_id != vehicle_id:
        raise NotFoundError("Expense not found")
    return expense


def _validate_record_for_vehicle(db: Session, record_id: UUID, vehicle_id: UUID) -> None:
    record = maintenance_record_crud.find_maintenance_record_by_id(db, record_id)
    if not record:
        raise NotFoundError("Maintenance record not found")
    if record.vehicle_id != vehicle_id:
        raise BadRequestError("The maintenance record does not belong to the specified vehicle")

def create_expense(db: Session, vehicle_id: UUID, data: ExpenseCreateSchema, current_user: User) -> Expense:
    _get_vehicle_with_access(db, vehicle_id, current_user)
    if data.maintenance_record_id is not None:
        _validate_record_for_vehicle(db, data.maintenance_record_id, vehicle_id)

    expense = Expense(vehicle_id=vehicle_id, **data.model_dump())
    return expense_crud.create_expense(db, expense)

def get_expenses_page_for_vehicle(db: Session, vehicle_id: UUID, pagination: PaginationParams, current_user: User) -> dict:
    _get_vehicle_with_access(db, vehicle_id, current_user)
    expenses, total = expense_crud.find_expenses_page_by_vehicle(db, vehicle_id, pagination)
    return build_page(expenses, total, pagination)

def get_expense_summary(db: Session, vehicle_id: UUID, current_user: User) -> ExpenseSummarySchema:
    _get_vehicle_with_access(db, vehicle_id, current_user)
    rows = expense_crud.sum_expenses_by_category(db, vehicle_id)
    by_category = sorted(
        (ExpenseCategoryTotalSchema(category=category, total=total.quantize(CENTS), count=count) for category, total, count in rows),
        key=lambda item: item.total,
        reverse=True,
    )
    return ExpenseSummarySchema(
        total=sum((item.total for item in by_category), Decimal("0")).quantize(CENTS),
        count=sum(item.count for item in by_category),
        by_category=by_category,
    )

def get_expense(db: Session, vehicle_id: UUID, expense_id: UUID, current_user: User) -> Expense:
    return _get_expense_for_vehicle(db, vehicle_id, expense_id, current_user)

def update_expense(db: Session, vehicle_id: UUID, expense_id: UUID, data: ExpenseUpdateSchema, current_user: User) -> Expense:
    expense = _get_expense_for_vehicle(db, vehicle_id, expense_id, current_user)
    updates = data.model_dump(exclude_unset=True)

    if updates.get("maintenance_record_id") is not None:
        _validate_record_for_vehicle(db, updates["maintenance_record_id"], vehicle_id)

    for field, value in updates.items():
        setattr(expense, field, value)

    return expense_crud.update_expense(db, expense)

def delete_expense(db: Session, vehicle_id: UUID, expense_id: UUID, current_user: User) -> None:
    expense = _get_expense_for_vehicle(db, vehicle_id, expense_id, current_user)
    receipt_public_id = expense.receipt_public_id
    expense_crud.delete_expense(db, expense)

    if receipt_public_id:
        delete_file(receipt_public_id)

def upload_expense_receipt(db: Session, vehicle_id: UUID, expense_id: UUID, file: UploadFile, current_user: User) -> Expense:
    expense = _get_expense_for_vehicle(db, vehicle_id, expense_id, current_user)
    uploaded = upload_file(file, "expenses", DOCUMENT_TYPES)

    old_public_id = expense.receipt_public_id
    expense.receipt_url = uploaded.url
    expense.receipt_public_id = uploaded.public_id
    expense = expense_crud.update_expense(db, expense)

    if old_public_id:
        delete_file(old_public_id)
    return expense

def delete_expense_receipt(db: Session, vehicle_id: UUID, expense_id: UUID, current_user: User) -> Expense:
    expense = _get_expense_for_vehicle(db, vehicle_id, expense_id, current_user)
    if not expense.receipt_public_id:
        raise NotFoundError("This expense has no receipt")

    old_public_id = expense.receipt_public_id
    expense.receipt_url = None
    expense.receipt_public_id = None
    expense = expense_crud.update_expense(db, expense)

    delete_file(old_public_id)
    return expense

def get_expenses_page(db: Session, pagination: PaginationParams) -> dict:
    expenses, total = expense_crud.find_expenses_page(db, pagination)
    return build_page(expenses, total, pagination)
