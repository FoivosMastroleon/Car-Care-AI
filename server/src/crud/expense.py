from uuid import UUID
from sqlalchemy.orm import Session
from src.models.expense import Expense

def find_expense_by_id(db: Session, expense_id: UUID) -> Expense | None:
    return db.query(Expense).filter(Expense.id == expense_id).first()

def find_expenses_by_vehicle(db: Session, vehicle_id: UUID) -> list[Expense]:
    return db.query(Expense).filter(Expense.vehicle_id == vehicle_id).order_by(
        Expense.date.desc(), Expense.created_at.desc()
    ).all()

def find_all_expenses(db: Session) -> list[Expense]:
    return db.query(Expense).order_by(Expense.date.desc(), Expense.created_at.desc()).all()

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