from datetime import datetime
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.conversation import ChatMessage, Conversation, MessageRole
from src.models.expense import Expense
from src.models.maintenance_record import MaintenanceRecord
from src.models.maintenance_rule import MaintenanceRule, RuleScope
from src.models.user import RoleEnum, User
from src.models.vehicle import Vehicle


def count_users(db: Session) -> int:
    return db.query(func.count(User.id)).scalar()

def count_users_since(db: Session, since: datetime) -> int:
    return db.query(func.count(User.id)).filter(User.created_at >= since).scalar()

def count_users_by_role(db: Session) -> dict[RoleEnum, int]:
    rows = db.query(User.role, func.count(User.id)).group_by(User.role).all()
    return {role: count for role, count in rows}

def count_vehicles(db: Session) -> int:
    return db.query(func.count(Vehicle.id)).scalar()

def count_maintenance_records(db: Session) -> int:
    return db.query(func.count(MaintenanceRecord.id)).scalar()

def count_expenses(db: Session) -> int:
    return db.query(func.count(Expense.id)).scalar()

def sum_expense_amount(db: Session) -> Decimal:
    return db.query(func.coalesce(func.sum(Expense.amount), 0)).scalar()

def count_rules_by_scope(db: Session, scope: RuleScope) -> int:
    return db.query(func.count(MaintenanceRule.id)).filter(MaintenanceRule.scope == scope).scalar()

def count_conversations(db: Session) -> int:
    return db.query(func.count(Conversation.id)).scalar()

def count_user_messages_since(db: Session, since: datetime) -> int:
    return db.query(func.count(ChatMessage.id)).filter(
        ChatMessage.role == MessageRole.user,
        ChatMessage.created_at >= since,
    ).scalar()
