"""Movie catalog and TMDB discovery endpoints."""

from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..models import Movie
from ..services.tmdb_service import (
    discover_tmdb_by_genre,
    enrich_movie_detail,
    fetch_tmdb_category,
    get_tmdb_genres,
    search_tmdb_movies,
    sync_movies_from_tmdb,
)
from .dependencies import get_current_user, get_db

router = APIRouter()


class MovieOut(BaseModel):
    id: int
    tmdb_id: Optional[int] = None
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    genres: Optional[List[Any]] = None
    poster_path: Optional[str] = None
    backdrop_path: Optional[str] = None
    cast: Optional[List[Any]] = None
    trailer_key: Optional[str] = None
    runtime: Optional[int] = None
    rating_avg: Optional[float] = None
    rating_count: Optional[int] = None

    class Config:
        from_attributes = True
        orm_mode = True


class GenreItem(BaseModel):
    id: int
    name: str


class TmdbSyncResult(BaseModel):
    configured: bool
    total_movies: int
    synchronized: int
    with_posters: int
    using_fallback: int
    errors: int


@router.post("/sync-posters", response_model=TmdbSyncResult)
def sync_posters(
    force: bool = Query(False),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Synchronize missing TMDB metadata and poster_path for existing catalog movies."""
    return sync_movies_from_tmdb(db, force=force)


@router.get("/genres", response_model=List[GenreItem])
def list_genres(db: Session = Depends(get_db)):
    return get_tmdb_genres(db)


@router.get("/search", response_model=List[MovieOut])
def search_movies_endpoint(
    query: str = Query("", min_length=0),
    limit: int = Query(20, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return search_tmdb_movies(db, query=query, limit=limit, page=page)


@router.get("/trending", response_model=List[MovieOut])
def get_trending_movies(
    skip: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return fetch_tmdb_category(db, "trending", limit=limit, page=page)


@router.get("/popular", response_model=List[MovieOut])
def get_popular_movies(
    skip: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return fetch_tmdb_category(db, "popular", limit=limit, page=page)


@router.get("/now-playing", response_model=List[MovieOut])
def get_now_playing_movies(
    limit: int = Query(12, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return fetch_tmdb_category(db, "now_playing", limit=limit, page=page)


@router.get("/top-rated", response_model=List[MovieOut])
def get_top_rated_movies(
    limit: int = Query(12, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return fetch_tmdb_category(db, "top_rated", limit=limit, page=page)


@router.get("/upcoming", response_model=List[MovieOut])
def get_upcoming_movies(
    limit: int = Query(12, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return fetch_tmdb_category(db, "upcoming", limit=limit, page=page)


@router.get("/genre/{genre_id}", response_model=List[MovieOut])
def get_movies_by_genre(
    genre_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db),
):
    return discover_tmdb_by_genre(db, genre_id=genre_id, limit=limit, page=page)


@router.get("/", response_model=List[MovieOut])
def list_movies(
    skip: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=100),
    search: Optional[str] = Query(None),
    sort: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    if search:
        return search_tmdb_movies(db, query=search, limit=limit)
    if sort == "trending":
        return fetch_tmdb_category(db, "trending", limit=limit)
    if sort == "popular":
        return fetch_tmdb_category(db, "popular", limit=limit)
    return (
        db.query(Movie)
        .order_by(Movie.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{movie_id}", response_model=MovieOut)
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return enrich_movie_detail(db, movie)
