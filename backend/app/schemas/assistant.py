"""Pydantic schemas for MOVEWISE AI Assistant."""
from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AssistantChatRequest(BaseModel):
    module_context: Literal["sports", "infant"]
    message: str = Field(min_length=1, max_length=2000)
    context_ref_id: Optional[int] = None


class ChatMessageOut(BaseModel):
    id: int
    module_context: str
    role: str
    content: str
    provider_mode: str
    context_ref_id: Optional[int] = None
    created_at: datetime


class AssistantChatResponse(BaseModel):
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    provider_mode: str
    suggested_questions: List[str]
