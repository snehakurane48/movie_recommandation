"""Recommendation router – provides recommendation endpoints.

Endpoints:
- GET /similar/{movie_id} – public similarity recommendations.
- GET /because-you-liked/{movie_id} – wraps source movie and similar recommendations.
- GET /because-you-watched – personalized similarity based on user's watched/liked history.
- GET /for-you – personalized recommendations for the authenticated user.
"""

from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .dependencies import get_db, get_current_user
from ..models import Interaction, Movie, Rating, WatchedMovie
from ..recommendation.content_based import ContentBasedRecommender, get_excluded_movie_ids
from ..services.recommendation_service import get_similar, get_user_recs
from ..schemas.recommendation import (
    BecauseYouLikedResponse,
    ForYouResponse,
    RecommendationBase,
    SimilarResponse,
)

router = APIRouter()


class WatchedRecMovie(BaseModel):
    id: int
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    genres: Optional[List[Any]] = None
    poster_path: Optional[str] = None
    backdrop_path: Optional[str] = None
    rating_avg: Optional[float] = None
    score: Optional[float] = None

    class Config:
        from_attributes = True
        orm_mode = True


class BecauseYouWatchedResponse(BaseModel):
    source_movie: Optional[WatchedRecMovie] = None
    recommendations: List[WatchedRecMovie]


def _movie_or_404(movie_id: int, db: Session):
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


@router.get("/similar/{movie_id}", response_model=SimilarResponse)
def similar_movies(movie_id: int, limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    _movie_or_404(movie_id, db)
    recommendations = get_similar(movie_id, limit)
    return {"recommendations": recommendations}


@router.get("/because-you-liked/{movie_id}", response_model=BecauseYouLikedResponse)
def because_you_liked(movie_id: int, limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    movie = _movie_or_404(movie_id, db)
    recs = get_similar(movie_id, limit)
    source = RecommendationBase(internal_id=movie.id, title=movie.title, score=1.0)
    return {"source": source, "recommendations": recs}


@router.get("/because-you-watched", response_model=BecauseYouWatchedResponse)
def because_you_watched(
    limit: int = Query(10, ge=1, le=50),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return similar movies based on the user's most recently watched or highest-rated movie."""
    seed_entry = (
        db.query(WatchedMovie)
        .filter(WatchedMovie.user_id == current_user.id)
        .order_by(WatchedMovie.watched_at.desc(), WatchedMovie.id.desc())
        .first()
    )
    seed_movie: Optional[Movie] = None
    if seed_entry:
        seed_movie = db.query(Movie).filter(Movie.id == seed_entry.movie_id).first()

    if not seed_movie:
        top_rating = (
            db.query(Rating)
            .filter(Rating.user_id == current_user.id, Rating.rating >= 3.5)
            .order_by(Rating.rating.desc(), Rating.created_at.desc())
            .first()
        )
        if top_rating:
            seed_movie = db.query(Movie).filter(Movie.id == top_rating.movie_id).first()

    if not seed_movie:
        liked = (
            db.query(Interaction)
            .filter(Interaction.user_id == current_user.id, Interaction.type == "like")
            .order_by(Interaction.timestamp.desc())
            .first()
        )
        if liked:
            seed_movie = db.query(Movie).filter(Movie.id == liked.movie_id).first()

    if not seed_movie:
        return BecauseYouWatchedResponse(source_movie=None, recommendations=[])

    excluded = get_excluded_movie_ids(db, current_user.id)
    recommender = ContentBasedRecommender()
    raw = recommender.similar_movies(db, seed_movie.id, limit + len(excluded) + 5)
    candidate_ids = [r["internal_id"] for r in raw if r["internal_id"] not in excluded][:limit]
    score_map = {r["internal_id"]: r["score"] for r in raw}
    movies = db.query(Movie).filter(Movie.id.in_(candidate_ids)).all() if candidate_ids else []
    movie_map = {m.id: m for m in movies}

    recs_out: List[WatchedRecMovie] = []
    for mid in candidate_ids:
        m = movie_map.get(mid)
        if m:
            recs_out.append(
                WatchedRecMovie(
                    id=m.id,
                    title=m.title,
                    overview=m.overview,
                    release_date=m.release_date,
                    genres=m.genres,
                    poster_path=m.poster_path,
                    backdrop_path=m.backdrop_path,
                    rating_avg=m.rating_avg,
                    score=score_map.get(mid),
                )
            )

    return BecauseYouWatchedResponse(
        source_movie=WatchedRecMovie(
            id=seed_movie.id,
            title=seed_movie.title,
            overview=seed_movie.overview,
            release_date=seed_movie.release_date,
            genres=seed_movie.genres,
            poster_path=seed_movie.poster_path,
            backdrop_path=seed_movie.backdrop_path,
            rating_avg=seed_movie.rating_avg,
        ),
        recommendations=recs_out,
    )


@router.get("/for-you", response_model=ForYouResponse)
def recommendations_for_you(limit: int = Query(10, ge=1, le=50), current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = current_user.id
    recs = get_user_recs(user_id, limit)
    return {"recommendations": recs}
