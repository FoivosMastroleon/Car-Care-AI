from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependencies.auth import get_current_user
from src.dependencies.pagination import get_pagination
from src.models.user import User
from src.schemas.pagination_schema import PageSchema, PaginationParams
from src.schemas.conversation_schema import (
    ConversationSchema,
    ConversationDetailSchema,
    ConversationCreateSchema,
    ChatMessageCreateSchema,
    ChatExchangeSchema,
)
from src.services import assistant_service

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


@router.post("/conversations", response_model=ConversationDetailSchema)
def start_conversation(data: ConversationCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return assistant_service.start_conversation(db, data, current_user)

@router.get("/conversations", response_model=PageSchema[ConversationSchema])
def list_conversations(vehicle_id: Optional[UUID] = Query(None, alias="vehicleId"), pagination: PaginationParams = Depends(get_pagination), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return assistant_service.get_conversations_page(db, current_user, pagination, vehicle_id)

@router.get("/conversations/{conversation_id}", response_model=ConversationDetailSchema)
def get_conversation(conversation_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return assistant_service.get_conversation(db, conversation_id, current_user)

@router.post("/conversations/{conversation_id}/messages", response_model=ChatExchangeSchema)
def send_message(conversation_id: UUID, data: ChatMessageCreateSchema, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    user_message, assistant_message = assistant_service.send_message(db, conversation_id, data, current_user)
    return {"user_message": user_message, "assistant_message": assistant_message}

# Deletes every conversation of the signed-in user (Settings -> "Delete all chats").
@router.delete("/conversations", response_model=dict)
def delete_all_conversations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    deleted = assistant_service.delete_all_conversations(db, current_user)
    return {"message": "Chat history deleted", "deleted": deleted}

@router.delete("/conversations/{conversation_id}", response_model=dict)
def delete_conversation(conversation_id: UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    assistant_service.delete_conversation(db, conversation_id, current_user)
    return {"message": "Conversation deleted successfully"}
