"""Mood detection and mood-to-movie mapping service.

Maps natural language mood cues or explicit mood labels into target genres
and thematic characteristics, then combines mood similarity over real DB movie
metadata with the existing HybridRecommender.
"""

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from ..models import Movie
from ..hybrid.engine import HybridRecommender
from ..recommendation.content_based import get_excluded_movie_ids

MOOD_PROFILES: Dict[str, Dict[str, Any]] = {
    "happy": {
        "label": "Happy",
        "genres": ["Comedy", "Family", "Animation", "Music", "Romance"],
        "characteristics": ["uplifting", "joyful", "heartwarming", "feel-good", "fun"],
        "keywords": ["happy", "cheerful", "joy", "upbeat", "uplifting", "laugh", "fun", "feel-good"],
    },
    "sad": {
        "label": "Sad",
        "genres": ["Drama", "Romance", "Music"],
        "characteristics": ["emotional", "poignant", "touching", "cathartic", "character-driven"],
        "keywords": ["sad", "down", "cry", "melancholy", "heartbreak", "emotional", "blue"],
    },
    "relaxed": {
        "label": "Relaxed",
        "genres": ["Comedy", "Animation", "Family", "Fantasy"],
        "characteristics": ["calm", "gentle", "lighthearted", "cozy", "easygoing"],
        "keywords": ["relaxed", "relaxing", "chill", "calm", "cozy", "easy", "light", "comfort", "unwind"],
    },
    "romantic": {
        "label": "Romantic",
        "genres": ["Romance", "Drama", "Comedy", "Music"],
        "characteristics": ["love", "passionate", "charming", "intimate", "aspirations"],
        "keywords": ["romantic", "romance", "love", "date", "couple", "heart"],
    },
    "adventurous": {
        "label": "Adventurous",
        "genres": ["Adventure", "Action", "Science Fiction", "Fantasy"],
        "characteristics": ["epic", "journey", "exploration", "universe", "quest"],
        "keywords": ["adventurous", "adventure", "explore", "journey", "quest", "travel", "epic"],
    },
    "excited": {
        "label": "Excited",
        "genres": ["Action", "Adventure", "Science Fiction", "Thriller"],
        "characteristics": ["fast-paced", "high-stakes", "thrilling", "adrenaline", "intense"],
        "keywords": ["excited", "exciting", "pumped", "hype", "adrenaline", "energetic", "action"],
    },
    "stressed": {
        "label": "Stressed",
        "genres": ["Comedy", "Animation", "Family", "Fantasy"],
        "characteristics": ["soothing", "escapist", "whimsical", "low-stress", "comforting"],
        "keywords": ["stressed", "anxious", "overwhelmed", "tired", "unwind", "escape"],
    },
    "curious": {
        "label": "Curious",
        "genres": ["Science Fiction", "Thriller", "Mystery", "Drama"],
        "characteristics": ["mind-bending", "thought-provoking", "discovery", "universe", "ideas"],
        "keywords": ["curious", "wonder", "mind-bending", "sci-fi", "mystery", "learn"],
    },
    "thoughtful": {
        "label": "Thoughtful",
        "genres": ["Drama", "Science Fiction", "Crime"],
        "characteristics": ["deep", "philosophical", "reflective", "redemption", "humanity"],
        "keywords": ["thoughtful", "reflective", "deep", "meaningful", "philosophical", "think"],
    },
    "suspenseful": {
        "label": "Suspenseful",
        "genres": ["Thriller", "Crime", "Drama", "Action"],
        "characteristics": ["tense", "gripping", "mystery", "dark", "twist"],
        "keywords": ["suspenseful", "suspense", "tense", "thriller", "dark", "intense", "crime"],
    },
}


def detect_mood_from_text(text: str) -> Dict[str, Any]:
    """Deterministically detect mood, confidence, genres, and characteristics from text."""
    cleaned = (text or "").strip().lower()
    if not cleaned:
        profile = MOOD_PROFILES["curious"]
        return {
            "mood": "curious",
            "confidence": 0.5,
            "genres": list(profile["genres"]),
            "characteristics": list(profile["characteristics"]),
        }

    # Exact mood key match first
    if cleaned in MOOD_PROFILES:
        profile = MOOD_PROFILES[cleaned]
        return {
            "mood": cleaned,
            "confidence": 0.98,
            "genres": list(profile["genres"]),
            "characteristics": list(profile["characteristics"]),
        }

    best_mood = "thoughtful"
    best_hits = 0
    for mood_key, profile in MOOD_PROFILES.items():
        hits = sum(1 for kw in profile["keywords"] if kw in cleaned)
        if mood_key in cleaned:
            hits += 2
        if hits > best_hits:
            best_hits = hits
            best_mood = mood_key

    profile = MOOD_PROFILES[best_mood]
    confidence = min(0.95, 0.55 + 0.15 * best_hits) if best_hits > 0 else 0.5
    return {
        "mood": best_mood,
        "confidence": round(confidence, 2),
        "genres": list(profile["genres"]),
        "characteristics": list(profile["characteristics"]),
    }


def _score_movie_for_mood(movie: Movie, mood_info: Dict[str, Any]) -> float:
    """Compute mood fit score in [0, 1] using movie genres and overview text."""
    target_genres = {g.lower() for g in mood_info["genres"]}
    movie_genres = {
        g.get("name", "").lower()
        for g in (movie.genres or [])
        if isinstance(g, dict) and g.get("name")
    }
    genre_overlap = len(target_genres & movie_genres)
    genre_score = min(1.0, genre_overlap / 2.0) if target_genres else 0.0

    overview_text = f"{movie.title or ''} {movie.overview or ''}".lower()
    char_hits = sum(
        1
        for kw in mood_info["characteristics"] + MOOD_PROFILES[mood_info["mood"]]["keywords"]
        if kw in overview_text
    )
    text_score = min(1.0, char_hits * 0.25)

    return round(min(1.0, 0.7 * genre_score + 0.3 * text_score), 4)


def recommend_by_mood(
    db: Session,
    user_id: int,
    mood: Optional[str] = None,
    text: Optional[str] = None,
    limit: int = 10,
) -> Dict[str, Any]:
    """Return personalized mood-based recommendations using the HybridRecommender."""
    query_input = mood if mood else (text or "")
    mood_info = detect_mood_from_text(query_input)

    recommender = HybridRecommender()
    hybrid_pool = recommender.recommend(db, user_id=user_id, limit=100)
    hybrid_map = {item["internal_id"]: item for item in hybrid_pool}

    excluded_ids = get_excluded_movie_ids(db, user_id)
    movies = [m for m in db.query(Movie).order_by(Movie.id).all() if m.id not in excluded_ids]

    ranked = []
    for movie in movies:
        mood_score = _score_movie_for_mood(movie, mood_info)
        hybrid_item = hybrid_map.get(movie.id)
        hybrid_score = hybrid_item["hybrid_score"] if hybrid_item else min(1.0, (movie.rating_avg or 3.5) / 5.0)
        combined = round(0.65 * mood_score + 0.35 * float(hybrid_score), 4)

        movie_genre_names = [
            g.get("name")
            for g in (movie.genres or [])
            if isinstance(g, dict) and g.get("name")
        ]
        matched_genres = [g for g in movie_genre_names if g in mood_info["genres"]]
        if matched_genres:
            reason = (
                f"Matches your {mood_info['mood']} mood ({', '.join(matched_genres)})"
                + (f" — {hybrid_item['reason']}" if hybrid_item else ".")
            )
        else:
            reason = (
                f"Recommended for a {mood_info['mood']} mood based on your profile."
            )

        ranked.append(
            {
                "internal_id": movie.id,
                "title": movie.title,
                "overview": movie.overview,
                "release_date": movie.release_date,
                "genres": movie.genres,
                "poster_path": movie.poster_path,
                "rating_avg": movie.rating_avg,
                "mood_score": mood_score,
                "hybrid_score": round(float(hybrid_score), 4),
                "combined_score": combined,
                "reason": reason,
            }
        )

    ranked.sort(key=lambda r: (-r["combined_score"], -(r["rating_avg"] or 0.0), r["internal_id"]))
    return {
        "detected_mood": mood_info["mood"],
        "confidence": mood_info["confidence"],
        "target_genres": mood_info["genres"],
        "characteristics": mood_info["characteristics"],
        "recommendations": ranked[:limit],
    }
