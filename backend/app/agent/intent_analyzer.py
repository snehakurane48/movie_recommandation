"""Structured intent extraction for natural-language movie queries."""

import json
import re
from typing import Any, Dict, List, Optional

from ..services.mood_service import MOOD_PROFILES, detect_mood_from_text
from .gemini_client import GeminiAPIError, GeminiClient

KNOWN_GENRES = [
    "Action",
    "Adventure",
    "Animation",
    "Comedy",
    "Crime",
    "Documentary",
    "Drama",
    "Family",
    "Fantasy",
    "History",
    "Horror",
    "Music",
    "Mystery",
    "Romance",
    "Science Fiction",
    "Thriller",
    "War",
    "Western",
]

_GENRE_ALIASES = {
    "sci-fi": "Science Fiction",
    "scifi": "Science Fiction",
    "science fiction": "Science Fiction",
    "rom-com": "Romance",
    "romcom": "Romance",
    "musical": "Music",
    "animated": "Animation",
    "anime": "Animation",
}


def extract_intent_deterministic(
    message: str, history: Optional[List[Dict[str, str]]] = None
) -> Dict[str, Any]:
    """Extract structured movie preferences deterministically from user message."""
    text = (message or "").strip()
    lower = text.lower()

    genres: List[str] = []
    for genre in KNOWN_GENRES:
        if genre.lower() in lower and genre not in genres:
            genres.append(genre)
    for alias, mapped in _GENRE_ALIASES.items():
        if alias in lower and mapped not in genres:
            genres.append(mapped)

    # Mood detection only when mood cue is present
    mood: Optional[str] = None
    for mood_key, profile in MOOD_PROFILES.items():
        if mood_key in lower or any(kw in lower for kw in profile["keywords"]):
            mood = detect_mood_from_text(text)["mood"]
            break

    # Release year (e.g., 1994, 2010s -> 2010)
    release_year: Optional[int] = None
    year_match = re.search(r"\b(19\d{2}|20\d{2})\b", lower)
    if year_match:
        release_year = int(year_match.group(1))
    else:
        decade_match = re.search(r"\b(80s|90s|2000s|2010s|2020s)\b", lower)
        if decade_match:
            decade_map = {"80s": 1980, "90s": 1990, "2000s": 2000, "2010s": 2010, "2020s": 2020}
            release_year = decade_map[decade_match.group(1)]

    # Max runtime (e.g., "under 2 hours", "less than 120 minutes")
    runtime: Optional[int] = None
    hr_match = re.search(r"(?:under|less than|below|max)\s+(\d+(?:\.\d+)?)\s*hour", lower)
    min_match = re.search(r"(?:under|less than|below|max)\s+(\d+)\s*(?:min|minutes)", lower)
    if min_match:
        runtime = int(min_match.group(1))
    elif hr_match:
        runtime = int(float(hr_match.group(1)) * 60)

    # Minimum rating (e.g., "at least 4 stars", "rating >= 4.5")
    min_rating: Optional[float] = None
    rating_match = re.search(
        r"(?:at least|above|min(?:imum)?|>=?)\s*(\d(?:\.\d)?)\s*(?:stars?|rating)?", lower
    )
    if rating_match:
        val = float(rating_match.group(1))
        if 0.5 <= val <= 5.0:
            min_rating = val

    # Similarity target (e.g., "like Inception", "similar to The Matrix")
    similarity: Optional[str] = None
    sim_match = re.search(
        r"(?:similar to|movies like|like)\s+([a-zA-Z0-9\s:'-]+?)(?:[,.!?]|$)",
        text,
        flags=re.IGNORECASE,
    )
    if sim_match:
        candidate = sim_match.group(1).strip()
        # Avoid false positives like "something light"
        if candidate and candidate.lower() not in {"this", "that", "something", "movies", "anything"}:
            similarity = candidate

    # Follow-up context enrichment from previous user messages if current turn is short/refining
    is_followup = any(
        phrase in lower
        for phrase in ("more like", "something else", "another", "shorter", "lighter", "what about", "instead")
    )
    if is_followup and history:
        prev_user_msgs = [m["content"] for m in history if m.get("role") == "user"]
        if prev_user_msgs and not genres and not similarity and not mood:
            prev_intent = extract_intent_deterministic(prev_user_msgs[-1], history=None)
            genres = prev_intent.get("genres") or genres
            mood = prev_intent.get("mood") or mood
            similarity = prev_intent.get("similarity") or similarity

    return {
        "genres": genres,
        "mood": mood,
        "release_year": release_year,
        "runtime": runtime,
        "min_rating": min_rating,
        "similarity": similarity,
        "use_profile": any(
            kw in lower for kw in ("based on my ratings", "for me", "my taste", "personalized", "recommend")
        ),
    }


def extract_intent(
    message: str,
    history: Optional[List[Dict[str, str]]] = None,
    gemini_client: Optional[GeminiClient] = None,
) -> Dict[str, Any]:
    """Extract structured preferences using deterministic rules + optional Gemini refinement."""
    base = extract_intent_deterministic(message, history=history)
    client = gemini_client or GeminiClient()
    if not client.is_configured:
        return base

    prompt = (
        "Extract movie preferences as strict JSON with keys: "
        "genres (list of strings), mood (string or null), release_year (int or null), "
        "runtime (int minutes or null), min_rating (float 0-5 or null), similarity (movie title or null). "
        f"User message: {json.dumps(message)}. Respond with JSON only."
    )
    try:
        raw = client.generate_text(prompt)
        if not raw:
            return base
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            return base
        parsed = json.loads(match.group(0))
        if isinstance(parsed.get("genres"), list) and not base["genres"]:
            base["genres"] = [g for g in parsed["genres"] if isinstance(g, str)]
        if parsed.get("mood") and not base["mood"]:
            base["mood"] = str(parsed["mood"]).lower()
        if parsed.get("release_year") and not base["release_year"]:
            base["release_year"] = int(parsed["release_year"])
        if parsed.get("runtime") and not base["runtime"]:
            base["runtime"] = int(parsed["runtime"])
        if parsed.get("min_rating") and not base["min_rating"]:
            base["min_rating"] = float(parsed["min_rating"])
        if parsed.get("similarity") and not base["similarity"]:
            base["similarity"] = str(parsed["similarity"])
    except (GeminiAPIError, ValueError, TypeError, json.JSONDecodeError):
        # Gracefully fall back to deterministic intent without failing the chat
        pass
    return base
