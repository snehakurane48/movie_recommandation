"""Interaction model for user actions on movies."""

from sqlalchemy import Column, Integer, ForeignKey, String, DateTime, func
from .user import Base


class Interaction(Base):
    __tablename__ = "interactions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    movie_id = Column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
