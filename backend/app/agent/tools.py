"""Database-backed tool functions for the conversational movie agent.

All movie metadata returned by these tools comes strictly from SQLite records
and the real HybridRecommender / ContentBasedRecommender / mood_service.
"""

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from ..hybrid.engine import HybridRecommender
from ..models import Movie
from ..recommendation.content_based import ContentBasedRecommender, get_excluded_movie_ids
from ..services.mood_service import recommend_by_mood


def _serialize_movie(movie: Movie, reason: str, score: Optional[float] = None) -> Dict[str, Any]:
    return {
        "internal_id": movie.id,
        "title": movie.title,
        "overview": movie.overview,
        "release_date": movie.release_date,
        "genres": movie.genres or [],
        "poster_path": movie.poster_path,
        "rating_avg": movie.rating_avg,
        "score": round(float(score), 4) if score is not None else None,
        "reason": reason,
    }


def tool_hybrid_recommendations(
    db: Session, user_id: int, limit: int = 5
) -> List[Dict[str, Any]]:
    recommender = HybridRecommender()
    recs = recommender.recommend(db, user_id=user_id, limit=limit)
    movie_ids = [r["internal_id"] for r in recs]
    movies = db.query(Movie).filter(Movie.id.in_(movie_ids)).all() if movie_ids else []
    movie_map = {m.id: m for m in movies}
    output = []
    for r in recs:
        movie = movie_map.get(r["internal_id"])
        if movie:
            output.append(_serialize_movie(movie, reason=r["reason"], score=r["hybrid_score"]))
    return output


def tool_similar_movies(
    db: Session, target_title: str, user_id: int, limit: int = 5
) -> List[Dict[str, Any]]:
    seed = (
        db.query(Movie)
        .filter(Movie.title.ilike(f"%{target_title.strip()}%"))
        .first()
    )
    if not seed:
        return []

    excluded = get_excluded_movie_ids(db, user_id)
    recommender = ContentBasedRecommender()
    raw = recommender.similar_movies(db, seed.id, top_n=limit + len(excluded) + 5)
    candidate_ids = [r["internal_id"] for r in raw if r["internal_id"] not in excluded][:limit]
    if not candidate_ids:
        return []

    movies = db.query(Movie).filter(Movie.id.in_(candidate_ids)).all()
    movie_map = {m.id: m for m in movies}
    score_map = {r["internal_id"]: r["score"] for r in raw}
    output = []
    for mid in candidate_ids:
        movie = movie_map.get(mid)
        if movie:
            output.append(
                _serialize_movie(
                    movie,
                    reason=f"Similar in themes and genres to {seed.title}.",
                    score=score_map.get(mid),
                )
            )
    return output


def tool_mood_recommendations(
    db: Session, user_id: int, mood_text: str, limit: int = 5
) -> Dict[str, Any]:
    return recommend_by_mood(db=db, user_id=user_id, mood=mood_text, limit=limit)


def tool_search_movies(
    db: Session,
    user_id: int,
    genres: Optional[List[str]] = None,
    release_year: Optional[int] = None,
    runtime: Optional[int] = None,
    min_rating: Optional[float] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    excluded = get_excluded_movie_ids(db, user_id)
    movies = db.query(Movie).order_by(Movie.rating_avg.desc().nullslast(), Movie.id.asc()).all()

    wanted_genres = {g.lower() for g in (genres or [])}
    matched: List[Dict[str, Any]] = []
    for movie in movies:
        if movie.id in excluded:
            continue
        movie_genres = {
            g.get("name", "").lower()
            for g in (movie.genres or [])
            if isinstance(g, dict) and g.get("name")
        }
        if wanted_genres and not (wanted_genres & movie_genres):
            continue
        if release_year and movie.release_date:
            try:
                year = int(str(movie.release_date)[:4])
                if year < release_year:
                    continue
            except ValueError:
                pass
        if runtime and movie.runtime and movie.runtime > runtime:
            continue
        if min_rating and (movie.rating_avg is None or movie.rating_avg < min_rating):
            continue

        reasons = []
        if wanted_genres & movie_genres:
            reasons.append("genres: " + ", ".join(sorted(wanted_genres & movie_genres)))
        if min_rating and movie.rating_avg:
            reasons.append(f"rated {movie.rating_avg:.1f}/5")
        if runtime and movie.runtime:
            reasons.append(f"{movie.runtime} min")
        reason_text = (
            f"Matches your criteria ({'; '.join(reasons)})."
            if reasons
            else "Recommended from our catalog."
        )
        matched.append(_serialize_movie(movie, reason=reason_text, score=movie.rating_avg))
        if len(matched) >= limit:
            break

    return matched
