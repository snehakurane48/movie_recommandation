# backend/app/models/genre.py
"""Genre model – simple table to store distinct genres."""
from sqlalchemy import Column, Integer, String
from .user import Base


class Genre(Base):
    __tablename__ = "genres"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
