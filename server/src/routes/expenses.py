from uuid import UUID
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.models.user import User
from src.schemas.expense_schema import ExpenseSchema, ExpenseCreateSchema, ExpenseUpdateSchema
from src.services import expense_service

router = APIRouter(tags=["Expenses"])

@router.post("/api/vehicles/{vehicle_id}/expenses", response_model=ExpenseSchema)
def create_expense(vehicle_id: UUID, data: ExpenseCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return expense_service.create_expense(db, vehicle_id, data, current_user)

@router.get("/api/vehicles/{vehicle_id}/expenses", response_model=list[ExpenseSchema])
def list_expenses(vehicle_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return expense_service.get_expenses_for_vehicle(db, vehicle_id, current_user)

@router.get("/api/vehicles/{vehicle_id}/expenses/{expense_id}", response_model=ExpenseSchema)
def get_expense(vehicle_id: UUID, expense_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return expense_service.get_expense(db, vehicle_id, expense_id, current_user)

@router.patch("/api/vehicles/{vehicle_id}/expenses/{expense_id}", response_model=ExpenseSchema)
def update_expense(vehicle_id: UUID, expense_id: UUID, data: ExpenseUpdateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return expense_service.update_expense(db, vehicle_id, expense_id, data, current_user)

@router.delete("/api/vehicles/{vehicle_id}/expenses/{expense_id}", response_model=dict)
def delete_expense(vehicle_id: UUID, expense_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    expense_service.delete_expense(db, vehicle_id, expense_id, current_user)
    return {"message": "Expense deleted successfully"}

@router.put("/api/vehicles/{vehicle_id}/expenses/{expense_id}/receipt", response_model=ExpenseSchema)
def upload_expense_receipt(vehicle_id: UUID, expense_id: UUID, file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return expense_service.upload_expense_receipt(db, vehicle_id, expense_id, file, current_user)

@router.delete("/api/vehicles/{vehicle_id}/expenses/{expense_id}/receipt", response_model=ExpenseSchema)
def delete_expense_receipt(vehicle_id: UUID, expense_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return expense_service.delete_expense_receipt(db, vehicle_id, expense_id, current_user)
