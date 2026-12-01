from fastapi.testclient import TestClient


def test_health(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_register_and_login_flow(client: TestClient):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "Password123!",
            "display_name": "New User",
        },
    )
    if res.status_code == 400:
        # User may already exist from a prior run; verify login works
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "newuser@example.com", "password": "Password123!"},
        )
        assert res.status_code == 200
    else:
        assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == "newuser@example.com"

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "newuser@example.com"


def test_movies_list_and_detail(client: TestClient):
    res = client.get("/api/v1/movies/")
    assert res.status_code == 200
    movies = res.json()
    assert len(movies) > 0
    first_id = movies[0]["id"]

    detail = client.get(f"/api/v1/movies/{first_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == first_id

    trending = client.get("/api/v1/movies/trending")
    assert trending.status_code == 200
    assert len(trending.json()) > 0

    popular = client.get("/api/v1/movies/popular")
    assert popular.status_code == 200
    assert len(popular.json()) > 0


def test_ratings_watchlist_interactions_and_recommendations(
    client: TestClient, auth_header: dict
):
    movies = client.get("/api/v1/movies/").json()
    movie_id = movies[0]["id"]

    # Create and update rating
    r1 = client.post(
        "/api/v1/ratings/",
        json={"movie_id": movie_id, "rating": 4},
        headers=auth_header,
    )
    assert r1.status_code == 201
    assert r1.json()["rating"] == 4

    r2 = client.post(
        "/api/v1/ratings/",
        json={"movie_id": movie_id, "rating": 5},
        headers=auth_header,
    )
    assert r2.status_code == 201
    assert r2.json()["rating"] == 5

    ratings = client.get("/api/v1/ratings/", headers=auth_header)
    assert ratings.status_code == 200

    # Interaction
    inter = client.post(
        "/api/v1/interactions/",
        json={"movie_id": movie_id, "type": "like"},
        headers=auth_header,
    )
    assert inter.status_code == 201

    # Watchlist add, list, remove
    wl_list = client.get("/api/v1/watchlist/", headers=auth_header).json()
    for item in wl_list:
        if item["movie_id"] == movie_id:
            client.delete(f"/api/v1/watchlist/{item['id']}", headers=auth_header)

    wl_add = client.post(
        "/api/v1/watchlist/",
        json={"movie_id": movie_id},
        headers=auth_header,
    )
    assert wl_add.status_code == 201
    wl_data = wl_add.json()
    assert wl_data["movie"]["id"] == movie_id

    wl_del = client.delete(f"/api/v1/watchlist/{wl_data['id']}", headers=auth_header)
    assert wl_del.status_code == 204

    # Recommendations
    sim = client.get(f"/api/v1/recommendations/similar/{movie_id}")
    assert sim.status_code == 200
    assert "recommendations" in sim.json()

    for_you = client.get("/api/v1/recommendations/for-you", headers=auth_header)
    assert for_you.status_code == 200
    assert "recommendations" in for_you.json()

    hybrid = client.get("/api/v1/recommendations/hybrid", headers=auth_header)
    assert hybrid.status_code == 200
    assert "recommendations" in hybrid.json()
