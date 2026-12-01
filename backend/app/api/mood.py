"""Mood-based recommendation endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..schemas.mood import MoodInfo, MoodRecommendationResponse, MoodRequest
from ..services.mood_service import MOOD_PROFILES, recommend_by_mood
from .dependencies import get_current_user, get_db

router = APIRouter()


@router.get("/moods", response_model=List[MoodInfo])
def list_supported_moods():
    """Return all supported moods with their mapped genres and characteristics."""
    return [
        MoodInfo(
            key=key,
            label=profile["label"],
            genres=profile["genres"],
            characteristics=profile["characteristics"],
        )
        for key, profile in MOOD_PROFILES.items()
    ]


@router.post("/recommendations/mood", response_model=MoodRecommendationResponse)
def get_mood_recommendations_post(
    payload: MoodRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not (payload.mood or "").strip() and not (payload.text or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a mood name or descriptive text",
        )
    return recommend_by_mood(
        db=db,
        user_id=current_user.id,
        mood=payload.mood,
        text=payload.text,
        limit=payload.limit,
    )


@router.get("/recommendations/mood", response_model=MoodRecommendationResponse)
def get_mood_recommendations_get(
    mood: Optional[str] = Query(None),
    text: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not (mood or "").strip() and not (text or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a mood or text query parameter",
        )
    return recommend_by_mood(
        db=db,
        user_id=current_user.id,
        mood=mood,
        text=text,
        limit=limit,
    )
