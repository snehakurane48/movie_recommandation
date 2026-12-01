# backend/app/models/__init__.py
"""Expose the SQLAlchemy Base and import all model classes."""
from .user import User, Base
from .movie import Movie
from .rating import Rating
from .watchlist import Watchlist
from .watched import WatchedMovie
from .interaction import Interaction
from .genre import Genre
from .conversation import Conversation, Message

__all__ = [
    "Base",
    "User",
    "Movie",
    "Rating",
    "Watchlist",
    "WatchedMovie",
    "Interaction",
    "Genre",
    "Conversation",
    "Message",
]
