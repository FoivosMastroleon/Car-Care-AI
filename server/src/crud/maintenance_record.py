from uuid import UUID
from sqlalchemy.orm import Session
from src.crud.pagination import paginate
from src.models.maintenance_record import MaintenanceRecord
from src.schemas.pagination_schema import PaginationParams

def find_maintenance_record_by_id(db: Session, maintenance_record_id: UUID) -> MaintenanceRecord | None:
    return db.query(MaintenanceRecord).filter(MaintenanceRecord.id == maintenance_record_id).first()

def find_maintenance_records_page_by_vehicle(db: Session, vehicle_id: UUID, pagination: PaginationParams) -> tuple[list[MaintenanceRecord], int]:
    query = db.query(MaintenanceRecord).filter(MaintenanceRecord.vehicle_id == vehicle_id).order_by(
        MaintenanceRecord.service_date.desc(), MaintenanceRecord.created_at.desc()
    )
    return paginate(query, pagination)

def find_maintenance_records_page(db: Session, pagination: PaginationParams) -> tuple[list[MaintenanceRecord], int]:
    query = db.query(MaintenanceRecord).order_by(MaintenanceRecord.service_date.desc(), MaintenanceRecord.created_at.desc())
    return paginate(query, pagination)

def find_latest_maintenance_record_for_rule(db: Session, vehicle_id: UUID, rule_id: UUID) -> MaintenanceRecord | None:
    return db.query(MaintenanceRecord).filter(
        MaintenanceRecord.vehicle_id == vehicle_id,
        MaintenanceRecord.rule_id == rule_id,
    ).order_by(MaintenanceRecord.service_date.desc(), MaintenanceRecord.created_at.desc()).first()

def unlink_rule_from_maintenance_records(db:Session, rule_id: UUID) -> None:
    db.query(MaintenanceRecord).filter(MaintenanceRecord.rule_id == rule_id).update({MaintenanceRecord.rule_id: None})

def create_maintenance_record(db:Session, maintenance_record: MaintenanceRecord) -> MaintenanceRecord:
    db.add(maintenance_record)
    db.commit()
    db.refresh(maintenance_record)
    return maintenance_record

def update_maintenance_record(db:Session, maintenance_record: MaintenanceRecord) -> MaintenanceRecord:
    db.commit()
    db.refresh(maintenance_record)
    return maintenance_record


def delete_maintenance_record(db:Session, maintenance_record: MaintenanceRecord) -> None:
    db.delete(maintenance_record)
    db.commit()