# backend/app/schemas/interaction.py
"""Pydantic schemas for interaction operations."""
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class InteractionType(str, Enum):
    view = "view"
    like = "like"
    dislike = "dislike"

class InteractionCreate(BaseModel):
    movie_id: int
    type: InteractionType

class InteractionRead(BaseModel):
    id: int
    user_id: int
    movie_id: int
    type: InteractionType
    timestamp: datetime

    class Config:
        orm_mode = True
