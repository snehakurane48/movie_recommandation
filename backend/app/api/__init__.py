# backend/app/api/__init__.py

from fastapi import APIRouter
from .auth import router as auth_router
from .movies import router as movies_router
from .recommendation import router as recommendation_router
from .hybrid import router as hybrid_router
from .rating import router as rating_router
from .watchlist import router as watchlist_router
from .watched import router as watched_router
from .interaction import router as interaction_router
from .mood import router as mood_router
from .agent import router as agent_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(movies_router, prefix="/movies", tags=["movies"])
api_router.include_router(recommendation_router, prefix="/recommendations", tags=["recommendations"])
api_router.include_router(hybrid_router, prefix="/recommendations", tags=["recommendations"])
api_router.include_router(rating_router, prefix="/ratings", tags=["ratings"])
api_router.include_router(watchlist_router, prefix="/watchlist", tags=["watchlist"])
api_router.include_router(watched_router, prefix="/watched", tags=["watched"])
api_router.include_router(interaction_router, prefix="/interactions", tags=["interactions"])
api_router.include_router(mood_router, tags=["mood"])
api_router.include_router(agent_router, prefix="/agent", tags=["agent"])
