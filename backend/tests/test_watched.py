from fastapi.testclient import TestClient


def test_watched_crud_and_idempotency(client: TestClient, auth_header: dict):
    movies = client.get("/api/v1/movies/").json()
    movie_id = movies[1]["id"]

    # Clean state first
    client.delete(f"/api/v1/watched/{movie_id}", headers=auth_header)

    res = client.post("/api/v1/watched/", json={"movie_id": movie_id}, headers=auth_header)
    assert res.status_code == 201
    data = res.json()
    assert data["movie_id"] == movie_id
    assert data["movie"]["id"] == movie_id

    # Idempotent repeat mark
    res_dup = client.post("/api/v1/watched/", json={"movie_id": movie_id}, headers=auth_header)
    assert res_dup.status_code == 201
    assert res_dup.json()["id"] == data["id"]

    listed = client.get("/api/v1/watched/", headers=auth_header)
    assert listed.status_code == 200
    assert any(item["movie_id"] == movie_id for item in listed.json())

    # Unmark
    deleted = client.delete(f"/api/v1/watched/{movie_id}", headers=auth_header)
    assert deleted.status_code == 204


def test_watched_user_isolation(
    client: TestClient, auth_header: dict, auth_header_user2: dict
):
    movies = client.get("/api/v1/movies/").json()
    movie_id = movies[2]["id"]

    client.delete(f"/api/v1/watched/{movie_id}", headers=auth_header)
    client.delete(f"/api/v1/watched/{movie_id}", headers=auth_header_user2)

    client.post("/api/v1/watched/", json={"movie_id": movie_id}, headers=auth_header)

    # User 2 does not see User 1's watched entry and cannot delete it
    u2_list = client.get("/api/v1/watched/", headers=auth_header_user2).json()
    assert all(item["movie_id"] != movie_id for item in u2_list)

    u2_del = client.delete(f"/api/v1/watched/{movie_id}", headers=auth_header_user2)
    assert u2_del.status_code == 404

    client.delete(f"/api/v1/watched/{movie_id}", headers=auth_header)


def test_watched_and_disliked_excluded_from_recommendations(
    client: TestClient, auth_header_user2: dict
):
    movies = client.get("/api/v1/movies/").json()
    watched_id = movies[3]["id"]
    disliked_id = movies[4]["id"]

    client.post("/api/v1/watched/", json={"movie_id": watched_id}, headers=auth_header_user2)
    client.post(
        "/api/v1/interactions/",
        json={"movie_id": disliked_id, "type": "dislike"},
        headers=auth_header_user2,
    )

    hybrid_ids = {
        r["internal_id"]
        for r in client.get("/api/v1/recommendations/hybrid?limit=20", headers=auth_header_user2).json()["recommendations"]
    }
    for_you_ids = {
        r["internal_id"]
        for r in client.get("/api/v1/recommendations/for-you?limit=20", headers=auth_header_user2).json()["recommendations"]
    }

    assert watched_id not in hybrid_ids
    assert disliked_id not in hybrid_ids
    assert watched_id not in for_you_ids
    assert disliked_id not in for_you_ids

    client.delete(f"/api/v1/watched/{watched_id}", headers=auth_header_user2)


def test_watched_invalid_movie_returns_404(client: TestClient, auth_header: dict):
    res = client.post("/api/v1/watched/", json={"movie_id": 999999}, headers=auth_header)
    assert res.status_code == 404
