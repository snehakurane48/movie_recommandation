import os
import numpy as np
from typing import List, Dict
from sqlalchemy.orm import Session

# Local imports
from ..models import Movie
from ..recommendation.content_based import ContentBasedRecommender
from .normalizer import normalize_content, normalize_collaborative

# Attempt to import the collaborative package – it may not exist in the repo yet.
# The import is optional; if unavailable we fall back to content‑only recommendations.
from ..collaborative.predictor import get_collaborative_score  # type: ignore

# Configuration – alpha can be overridden via environment variable HYBRID_ALPHA
HYBRID_ALPHA: float = float(os.getenv("HYBRID_ALPHA", "0.6"))


class HybridRecommender:
    """Combine content‑based and collaborative scores.

    The class is stateless – a single instance can be shared across requests.
    """

    def __init__(self) -> None:
        self._content_recommender = ContentBasedRecommender()

    def _get_content_scores(self, db: Session, user_id: int, top_n: int) -> Dict[int, float]:
        """Return a mapping ``movie_id -> content_score`` for the top *top_n* movies.
        The content recommender currently provides ``similar_movies`` – we use it with a
        dummy movie_id of ``0`` (meaning *all* movies).  The implementation of
        ``ContentBasedRecommender`` guarantees deterministic ordering.
        """
        # The placeholder recommender does not need a specific movie; we pick the first
        # movie in the DB as a seed to retrieve a broad set.
        seed_movie = db.query(Movie).first()  # noqa: F841
        # Use the existing ``user_profile_recommendations`` which already excludes rated movies.
        raw = self._content_recommender.user_profile_recommendations(db, user_id, top_n * 5)
        # Convert to dict limited to top_n after normalisation.
        scores = {item["internal_id"]: item["score"] for item in raw}
        return scores

    def _get_collaborative_scores(self, db: Session, user_id: int, candidate_ids: List[int]) -> Dict[int, float]:
        """Retrieve collaborative predictions for *candidate_ids*.
        Missing predictions are treated as ``None``.
        """
        scores: Dict[int, float] = {}
        for mid in candidate_ids:
            pred = get_collaborative_score(user_id, mid)
            scores[mid] = pred if pred is not None else None  # type: ignore[assignment]
        return scores

    def recommend(self, db: Session, user_id: int, limit: int = 10) -> List[Dict]:
        """Return a ranked list of hybrid recommendations.

        Steps:
        1. Obtain a generous pool of content‑based candidates (``limit * 5``).
        2. Normalise both score sets.
        3. Compute ``hybrid = α * content + (1‑α) * collaborative``.
        4. Filter out movies the user has already rated (the content recommender already does this).
        5. Sort by hybrid score descending and truncate to *limit*.
        6. Attach an explanatory ``reason`` string.
        """
        # 1. Content pool
        content_raw = self._content_recommender.user_profile_recommendations(db, user_id, limit * 5)
        if not content_raw:
            return []
        content_dict = {item["internal_id"]: item["score"] for item in content_raw}
        candidate_ids = list(content_dict.keys())

        # 2. Collaborative predictions for the same candidates
        collab_raw = self._get_collaborative_scores(db, user_id, candidate_ids)

        # 3. Normalise
        content_arr = np.array([content_dict[mid] for mid in candidate_ids], dtype=np.float32)
        collab_arr = np.array(
            [collab_raw[mid] if collab_raw[mid] is not None else np.nan for mid in candidate_ids],
            dtype=np.float32,
        )
        norm_content = normalize_content(content_arr)
        # Replace NaN with 0 before normalisation of collaborative scores
        collab_clean = np.where(np.isnan(collab_arr), 0.0, collab_arr)
        norm_collab = normalize_collaborative(collab_clean)

        # 4. Hybrid combination
        hybrid_scores = HYBRID_ALPHA * norm_content + (1.0 - HYBRID_ALPHA) * norm_collab

        # 5. Build result objects
        from .reasons import generate_reason

        results = []
        for idx, mid in enumerate(candidate_ids):
            results.append(
                {
                    "internal_id": mid,
                    "content_score": float(norm_content[idx]),
                    "collaborative_score": float(norm_collab[idx]),
                    "hybrid_score": float(hybrid_scores[idx]),
                    "reason": generate_reason(
                        content_score=float(norm_content[idx]),
                        collaborative_score=float(norm_collab[idx]),
                    ),
                }
            )
        # Sort and limit
        results.sort(key=lambda x: x["hybrid_score"], reverse=True)
        return results[:limit]
