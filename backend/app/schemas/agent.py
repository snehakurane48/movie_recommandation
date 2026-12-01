"""Pydantic schemas for conversational movie agent endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    limit: int = Field(default=5, ge=1, le=20)


class AgentMovieRecommendation(BaseModel):
    internal_id: int
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    genres: Optional[List[Any]] = None
    poster_path: Optional[str] = None
    rating_avg: Optional[float] = None
    score: Optional[float] = None
    reason: str


class ChatResponse(BaseModel):
    conversation_id: int
    response: str
    extracted_preferences: Dict[str, Any]
    tool_used: str
    recommendations: List[AgentMovieRecommendation]
    explanations: List[str]


class ConversationMessageOut(BaseModel):
    id: int
    role: str
    content: str
    timestamp: datetime

    class Config:
        from_attributes = True
        orm_mode = True


class ConversationSummaryOut(BaseModel):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
        orm_mode = True


class ConversationHistoryOut(BaseModel):
    id: int
    user_id: int
    created_at: datetime
    messages: List[ConversationMessageOut]
