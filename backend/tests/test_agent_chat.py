from fastapi.testclient import TestClient
from backend.app.agent.gemini_client import GeminiAPIError, GeminiClient
from backend.app.agent.intent_analyzer import extract_intent_deterministic


def test_intent_extraction_fields():
    intent = extract_intent_deterministic(
        "Find me sci-fi movies after 2010 under 150 minutes rated at least 4.5 stars"
    )
    assert "Science Fiction" in intent["genres"]
    assert intent["release_year"] == 2010
    assert intent["runtime"] == 150
    assert intent["min_rating"] == 4.5

    sim_intent = extract_intent_deterministic("Recommend movies like Inception")
    assert sim_intent["similarity"] == "Inception"


def test_chat_conversation_memory_and_real_movies(client: TestClient, auth_header: dict):
    catalog_titles = {m["title"] for m in client.get("/api/v1/movies/").json()}

    # First turn: new conversation
    res1 = client.post(
        "/api/v1/agent/chat",
        json={"message": "Recommend movies like Inception"},
        headers=auth_header,
    )
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert isinstance(conv_id, int)
    assert data1["tool_used"] == "similar"
    assert len(data1["recommendations"]) > 0
    # Ensure every recommended title comes strictly from the real DB catalog
    assert all(r["title"] in catalog_titles for r in data1["recommendations"])

    # Follow-up turn using conversation_id
    res2 = client.post(
        "/api/v1/agent/chat",
        json={"message": "Suggest something relaxing instead", "conversation_id": conv_id},
        headers=auth_header,
    )
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["conversation_id"] == conv_id
    assert data2["extracted_preferences"]["mood"] == "relaxed"

    # History retrieval
    hist = client.get(f"/api/v1/agent/conversations/{conv_id}", headers=auth_header)
    assert hist.status_code == 200
    msgs = hist.json()["messages"]
    assert len(msgs) == 4
    assert msgs[0]["role"] == "user"
    assert msgs[1]["role"] == "assistant"


def test_chat_user_isolation_and_validation(
    client: TestClient, auth_header: dict, auth_header_user2: dict
):
    res = client.post(
        "/api/v1/agent/chat",
        json={"message": "Find a comedy movie"},
        headers=auth_header,
    )
    assert res.status_code == 200
    conv_id = res.json()["conversation_id"]

    # User 2 cannot read or continue User 1's conversation
    assert client.get(f"/api/v1/agent/conversations/{conv_id}", headers=auth_header_user2).status_code == 404
    assert (
        client.post(
            "/api/v1/agent/chat",
            json={"message": "More like that", "conversation_id": conv_id},
            headers=auth_header_user2,
        ).status_code
        == 404
    )

    # Empty message returns 400
    assert (
        client.post(
            "/api/v1/agent/chat",
            json={"message": "   "},
            headers=auth_header,
        ).status_code
        == 400
    )


def test_gemini_failure_graceful_fallback(
    client: TestClient, auth_header: dict, monkeypatch
):
    monkeypatch.setattr(GeminiClient, "is_configured", property(lambda self: True))

    def broken_generate(self, prompt: str):
        raise GeminiAPIError("Simulated timeout")

    monkeypatch.setattr(GeminiClient, "generate_text", broken_generate)

    res = client.post(
        "/api/v1/agent/chat",
        json={"message": "Recommend thoughtful sci-fi movies"},
        headers=auth_header,
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["recommendations"]) > 0
    assert data["response"]
