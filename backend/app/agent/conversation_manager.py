"""Conversation memory persistence with strict user isolation."""

from typing import List, Optional
from sqlalchemy.orm import Session

from ..models import Conversation, Message


class ConversationNotFoundError(LookupError):
    """Raised when a conversation does not exist or belongs to another user."""


def get_or_create_conversation(
    db: Session, user_id: int, conversation_id: Optional[int] = None
) -> Conversation:
    if conversation_id is not None:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
            .first()
        )
        if not conv:
            raise ConversationNotFoundError("Conversation not found")
        return conv

    conv = Conversation(user_id=user_id)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def get_history(db: Session, user_id: int, conversation_id: int) -> List[Message]:
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .first()
    )
    if not conv:
        raise ConversationNotFoundError("Conversation not found")
    return (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.timestamp.asc(), Message.id.asc())
        .all()
    )


def add_message(db: Session, conversation_id: int, role: str, content: str) -> Message:
    msg = Message(conversation_id=conversation_id, role=role, content=content)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def list_user_conversations(db: Session, user_id: int) -> List[Conversation]:
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .all()
    )
