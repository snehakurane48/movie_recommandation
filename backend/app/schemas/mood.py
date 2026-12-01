"""Pydantic schemas for mood detection and mood-based recommendations."""

from typing import Any, List, Optional
from pydantic import BaseModel, Field


class MoodInfo(BaseModel):
    key: str
    label: str
    genres: List[str]
    characteristics: List[str]


class MoodRequest(BaseModel):
    mood: Optional[str] = None
    text: Optional[str] = None
    limit: int = Field(default=10, ge=1, le=50)


class MoodRecommendationItem(BaseModel):
    internal_id: int
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    genres: Optional[List[Any]] = None
    poster_path: Optional[str] = None
    rating_avg: Optional[float] = None
    mood_score: float
    hybrid_score: float
    combined_score: float
    reason: str


class MoodRecommendationResponse(BaseModel):
    detected_mood: str
    confidence: float
    target_genres: List[str]
    characteristics: List[str]
    recommendations: List[MoodRecommendationItem]
