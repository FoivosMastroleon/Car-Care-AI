from uuid import UUID
from sqlalchemy import or_
from sqlalchemy.orm import Session
from src.models.maintenance_rule import MaintenanceRule, RuleScope

def find_maintenance_rule_by_id(db: Session, maintenance_rule_id: UUID) -> MaintenanceRule | None:
    return db.query(MaintenanceRule).filter(MaintenanceRule.id == maintenance_rule_id).first()

def find_all_maintenance_rules(db:Session, scope: RuleScope | None = None) -> list[MaintenanceRule]:
    query = db.query(MaintenanceRule)
    if scope is not None:
        query = query.filter(MaintenanceRule.scope == scope)
    return query.order_by(MaintenanceRule.scope, MaintenanceRule.created_at.desc()).all()

def find_all_system_maintenance_rules(db:Session) -> list[MaintenanceRule]:
    return db.query(MaintenanceRule).filter(MaintenanceRule.scope == RuleScope.system).all()

def find_custom_maintenance_rules(db:Session, vehicle_id:UUID) -> list[MaintenanceRule]:
    return db.query(MaintenanceRule).filter(MaintenanceRule.scope == RuleScope.custom, MaintenanceRule.vehicle_id == vehicle_id,
    ).all()

def find_applicable_system_maintenance_rules(db:Session, fuel_type: str ) -> list[MaintenanceRule]:
    return db.query(MaintenanceRule).filter(
        MaintenanceRule.scope == RuleScope.system,
        or_(MaintenanceRule.fuel_type.is_(None), MaintenanceRule.fuel_type == fuel_type),
        ).all()
    
def create_maintenance_rule(db:Session, maintenance_rule: MaintenanceRule) -> MaintenanceRule:
    db.add(maintenance_rule)
    db.commit()
    db.refresh(maintenance_rule)
    return maintenance_rule

def update_maintenance_rule(db:Session, maintenance_rule: MaintenanceRule) -> MaintenanceRule:
    db.commit()
    db.refresh(maintenance_rule)
    return maintenance_rule

def delete_maintenance_rule(db:Session, maintenance_rule: MaintenanceRule) -> None:
    db.delete(maintenance_rule)
    db.commit()

