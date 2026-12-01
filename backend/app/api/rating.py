# backend/app/api/rating.py
"""Rating endpoints – create/update, list, delete."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..schemas.rating import RatingCreate, RatingRead
from ..models import Rating, Movie, User
from ..api.dependencies import get_db, get_current_user

router = APIRouter()


@router.post("/", response_model=RatingRead, status_code=status.HTTP_201_CREATED)
def create_or_update_rating(
    rating_in: RatingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    movie = db.query(Movie).filter(Movie.id == rating_in.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    db_rating = (
        db.query(Rating)
        .filter(Rating.user_id == current_user.id, Rating.movie_id == rating_in.movie_id)
        .first()
    )
    if db_rating:
        db_rating.rating = rating_in.rating
    else:
        db_rating = Rating(
            user_id=current_user.id,
            movie_id=rating_in.movie_id,
            rating=rating_in.rating,
        )
        db.add(db_rating)

    db.commit()
    db.refresh(db_rating)
    return db_rating


@router.get("/", response_model=list[RatingRead])
def list_user_ratings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Rating).filter(Rating.user_id == current_user.id).all()


@router.delete("/{rating_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rating(
    rating_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rating = (
        db.query(Rating)
        .filter(Rating.id == rating_id, Rating.user_id == current_user.id)
        .first()
    )
    if not rating:
        raise HTTPException(status_code=404, detail="Rating not found")
    db.delete(rating)
    db.commit()
    return None
