from fastapi import APIRouter, Depends, Query, HTTPException, status
from .dependencies import get_db, get_current_user
from ..schemas.hybrid import HybridResponse, HybridRecommendation
from ..models import Movie
from ..hybrid.engine import HybridRecommender

router = APIRouter()


@router.get("/hybrid", response_model=HybridResponse)
def get_hybrid_recommendations(
    limit: int = Query(10, ge=1, le=100),
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Return hybrid recommendations for the authenticated user.
    Excludes movies the user has rated, watched, or disliked.
    """
    recommender = HybridRecommender()
    try:
        recs = recommender.recommend(db, user_id=current_user.id, limit=limit)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )

    movie_ids = [r["internal_id"] for r in recs]
    movies = db.query(Movie).filter(Movie.id.in_(movie_ids)).all() if movie_ids else []
    movie_map = {m.id: m for m in movies}
    results = []
    for r in recs:
        m = movie_map.get(r["internal_id"])
        results.append(
            HybridRecommendation(
                internal_id=r["internal_id"],
                title=m.title if m else "",
                overview=m.overview if m else None,
                release_date=m.release_date if m else None,
                genres=m.genres if m else None,
                poster_path=m.poster_path if m else None,
                backdrop_path=m.backdrop_path if m else None,
                rating_avg=m.rating_avg if m else None,
                content_score=r["content_score"],
                collaborative_score=r["collaborative_score"],
                hybrid_score=r["hybrid_score"],
                reason=r["reason"],
            )
        )
    return HybridResponse(recommendations=results)
