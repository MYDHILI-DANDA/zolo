"""AI Assistant router (/assistant) with strict sports vs infant context isolation."""
from typing import List, Literal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.assistant.service import (
    INFANT_SUGGESTED_QUESTIONS,
    SPORTS_SUGGESTED_QUESTIONS,
    generate_assistant_reply,
)
from app.auth.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import ChatMessage, User
from app.schemas.assistant import AssistantChatRequest, AssistantChatResponse, ChatMessageOut

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


def _validate_module_access(module_context: str, user: User) -> None:
    role = user.role.name if user.role else ""
    if module_context == "infant" and role in ("sports_user", "sports_physio"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sports-only roles cannot access Infant Development assistant context.",
        )
    if module_context == "sports" and role in ("parent", "infant_clinician"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Infant-only roles cannot access Sports Movement assistant context.",
        )


@router.get("/history", response_model=List[ChatMessageOut])
def get_chat_history(
    module_context: Literal["sports", "infant"] = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _validate_module_access(module_context, current_user)
    return (
        db.query(ChatMessage)
        .filter(
            ChatMessage.user_id == current_user.id,
            ChatMessage.module_context == module_context,
        )
        .order_by(ChatMessage.created_at.asc())
        .limit(100)
        .all()
    )


@router.get("/suggestions")
def get_suggested_questions(
    module_context: Literal["sports", "infant"] = Query(...),
    current_user: User = Depends(get_current_user),
):
    _validate_module_access(module_context, current_user)
    return {
        "module_context": module_context,
        "suggested_questions": (
            SPORTS_SUGGESTED_QUESTIONS if module_context == "sports" else INFANT_SUGGESTED_QUESTIONS
        ),
    }


@router.post("/chat", response_model=AssistantChatResponse)
async def chat_with_assistant(
    payload: AssistantChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _validate_module_access(payload.module_context, current_user)

    user_msg = ChatMessage(
        user_id=current_user.id,
        module_context=payload.module_context,
        role="user",
        content=payload.message.strip(),
        provider_mode="user",
        context_ref_id=payload.context_ref_id,
    )
    db.add(user_msg)
    db.flush()

    reply_text, provider_mode, suggestions = await generate_assistant_reply(
        module_context=payload.module_context,
        message=payload.message.strip(),
        user=current_user,
        db=db,
        context_ref_id=payload.context_ref_id,
    )

    assistant_msg = ChatMessage(
        user_id=current_user.id,
        module_context=payload.module_context,
        role="assistant",
        content=reply_text,
        provider_mode=provider_mode,
        context_ref_id=payload.context_ref_id,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return AssistantChatResponse(
        user_message=ChatMessageOut.model_validate(user_msg, from_attributes=True),
        assistant_message=ChatMessageOut.model_validate(assistant_msg, from_attributes=True),
        provider_mode=provider_mode,
        suggested_questions=suggestions,
    )


@router.delete("/history")
def clear_chat_history(
    module_context: Literal["sports", "infant"] = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _validate_module_access(module_context, current_user)
    deleted = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.user_id == current_user.id,
            ChatMessage.module_context == module_context,
        )
        .delete()
    )
    db.commit()
    return {"deleted": deleted}
