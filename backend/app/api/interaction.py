# backend/app/api/interaction.py
"""Interaction endpoints – record view/like/dislike."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..schemas.interaction import InteractionCreate, InteractionRead
from ..models import Interaction, Movie, User
from ..api.dependencies import get_db, get_current_user

router = APIRouter()


@router.post("/", response_model=InteractionRead, status_code=status.HTTP_201_CREATED)
def create_interaction(
    payload: InteractionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    movie = db.query(Movie).filter(Movie.id == payload.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    interaction = Interaction(
        user_id=current_user.id,
        movie_id=payload.movie_id,
        type=payload.type.value,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("/", response_model=list[InteractionRead])
def list_user_interactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Interaction).filter(Interaction.user_id == current_user.id).all()


@router.delete("/{interaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interaction(
    interaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interaction = (
        db.query(Interaction)
        .filter(Interaction.id == interaction_id, Interaction.user_id == current_user.id)
        .first()
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    db.delete(interaction)
    db.commit()
    return None
