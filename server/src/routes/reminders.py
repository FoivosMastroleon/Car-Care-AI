from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.models.user import User
from src.schemas.reminder_schema import ReminderSchema
from src.services import reminder_service

router = APIRouter(tags=["Reminders"])

@router.get("/api/vehicles/{vehicle_id}/reminders", response_model=list[ReminderSchema])
def list_reminders(vehicle_id: UUID, include_dismissed: bool = Query(False, alias="includeDismissed"), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reminder_service.get_reminders_for_vehicle(db, vehicle_id, current_user, include_dismissed)

@router.patch("/api/vehicles/{vehicle_id}/reminders/{reminder_id}/dismiss", response_model=ReminderSchema)
def dismiss_reminder(vehicle_id: UUID, reminder_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reminder_service.dismiss_reminder(db, vehicle_id, reminder_id, current_user)
