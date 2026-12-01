import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db import _SAMPLE_MOVIES
from backend.app.models import Base, Movie
from backend.app.services import tmdb_service


@pytest.fixture()
def isolated_movie_db(tmp_path):
    db_path = tmp_path / "tmdb_test.db"
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    for item in _SAMPLE_MOVIES:
        db.add(Movie(**item))
    db.commit()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def test_sync_without_api_key_graceful_fallback(isolated_movie_db, monkeypatch):
    tmdb_service.clear_tmdb_cache()
    monkeypatch.setenv("TMDB_API_KEY", "")
    monkeypatch.setattr(tmdb_service.settings, "TMDB_API_KEY", "")

    result = tmdb_service.sync_movies_from_tmdb(isolated_movie_db)
    assert result["configured"] is False
    assert result["total_movies"] == len(_SAMPLE_MOVIES)
    assert result["synchronized"] == 0
    assert result["with_posters"] == 0
    assert result["using_fallback"] == len(_SAMPLE_MOVIES)


def test_sync_populates_posters_persists_in_sqlite_and_caches(
    isolated_movie_db, monkeypatch
):
    tmdb_service.clear_tmdb_cache()
    monkeypatch.setenv("TMDB_API_KEY", "dummy-v3-key")

    calls = []

    class FakeResponse:
        def __init__(self, tmdb_id: int):
            self.status_code = 200
            self._tmdb_id = tmdb_id

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "id": self._tmdb_id,
                "poster_path": f"/poster_{self._tmdb_id}.jpg",
                "backdrop_path": f"/backdrop_{self._tmdb_id}.jpg",
                "credits": {
                    "cast": [
                        {"id": 1, "name": "Actor One", "character": "Lead", "profile_path": "/p1.jpg"}
                    ]
                },
                "videos": {
                    "results": [{"site": "YouTube", "type": "Trailer", "key": "dQw4w9WgXcQ"}]
                },
            }

    def fake_get(url, headers=None, params=None, timeout=8.0):
        tmdb_id = int(url.rstrip("/").split("/")[-1])
        calls.append(tmdb_id)
        return FakeResponse(tmdb_id)

    monkeypatch.setattr(httpx, "get", fake_get)

    before_ids = [m.id for m in isolated_movie_db.query(Movie).order_by(Movie.id).all()]
    res1 = tmdb_service.sync_movies_from_tmdb(isolated_movie_db)
    assert res1["configured"] is True
    assert res1["total_movies"] == 12
    assert res1["synchronized"] == 12
    assert res1["with_posters"] == 12
    assert res1["using_fallback"] == 0
    assert res1["errors"] == 0

    movies_after = isolated_movie_db.query(Movie).order_by(Movie.id).all()
    assert [m.id for m in movies_after] == before_ids
    assert all(m.poster_path == f"/poster_{m.tmdb_id}.jpg" for m in movies_after)
    assert all(m.backdrop_path == f"/backdrop_{m.tmdb_id}.jpg" for m in movies_after)
    assert all(m.trailer_key == "dQw4w9WgXcQ" for m in movies_after)

    call_count_after_first = len(calls)
    res2 = tmdb_service.sync_movies_from_tmdb(isolated_movie_db, force=True)
    assert res2["with_posters"] == 12
    assert len(calls) == call_count_after_first


def test_upsert_tmdb_movies_prevents_duplicates(isolated_movie_db):
    initial_count = isolated_movie_db.query(Movie).count()
    items = [
        {
            "id": 27205,  # Inception already exists in _SAMPLE_MOVIES
            "title": "Inception",
            "poster_path": "/inception_poster.jpg",
            "backdrop_path": "/inception_backdrop.jpg",
            "genre_ids": [28, 878],
            "vote_average": 8.4,
            "vote_count": 35000,
        }
    ]
    res = tmdb_service._upsert_tmdb_movies(isolated_movie_db, items)
    assert len(res) == 1
    assert res[0].poster_path == "/inception_poster.jpg"
    assert isolated_movie_db.query(Movie).count() == initial_count


def test_sync_handles_tmdb_http_failure_gracefully(isolated_movie_db, monkeypatch):
    tmdb_service.clear_tmdb_cache()
    monkeypatch.setenv("TMDB_API_KEY", "dummy-v3-key")

    def failing_get(url, headers=None, params=None, timeout=8.0):
        raise httpx.ConnectError("TMDB unreachable")

    monkeypatch.setattr(httpx, "get", failing_get)

    res = tmdb_service.sync_movies_from_tmdb(isolated_movie_db)
    assert res["configured"] is True
    assert res["synchronized"] == 0
    assert res["with_posters"] == 0
    assert res["using_fallback"] == 12
    assert res["errors"] == 12


def test_tmdb_discovery_endpoints_and_because_you_watched(
    client: TestClient, auth_header: dict, monkeypatch
):
    tmdb_service.clear_tmdb_cache()
    monkeypatch.setenv("TMDB_API_KEY", "")
    monkeypatch.setattr(tmdb_service.settings, "TMDB_API_KEY", "")

    for ep in (
        "/api/v1/movies/trending",
        "/api/v1/movies/popular",
        "/api/v1/movies/now-playing",
        "/api/v1/movies/top-rated",
        "/api/v1/movies/upcoming",
        "/api/v1/movies/genres",
        "/api/v1/movies/search?query=Inception",
        "/api/v1/movies/genre/28",
    ):
        resp = client.get(ep)
        assert resp.status_code == 200, f"Endpoint {ep} failed: {resp.text}"
        assert len(resp.json()) > 0

    # Mark a movie watched and verify Because You Watched uses similarity
    movies = client.get("/api/v1/movies/").json()
    target_id = movies[0]["id"]
    client.post("/api/v1/watched/", json={"movie_id": target_id}, headers=auth_header)

    byw = client.get("/api/v1/recommendations/because-you-watched", headers=auth_header)
    assert byw.status_code == 200
    body = byw.json()
    assert body["source_movie"] is not None
    assert len(body["recommendations"]) > 0
    assert all(r["id"] != body["source_movie"]["id"] for r in body["recommendations"])

    client.delete(f"/api/v1/watched/{target_id}", headers=auth_header)


def test_sync_posters_endpoint(client: TestClient, auth_header: dict, monkeypatch):
    tmdb_service.clear_tmdb_cache()
    monkeypatch.setenv("TMDB_API_KEY", "")
    monkeypatch.setattr(tmdb_service.settings, "TMDB_API_KEY", "")

    res = client.post("/api/v1/movies/sync-posters", headers=auth_header)
    assert res.status_code == 200
    body = res.json()
    assert body["total_movies"] >= 12
    assert "with_posters" in body
    assert "using_fallback" in body
