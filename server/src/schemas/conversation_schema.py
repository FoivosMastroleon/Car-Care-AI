from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.models.conversation import MessageRole


class ChatMessageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: MessageRole
    content: str
    created_at: datetime


class ConversationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    vehicle_id: Optional[UUID] = None
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetailSchema(ConversationSchema):
    messages: list[ChatMessageSchema]


class ChatExchangeSchema(BaseModel):
    user_message: ChatMessageSchema
    assistant_message: ChatMessageSchema


class ConversationCreateSchema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)
    vehicle_id: Optional[UUID] = None


class ChatMessageCreateSchema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)
