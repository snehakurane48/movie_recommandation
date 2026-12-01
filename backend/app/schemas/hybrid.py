"""Pydantic models for the hybrid recommendation endpoint."""

from typing import Any, List, Optional
from pydantic import BaseModel


class HybridRecommendation(BaseModel):
    internal_id: int
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    genres: Optional[List[Any]] = None
    poster_path: Optional[str] = None
    backdrop_path: Optional[str] = None
    rating_avg: Optional[float] = None
    content_score: float
    collaborative_score: float
    hybrid_score: float
    reason: str

    class Config:
        from_attributes = True
        orm_mode = True


class HybridResponse(BaseModel):
    recommendations: List[HybridRecommendation]
