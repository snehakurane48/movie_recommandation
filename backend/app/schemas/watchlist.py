# backend/app/schemas/watchlist.py
"""Pydantic schemas for watchlist operations."""
from typing import Any, List, Optional
from datetime import datetime
from pydantic import BaseModel


class WatchlistMovieSummary(BaseModel):
    id: int
    title: str
    release_date: Optional[str] = None
    rating_avg: Optional[float] = None
    poster_path: Optional[str] = None
    genres: Optional[List[Any]] = None

    class Config:
        from_attributes = True
        orm_mode = True


class WatchlistCreate(BaseModel):
    movie_id: int


class WatchlistRead(BaseModel):
    id: int
    user_id: int
    movie_id: int
    added_at: datetime
    movie: Optional[WatchlistMovieSummary] = None

    class Config:
        from_attributes = True
        orm_mode = True
