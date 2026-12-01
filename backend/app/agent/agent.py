"""Core conversational recommendation agent orchestration."""

import json
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from .conversation_manager import add_message, get_history, get_or_create_conversation
from .gemini_client import GeminiAPIError, GeminiClient
from .intent_analyzer import extract_intent
from .tools import (
    tool_hybrid_recommendations,
    tool_mood_recommendations,
    tool_search_movies,
    tool_similar_movies,
)


def _format_grounded_response(
    message: str,
    recommendations: List[Dict[str, Any]],
    intent: Dict[str, Any],
    gemini_client: GeminiClient,
) -> str:
    """Create a grounded assistant message strictly from real DB movie data."""
    if not recommendations:
        return (
            "I couldn't find un-watched movies matching all of those filters in the current catalog. "
            "Try relaxing a constraint like release year or genre, or ask for general recommendations."
        )

    titles_summary = [
        {
            "title": r["title"],
            "release_date": r.get("release_date"),
            "rating_avg": r.get("rating_avg"),
            "reason": r.get("reason"),
        }
        for r in recommendations
    ]

    if gemini_client.is_configured:
        prompt = (
            "You are CineMate AI, a helpful movie assistant. Write a concise 2-3 sentence "
            "conversational response recommending ONLY the exact movies below. Do NOT invent "
            "any movie titles, ratings, or release dates outside this JSON.\n"
            f"User request: {json.dumps(message)}\n"
            f"Movies: {json.dumps(titles_summary)}"
        )
        try:
            llm_reply = gemini_client.generate_text(prompt)
            if llm_reply:
                return llm_reply
        except GeminiAPIError:
            pass

    names = ", ".join(r["title"] for r in recommendations[:3])
    if intent.get("similarity"):
        return f"Because you asked for movies like {intent['similarity']}, I recommend {names}."
    if intent.get("mood"):
        return f"For a {intent['mood']} mood, these picks from our catalog fit well: {names}."
    if intent.get("genres"):
        return f"Here are top {', '.join(intent['genres'])} recommendations for you: {names}."
    return f"Based on your personalized profile, here are top recommendations: {names}."


def process_chat_message(
    db: Session,
    user_id: int,
    message: str,
    conversation_id: Optional[int] = None,
    limit: int = 5,
    gemini_client: Optional[GeminiClient] = None,
) -> Dict[str, Any]:
    """Process a user chat message, persist memory, run real tools, and return response."""
    client = gemini_client or GeminiClient()
    conv = get_or_create_conversation(db, user_id=user_id, conversation_id=conversation_id)
    prior_msgs = get_history(db, user_id=user_id, conversation_id=conv.id)
    history_dicts = [{"role": m.role, "content": m.content} for m in prior_msgs]

    add_message(db, conversation_id=conv.id, role="user", content=message)

    intent = extract_intent(message, history=history_dicts, gemini_client=client)

    recommendations: List[Dict[str, Any]] = []
    tool_used = "hybrid"

    if intent.get("similarity"):
        tool_used = "similar"
        recommendations = tool_similar_movies(
            db, target_title=intent["similarity"], user_id=user_id, limit=limit
        )

    if not recommendations and intent.get("mood"):
        tool_used = "mood"
        mood_res = tool_mood_recommendations(
            db, user_id=user_id, mood_text=intent["mood"], limit=limit
        )
        recommendations = mood_res.get("recommendations", [])

    if not recommendations and (
        intent.get("genres")
        or intent.get("release_year")
        or intent.get("runtime")
        or intent.get("min_rating")
    ):
        tool_used = "search"
        recommendations = tool_search_movies(
            db,
            user_id=user_id,
            genres=intent.get("genres"),
            release_year=intent.get("release_year"),
            runtime=intent.get("runtime"),
            min_rating=intent.get("min_rating"),
            limit=limit,
        )

    if not recommendations and tool_used == "hybrid":
        recommendations = tool_hybrid_recommendations(db, user_id=user_id, limit=limit)

    reply_text = _format_grounded_response(message, recommendations, intent, client)
    add_message(db, conversation_id=conv.id, role="assistant", content=reply_text)

    explanations = [r.get("reason", "") for r in recommendations if r.get("reason")]
    return {
        "conversation_id": conv.id,
        "response": reply_text,
        "extracted_preferences": intent,
        "tool_used": tool_used,
        "recommendations": recommendations,
        "explanations": explanations,
    }
