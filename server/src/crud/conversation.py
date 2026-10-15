from uuid import UUID
from datetime import datetime

from sqlalchemy.orm import Session

from src.crud.pagination import paginate
from src.models.conversation import Conversation, ChatMessage, MessageRole
from src.schemas.pagination_schema import PaginationParams


def find_conversation_by_id(db: Session, conversation_id: UUID) -> Conversation | None:
    return db.query(Conversation).filter(Conversation.id == conversation_id).first()

def find_conversations_page_by_user(db: Session, user_id: UUID, pagination: PaginationParams, vehicle_id: UUID | None = None) -> tuple[list[Conversation], int]:
    query = db.query(Conversation).filter(Conversation.user_id == user_id)
    if vehicle_id is not None:
        query = query.filter(Conversation.vehicle_id == vehicle_id)
    return paginate(query.order_by(Conversation.updated_at.desc(), Conversation.created_at.desc()), pagination)

def count_user_messages_since(db: Session, user_id: UUID, since: datetime) -> int:
    return db.query(ChatMessage).join(Conversation).filter(
        Conversation.user_id == user_id,
        ChatMessage.role == MessageRole.user,
        ChatMessage.created_at >= since,
    ).count()

def create_conversation(db: Session, conversation: Conversation) -> Conversation:
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation

def update_conversation(db: Session, conversation: Conversation) -> Conversation:
    db.commit()
    db.refresh(conversation)
    return conversation

def delete_conversation(db: Session, conversation: Conversation) -> None:
    db.delete(conversation)
    db.commit()
