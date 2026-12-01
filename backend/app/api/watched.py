# backend/app/api/watched.py
"""Watched movies endpoints – mark watched, list watched, unmark watched."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from ..schemas.watched import WatchedCreate, WatchedRead
from ..models import WatchedMovie, Movie, User
from ..api.dependencies import get_db, get_current_user

router = APIRouter()


@router.post("/", response_model=WatchedRead, status_code=status.HTTP_201_CREATED)
def mark_movie_watched(
    payload: WatchedCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    movie = db.query(Movie).filter(Movie.id == payload.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    existing = (
        db.query(WatchedMovie)
        .options(joinedload(WatchedMovie.movie))
        .filter(
            WatchedMovie.user_id == current_user.id,
            WatchedMovie.movie_id == payload.movie_id,
        )
        .first()
    )
    if existing:
        return existing

    entry = WatchedMovie(user_id=current_user.id, movie_id=payload.movie_id)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return (
        db.query(WatchedMovie)
        .options(joinedload(WatchedMovie.movie))
        .filter(WatchedMovie.id == entry.id)
        .first()
    )


@router.get("/", response_model=list[WatchedRead])
def list_watched_movies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(WatchedMovie)
        .options(joinedload(WatchedMovie.movie))
        .filter(WatchedMovie.user_id == current_user.id)
        .order_by(WatchedMovie.watched_at.desc())
        .all()
    )


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def unmark_movie_watched(
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = (
        db.query(WatchedMovie)
        .filter(
            WatchedMovie.user_id == current_user.id,
            WatchedMovie.movie_id == movie_id,
        )
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Watched entry not found")
    db.delete(entry)
    db.commit()
    return None
