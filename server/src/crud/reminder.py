from uuid import UUID
from sqlalchemy.orm import Session
from src.models.reminder import Reminder

def find_reminder_by_id(db: Session, reminder_id: UUID) -> Reminder | None:
    return db.query(Reminder).filter(Reminder.id == reminder_id).first()

def find_latest_reminder_by_vehicle_and_rule(db: Session, vehicle_id: UUID, rule_id: UUID) -> Reminder | None:
    return db.query(Reminder).filter(
        Reminder.vehicle_id == vehicle_id,
        Reminder.maintenance_rule_id == rule_id,
    ).order_by(Reminder.created_at.desc()).first()

def find_reminders_by_vehicle(db: Session, vehicle_id: UUID, include_dismissed: bool) -> list[Reminder]:
    query = db.query(Reminder).filter(Reminder.vehicle_id == vehicle_id)
    if not include_dismissed:
        query = query.filter(Reminder.dismissed == False)
    return query.order_by(Reminder.created_at.desc()).all()

def delete_reminders_for_rule(db: Session, rule_id: UUID) -> None:
    db.query(Reminder).filter(Reminder.maintenance_rule_id == rule_id).delete()

def delete_reminders_for_record(db: Session, record_id: UUID) -> None:
    db.query(Reminder).filter(Reminder.baseline_record_id == record_id).delete()

def create_reminder(db: Session, reminder: Reminder) -> Reminder:
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder

def update_reminder(db: Session, reminder: Reminder) -> Reminder:
    db.commit()
    db.refresh(reminder)
    return reminder
