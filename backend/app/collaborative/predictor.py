"""Collaborative filtering utilities for hybrid recommendations.

The implementation trains a lightweight TruncatedSVD model on the `ratings`
table. If ratings are absent or too sparse, it gracefully returns None so the
hybrid engine falls back to content-based recommendations.
"""

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from typing import Dict, Optional

from sqlalchemy.exc import OperationalError

from ..db import SessionLocal
from ..models import Rating

# Global caches populated on first training
_user_to_index: Dict[int, int] = {}
_movie_to_index: Dict[int, int] = {}
_user_factors: Optional[np.ndarray] = None
_item_factors: Optional[np.ndarray] = None
_trained: bool = False


def _train_svd(n_components: int = 20) -> None:
    """Train a TruncatedSVD model on the current ratings."""
    global _user_to_index, _movie_to_index, _user_factors, _item_factors
    db = None
    try:
        db = SessionLocal()
        rows = db.query(Rating.user_id, Rating.movie_id, Rating.rating).all()
    except OperationalError:
        return
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

    if not rows:
        return

    users = sorted({r[0] for r in rows})
    movies = sorted({r[1] for r in rows})
    if len(movies) < 2 or len(users) < 1:
        return

    _user_to_index = {uid: idx for idx, uid in enumerate(users)}
    _movie_to_index = {mid: idx for idx, mid in enumerate(movies)}

    data = []
    row_ind = []
    col_ind = []
    for uid, mid, rating in rows:
        row_ind.append(_user_to_index[uid])
        col_ind.append(_movie_to_index[mid])
        data.append(float(rating))
    rating_matrix = csr_matrix((data, (row_ind, col_ind)), shape=(len(users), len(movies)))

    effective_components = max(1, min(n_components, len(users), len(movies) - 1))
    svd = TruncatedSVD(n_components=effective_components, random_state=42)
    _user_factors = svd.fit_transform(rating_matrix)
    _item_factors = svd.components_.T


def _ensure_trained() -> None:
    """Lazy-initialize the SVD model if it hasn't been trained yet."""
    global _trained
    if not _trained:
        _train_svd()
        _trained = True


def get_collaborative_score(user_id: int, movie_id: int) -> Optional[float]:
    """Return a predicted rating (0-5) for *user_id* and *movie_id*, or None."""
    _ensure_trained()
    if _user_factors is None or _item_factors is None:
        return None
    uid_idx = _user_to_index.get(user_id)
    mid_idx = _movie_to_index.get(movie_id)
    if uid_idx is None or mid_idx is None:
        return None
    raw = float(np.dot(_user_factors[uid_idx], _item_factors[mid_idx]))
    return max(0.0, min(5.0, raw))
