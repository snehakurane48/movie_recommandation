# backend/app/schemas/rating.py
"""Pydantic schemas for rating operations."""
from pydantic import BaseModel, Field
from datetime import datetime


class RatingCreate(BaseModel):
    movie_id: int
    rating: int = Field(..., ge=1, le=5)


class RatingRead(BaseModel):
    id: int
    user_id: int
    movie_id: int
    rating: int
    created_at: datetime

    class Config:
        orm_mode = True
