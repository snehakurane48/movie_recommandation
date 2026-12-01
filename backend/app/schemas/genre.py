# backend/app/schemas/genre.py
"""Schema for genre objects returned by the API."""
from pydantic import BaseModel

class GenreOut(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True
