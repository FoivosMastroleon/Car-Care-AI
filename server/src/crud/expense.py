from uuid import UUID
from decimal import Decimal
from sqlalchemy import func
from sqlalchemy.orm import Session
from src.crud.pagination import paginate
from src.models.expense import Expense, ExpenseCategory
from src.schemas.pagination_schema import PaginationParams

def find_expense_by_id(db: Session, expense_id: UUID) -> Expense | None:
    return db.query(Expense).filter(Expense.id == expense_id).first()

def find_expenses_by_vehicle(db: Session, vehicle_id: UUID) -> list[Expense]:
    return db.query(Expense).filter(Expense.vehicle_id == vehicle_id).order_by(
        Expense.date.desc(), Expense.created_at.desc()
    ).all()

def find_expenses_page_by_vehicle(db: Session, vehicle_id: UUID, pagination: PaginationParams) -> tuple[list[Expense], int]:
    query = db.query(Expense).filter(Expense.vehicle_id == vehicle_id).order_by(Expense.date.desc(), Expense.created_at.desc())
    return paginate(query, pagination)

def sum_expenses_by_category(db: Session, vehicle_id: UUID) -> list[tuple[ExpenseCategory, Decimal, int]]:
    rows = db.query(Expense.category, func.sum(Expense.amount), func.count(Expense.id)).filter(
        Expense.vehicle_id == vehicle_id
    ).group_by(Expense.category).all()
    return [(category, Decimal(total), count) for category, total, count in rows]

def find_expenses_page(db: Session, pagination: PaginationParams) -> tuple[list[Expense], int]:
    query = db.query(Expense).order_by(Expense.date.desc(), Expense.created_at.desc())
    return paginate(query, pagination)

def unlink_maintenance_record_from_expenses(db: Session, maintenance_record_id: UUID) -> None:
    db.query(Expense).filter(Expense.maintenance_record_id == maintenance_record_id).update({Expense.maintenance_record_id: None})  


def find_auto_expenses_for_record(db: Session, maintenance_record_id: UUID) -> list[Expense]:
    return db.query(Expense).filter(
        Expense.maintenance_record_id == maintenance_record_id,
        Expense.created_from_record.is_(True),
    ).all()

def delete_auto_expenses_for_record(db: Session, maintenance_record_id: UUID) -> None:
    db.query(Expense).filter(
        Expense.maintenance_record_id == maintenance_record_id,
        Expense.created_from_record.is_(True),
    ).delete()


def create_expense(db: Session, expense: Expense) -> Expense:
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

def update_expense(db: Session, expense: Expense) -> Expense:
    db.commit()
    db.refresh(expense)
    return expense

def delete_expense(db: Session, expense: Expense) -> None:
    db.delete(expense)
    db.commit()