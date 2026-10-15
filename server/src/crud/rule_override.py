from uuid import UUID
from sqlalchemy.orm import Session
from src.models.rule_override import VehicleRuleOverride


def find_override(db: Session, vehicle_id: UUID, rule_id: UUID) -> VehicleRuleOverride | None:
    return db.query(VehicleRuleOverride).filter(
        VehicleRuleOverride.vehicle_id == vehicle_id,
        VehicleRuleOverride.rule_id == rule_id,
    ).first()

def find_overrides_by_vehicle(db: Session, vehicle_id: UUID) -> dict[UUID, VehicleRuleOverride]:
    overrides = db.query(VehicleRuleOverride).filter(VehicleRuleOverride.vehicle_id == vehicle_id).all()
    return {override.rule_id: override for override in overrides}

def save_override(db: Session, override: VehicleRuleOverride) -> VehicleRuleOverride:
    db.add(override)
    db.commit()
    db.refresh(override)
    return override

def delete_override(db: Session, override: VehicleRuleOverride) -> None:
    db.delete(override)
    db.commit()

def delete_overrides_for_rule(db: Session, rule_id: UUID) -> None:
    db.query(VehicleRuleOverride).filter(VehicleRuleOverride.rule_id == rule_id).delete(synchronize_session=False)
