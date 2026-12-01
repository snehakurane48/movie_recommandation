"""WatchedMovie model for tracking movies a user has watched."""

from sqlalchemy import Column, Integer, ForeignKey, DateTime, UniqueConstraint, func
from sqlalchemy.orm import relationship
from .user import Base


class WatchedMovie(Base):
    __tablename__ = "watched_movies"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    movie_id = Column(Integer, ForeignKey("movies.id", ondelete="CASCADE"), nullable=False, index=True)
    watched_at = Column(DateTime(timezone=True), server_default=func.now())

    movie = relationship("Movie")
    __table_args__ = (UniqueConstraint("user_id", "movie_id", name="uq_watched_user_movie"),)
