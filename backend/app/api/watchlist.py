# backend/app/api/watchlist.py
"""Watchlist endpoints – add, list, remove."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from ..schemas.watchlist import WatchlistCreate, WatchlistRead
from ..models import Watchlist, Movie, User
from ..api.dependencies import get_db, get_current_user

router = APIRouter()


@router.post("/", response_model=WatchlistRead, status_code=status.HTTP_201_CREATED)
def add_to_watchlist(
    item: WatchlistCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    movie = db.query(Movie).filter(Movie.id == item.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    existing = (
        db.query(Watchlist)
        .filter(Watchlist.user_id == current_user.id, Watchlist.movie_id == item.movie_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Movie already in watchlist")
    wl = Watchlist(user_id=current_user.id, movie_id=item.movie_id)
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return (
        db.query(Watchlist)
        .options(joinedload(Watchlist.movie))
        .filter(Watchlist.id == wl.id)
        .first()
    )


@router.get("/", response_model=list[WatchlistRead])
def list_watchlist(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Watchlist)
        .options(joinedload(Watchlist.movie))
        .filter(Watchlist.user_id == current_user.id)
        .all()
    )


@router.delete("/{watch_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist(
    watch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wl = (
        db.query(Watchlist)
        .filter(Watchlist.id == watch_id, Watchlist.user_id == current_user.id)
        .first()
    )
    if not wl:
        raise HTTPException(status_code=404, detail="Watchlist entry not found")
    db.delete(wl)
    db.commit()
    return None
