"""Conversational AI movie agent endpoints."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..agent.agent import process_chat_message
from ..agent.conversation_manager import (
    ConversationNotFoundError,
    get_history,
    get_or_create_conversation,
    list_user_conversations,
)
from ..schemas.agent import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryOut,
    ConversationSummaryOut,
)
from .dependencies import get_current_user, get_db

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat_with_agent(
    payload: ChatRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cleaned = (payload.message or "").strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message must not be empty",
        )
    try:
        return process_chat_message(
            db=db,
            user_id=current_user.id,
            message=cleaned,
            conversation_id=payload.conversation_id,
            limit=payload.limit,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/conversations", response_model=List[ConversationSummaryOut])
def get_conversations(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_user_conversations(db, user_id=current_user.id)


@router.get("/conversations/{conversation_id}", response_model=ConversationHistoryOut)
def get_conversation_history(
    conversation_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        conv = get_or_create_conversation(
            db, user_id=current_user.id, conversation_id=conversation_id
        )
        messages = get_history(db, user_id=current_user.id, conversation_id=conv.id)
        return ConversationHistoryOut(
            id=conv.id,
            user_id=conv.user_id,
            created_at=conv.created_at,
            messages=messages,
        )
    except ConversationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
