# backend/app/schemas/watched.py
"""Pydantic schemas for watched movie operations."""
from typing import Any, List, Optional
from datetime import datetime
from pydantic import BaseModel


class WatchedMovieSummary(BaseModel):
    id: int
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    rating_avg: Optional[float] = None
    poster_path: Optional[str] = None
    genres: Optional[List[Any]] = None

    class Config:
        from_attributes = True
        orm_mode = True


class WatchedCreate(BaseModel):
    movie_id: int


class WatchedRead(BaseModel):
    id: int
    user_id: int
    movie_id: int
    watched_at: datetime
    movie: Optional[WatchedMovieSummary] = None

    class Config:
        from_attributes = True
        orm_mode = True
