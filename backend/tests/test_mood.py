from fastapi.testclient import TestClient
from backend.app.services.mood_service import MOOD_PROFILES, detect_mood_from_text


def test_list_supported_moods(client: TestClient):
    res = client.get("/api/v1/moods")
    assert res.status_code == 200
    keys = {m["key"] for m in res.json()}
    assert set(MOOD_PROFILES.keys()) == keys
    assert {"happy", "sad", "relaxed", "romantic", "suspenseful"}.issubset(keys)


def test_mood_detection_from_text():
    detected = detect_mood_from_text("I feel super stressed and tired, need something soothing")
    assert detected["mood"] == "stressed"
    assert detected["confidence"] >= 0.7
    assert "Comedy" in detected["genres"]


def test_mood_recommendations_post_and_get(client: TestClient, auth_header: dict):
    post_res = client.post(
        "/api/v1/recommendations/mood",
        json={"text": "I want something suspenseful and dark", "limit": 5},
        headers=auth_header,
    )
    assert post_res.status_code == 200
    data = post_res.json()
    assert data["detected_mood"] == "suspenseful"
    assert len(data["recommendations"]) > 0
    assert all("reason" in rec for rec in data["recommendations"])

    get_res = client.get(
        "/api/v1/recommendations/mood?mood=adventurous&limit=5",
        headers=auth_header,
    )
    assert get_res.status_code == 200
    assert get_res.json()["detected_mood"] == "adventurous"
    assert len(get_res.json()["recommendations"]) > 0


def test_mood_empty_payload_returns_400(client: TestClient, auth_header: dict):
    res = client.post("/api/v1/recommendations/mood", json={"limit": 5}, headers=auth_header)
    assert res.status_code == 400
