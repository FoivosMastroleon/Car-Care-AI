from uuid import UUID
from datetime import datetime

from sqlalchemy import select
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

def _delete_conversations(db: Session, conversation_ids) -> int:
    # A bulk delete skips the ORM cascade, so the messages go first, then the conversations.
    db.query(ChatMessage).filter(ChatMessage.conversation_id.in_(conversation_ids)).delete(synchronize_session=False)
    deleted = db.query(Conversation).filter(Conversation.id.in_(conversation_ids)).delete(synchronize_session=False)
    db.commit()
    return deleted

def delete_conversations_updated_before(db: Session, before: datetime) -> int:
    return _delete_conversations(db, select(Conversation.id).where(Conversation.updated_at < before))

def delete_conversations_by_user(db: Session, user_id: UUID) -> int:
    return _delete_conversations(db, select(Conversation.id).where(Conversation.user_id == user_id))
