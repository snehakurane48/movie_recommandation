"""Recommendation service glue layer.

Provides simple functions ``get_similar`` and ``get_user_recs`` that the API
router calls.  The implementation delegates to ``ContentBasedRecommender``
defined in ``backend/app/recommendation/content_based.py``.
"""

from typing import List, Dict
from sqlalchemy.orm import Session

# Import the recommender – the class is lightweight and can be instantiated
# per call (it only performs DB queries).
from ..recommendation.content_based import ContentBasedRecommender

# Create a single shared instance; this avoids re‑creating the class on every
# request while keeping the implementation stateless.
_recommender = ContentBasedRecommender()


def get_similar(movie_id: int, limit: int = 10) -> List[Dict]:
    """Return ``limit`` similar movies for *movie_id*.

    The function opens a temporary DB session via the caller's dependency and
    forwards the request to the recommender.
    """
    # The caller supplies the DB session via dependency injection; we obtain it
    # from the current FastAPI request context.  To keep the signature simple we
    # expect the caller to pass a ``Session`` – the router does this.
    from ..db import SessionLocal  # lazy import to avoid circular imports
    db: Session = SessionLocal()
    try:
        return _recommender.similar_movies(db, movie_id, limit)
    finally:
        db.close()


def get_user_recs(user_id: int, limit: int = 10) -> List[Dict]:
    """Return personalized recommendations for *user_id*.

    Uses the recommender's ``user_profile_recommendations`` method.
    """
    from ..db import SessionLocal
    db: Session = SessionLocal()
    try:
        return _recommender.user_profile_recommendations(db, user_id, limit)
    finally:
        db.close()
