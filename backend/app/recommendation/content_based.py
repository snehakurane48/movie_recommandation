"""Content-based recommendation engine using TF-IDF and cosine similarity.

Computes similarity over movie title, genres, and overview metadata, and
excludes rated, watched, and disliked movies from personalized user profiles.
"""

from typing import Dict, List, Set, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from ..models import Interaction, Movie, Rating, WatchedMovie


def _movie_text(movie: Movie) -> str:
    genre_names = " ".join(
        g.get("name", "")
        for g in (movie.genres or [])
        if isinstance(g, dict) and g.get("name")
    )
    parts = [movie.title or "", genre_names, movie.overview or ""]
    return " ".join(p for p in parts if p).strip() or f"movie_{movie.id}"


def get_excluded_movie_ids(db: Session, user_id: int) -> Set[int]:
    """Return movie IDs that should not be recommended to *user_id*.

    Excludes movies the user already rated, marked as watched, or disliked.
    """
    rated_ids = {
        mid for (mid,) in db.query(Rating.movie_id).filter(Rating.user_id == user_id).all()
    }
    watched_ids = {
        mid
        for (mid,) in db.query(WatchedMovie.movie_id)
        .filter(WatchedMovie.user_id == user_id)
        .all()
    }
    interaction_excluded = {
        mid
        for (mid,) in db.query(Interaction.movie_id)
        .filter(
            Interaction.user_id == user_id,
            Interaction.type.in_(["dislike", "watched"]),
        )
        .all()
    }
    return rated_ids | watched_ids | interaction_excluded


class ContentBasedRecommender:
    """TF-IDF + cosine similarity recommender grounded in DB movie metadata."""

    def __init__(self) -> None:
        pass

    def _movie_to_dict(self, movie: Movie, score: float) -> Dict:
        return {"internal_id": movie.id, "title": movie.title, "score": float(score)}

    def _build_tfidf(self, movies: List[Movie]) -> Tuple[np.ndarray, Dict[int, int]]:
        texts = [_movie_text(m) for m in movies]
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(texts)
        id_to_idx = {m.id: idx for idx, m in enumerate(movies)}
        return matrix, id_to_idx

    def similar_movies(self, db: Session, movie_id: int, top_n: int) -> List[Dict]:
        """Return *top_n* movies most similar to *movie_id* by TF-IDF cosine similarity."""
        movies = db.query(Movie).order_by(Movie.id).all()
        if len(movies) <= 1:
            return []

        matrix, id_to_idx = self._build_tfidf(movies)
        if movie_id not in id_to_idx:
            return []

        target_idx = id_to_idx[movie_id]
        sims = cosine_similarity(matrix[target_idx], matrix).flatten()

        scored: List[Tuple[Movie, float]] = []
        for idx, m in enumerate(movies):
            if m.id == movie_id:
                continue
            scored.append((m, float(sims[idx])))

        scored.sort(key=lambda pair: (-pair[1], -(pair[0].rating_avg or 0.0), pair[0].id))
        return [self._movie_to_dict(m, s) for m, s in scored[:top_n]]

    def user_profile_recommendations(self, db: Session, user_id: int, top_n: int) -> List[Dict]:
        """Return *top_n* unseen, non-disliked movies ranked for *user_id*."""
        movies = db.query(Movie).order_by(Movie.id).all()
        if not movies:
            return []

        excluded_ids = get_excluded_movie_ids(db, user_id)
        candidates = [m for m in movies if m.id not in excluded_ids]
        if not candidates:
            return []

        positive_weights: Dict[int, float] = {}
        for r in db.query(Rating).filter(Rating.user_id == user_id).all():
            if r.rating >= 3.5:
                positive_weights[r.movie_id] = max(
                    positive_weights.get(r.movie_id, 0.0), float(r.rating) / 5.0
                )
        for inter in (
            db.query(Interaction)
            .filter(Interaction.user_id == user_id, Interaction.type == "like")
            .all()
        ):
            positive_weights[inter.movie_id] = max(
                positive_weights.get(inter.movie_id, 0.0), 1.0
            )

        matrix, id_to_idx = self._build_tfidf(movies)
        dense_matrix = matrix.toarray()

        valid_seeds = [(id_to_idx[mid], w) for mid, w in positive_weights.items() if mid in id_to_idx]
        if valid_seeds:
            profile_vec = np.zeros(dense_matrix.shape[1], dtype=np.float32)
            total_w = 0.0
            for idx, w in valid_seeds:
                profile_vec += dense_matrix[idx] * w
                total_w += w
            if total_w > 0:
                profile_vec /= total_w
            sims = cosine_similarity(profile_vec.reshape(1, -1), dense_matrix).flatten()
            scored = [(m, float(sims[id_to_idx[m.id]])) for m in candidates]
            scored.sort(key=lambda pair: (-pair[1], -(pair[0].rating_avg or 0.0), pair[0].id))
            return [self._movie_to_dict(m, s) for m, s in scored[:top_n]]

        # Cold-start fallback: rank by normalized rating_avg
        scored = [
            (m, min(1.0, max(0.1, float(m.rating_avg or 3.0) / 5.0)))
            for m in candidates
        ]
        scored.sort(key=lambda pair: (-pair[1], -(pair[0].rating_count or 0), pair[0].id))
        return [self._movie_to_dict(m, s) for m, s in scored[:top_n]]
