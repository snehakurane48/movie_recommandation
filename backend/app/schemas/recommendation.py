from pydantic import BaseModel
from typing import List

class RecommendationBase(BaseModel):
    internal_id: int
    title: str
    score: float

    class Config:
        orm_mode = True

class SimilarResponse(BaseModel):
    recommendations: List[RecommendationBase]

class BecauseYouLikedResponse(BaseModel):
    source: RecommendationBase
    recommendations: List[RecommendationBase]

class ForYouResponse(BaseModel):
    recommendations: List[RecommendationBase]
