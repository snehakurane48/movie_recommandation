"""TMDB API client, caching, discovery feeds, and movie synchronization service.

Keeps TMDB_API_KEY strictly on the backend (read from backend/.env or env vars),
caches TMDB responses with a TTL, upserts movies by tmdb_id without duplicating
records, and gracefully falls back to the SQLite catalog when TMDB is
unconfigured or unavailable.
"""

import os
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models import Genre, Movie

_PLACEHOLDER_KEYS = {"", "YOUR_TMDB_KEY", "your-tmdb-key", "changeme"}
_TMDB_API_BASE = "https://api.themoviedb.org/3"
_CACHE_TTL_SECONDS = 300.0

# In-memory caches
_TMDB_CACHE: Dict[int, Dict[str, Any]] = {}
_TMDB_LIST_CACHE: Dict[str, Tuple[float, Any]] = {}

TMDB_STANDARD_GENRES: List[Dict[str, Any]] = [
    {"id": 28, "name": "Action"},
    {"id": 12, "name": "Adventure"},
    {"id": 16, "name": "Animation"},
    {"id": 35, "name": "Comedy"},
    {"id": 80, "name": "Crime"},
    {"id": 18, "name": "Drama"},
    {"id": 10751, "name": "Family"},
    {"id": 14, "name": "Fantasy"},
    {"id": 27, "name": "Horror"},
    {"id": 9648, "name": "Mystery"},
    {"id": 10749, "name": "Romance"},
    {"id": 878, "name": "Science Fiction"},
    {"id": 53, "name": "Thriller"},
]

_GENRE_ID_TO_NAME = {g["id"]: g["name"] for g in TMDB_STANDARD_GENRES}


def clear_tmdb_cache() -> None:
    """Clear all in-memory TMDB metadata and list caches."""
    _TMDB_CACHE.clear()
    _TMDB_LIST_CACHE.clear()


def _get_tmdb_api_key() -> str:
    raw = os.getenv("TMDB_API_KEY")
    if raw is None or not raw.strip():
        raw = settings.TMDB_API_KEY
    key = (raw or "").strip()
    return "" if key in _PLACEHOLDER_KEYS else key


def is_tmdb_configured() -> bool:
    return bool(_get_tmdb_api_key())


def _tmdb_get(
    path: str,
    params: Optional[Dict[str, Any]] = None,
    timeout: float = 8.0,
) -> Optional[Dict[str, Any]]:
    """Perform an authenticated GET request against TMDB API v3."""
    api_key = _get_tmdb_api_key()
    if not api_key:
        return None

    headers: Dict[str, str] = {"Accept": "application/json"}
    query_params: Dict[str, Any] = dict(params or {})
    if api_key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {api_key}"
    else:
        query_params["api_key"] = api_key

    try:
        response = httpx.get(
            f"{_TMDB_API_BASE}{path}",
            headers=headers,
            params=query_params,
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
        return payload if isinstance(payload, dict) else None
    except (httpx.HTTPError, ValueError):
        return None


def _genres_from_tmdb_item(item: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    if isinstance(item.get("genres"), list):
        return [
            {"id": g.get("id"), "name": g.get("name")}
            for g in item["genres"]
            if isinstance(g, dict) and g.get("name")
        ]
    if isinstance(item.get("genre_ids"), list):
        mapped = []
        for gid in item["genre_ids"]:
            name = _GENRE_ID_TO_NAME.get(gid)
            if name:
                mapped.append({"id": gid, "name": name})
        return mapped or None
    return None


def _upsert_tmdb_movies(db: Session, items: List[Dict[str, Any]]) -> List[Movie]:
    """Upsert TMDB list results into SQLite keyed by tmdb_id without duplicates."""
    if not items:
        return []

    tmdb_ids = [item["id"] for item in items if isinstance(item, dict) and item.get("id")]
    existing_movies = (
        db.query(Movie).filter(Movie.tmdb_id.in_(tmdb_ids)).all() if tmdb_ids else []
    )
    by_tmdb_id = {m.tmdb_id: m for m in existing_movies}

    # Also match by title if an existing seed row lacks tmdb_id
    all_titles = {m.title.lower(): m for m in db.query(Movie).all() if m.title}

    ordered_movies: List[Movie] = []
    dirty = False

    for item in items:
        tmdb_id = item.get("id")
        title = (item.get("title") or item.get("original_title") or "").strip()
        if not tmdb_id or not title:
            continue

        movie = by_tmdb_id.get(tmdb_id) or all_titles.get(title.lower())
        genres = _genres_from_tmdb_item(item)
        vote_avg = item.get("vote_average")
        rating_5 = round(float(vote_avg) / 2.0, 2) if isinstance(vote_avg, (int, float)) and vote_avg > 0 else None

        if movie is None:
            movie = Movie(
                tmdb_id=tmdb_id,
                title=title,
                overview=item.get("overview"),
                release_date=item.get("release_date"),
                genres=genres,
                poster_path=item.get("poster_path"),
                backdrop_path=item.get("backdrop_path"),
                rating_avg=rating_5,
                rating_count=item.get("vote_count") or 0,
            )
            db.add(movie)
            by_tmdb_id[tmdb_id] = movie
            all_titles[title.lower()] = movie
            dirty = True
        else:
            if not movie.tmdb_id:
                movie.tmdb_id = tmdb_id
                dirty = True
            if item.get("poster_path") and not movie.poster_path:
                movie.poster_path = item["poster_path"]
                dirty = True
            if item.get("backdrop_path") and not movie.backdrop_path:
                movie.backdrop_path = item["backdrop_path"]
                dirty = True
            if item.get("overview") and not movie.overview:
                movie.overview = item["overview"]
                dirty = True
            if item.get("release_date") and not movie.release_date:
                movie.release_date = item["release_date"]
                dirty = True
            if genres and not movie.genres:
                movie.genres = genres
                dirty = True
            if rating_5 and not movie.rating_avg:
                movie.rating_avg = rating_5
                dirty = True

        ordered_movies.append(movie)

    if dirty:
        db.commit()
        for m in ordered_movies:
            db.refresh(m)

    return ordered_movies


def fetch_tmdb_movie(tmdb_id: int, timeout: float = 8.0) -> Optional[Dict[str, Any]]:
    """Fetch TMDB movie metadata (including credits & videos) for *tmdb_id*."""
    if not tmdb_id:
        return None
    if tmdb_id in _TMDB_CACHE:
        return _TMDB_CACHE[tmdb_id]

    payload = _tmdb_get(
        f"/movie/{tmdb_id}",
        params={"append_to_response": "credits,videos"},
        timeout=timeout,
    )
    if payload:
        _TMDB_CACHE[tmdb_id] = payload
    return payload


def enrich_movie_detail(db: Session, movie: Movie) -> Movie:
    """Enrich an existing Movie with TMDB poster, backdrop, cast, and trailer when configured."""
    if not movie.tmdb_id or not is_tmdb_configured():
        return movie
    if movie.poster_path and movie.backdrop_path and movie.cast and movie.trailer_key:
        return movie

    data = fetch_tmdb_movie(movie.tmdb_id)
    if not data:
        return movie

    updated = False
    for field in ("poster_path", "backdrop_path", "overview", "release_date"):
        if not getattr(movie, field) and data.get(field):
            setattr(movie, field, data[field])
            updated = True
    if not movie.runtime and data.get("runtime"):
        movie.runtime = int(data["runtime"])
        updated = True
    if not movie.genres and isinstance(data.get("genres"), list):
        movie.genres = _genres_from_tmdb_item(data)
        updated = True

    if not movie.cast:
        cast_raw = (data.get("credits") or {}).get("cast") or []
        if cast_raw:
            movie.cast = [
                {
                    "id": c.get("id"),
                    "name": c.get("name"),
                    "character": c.get("character"),
                    "profile_path": c.get("profile_path"),
                }
                for c in cast_raw[:10]
                if isinstance(c, dict) and c.get("name")
            ]
            updated = True

    if not movie.trailer_key:
        videos_raw = (data.get("videos") or {}).get("results") or []
        youtube_trailers = [
            v
            for v in videos_raw
            if isinstance(v, dict)
            and v.get("site") == "YouTube"
            and v.get("key")
            and v.get("type") in ("Trailer", "Teaser")
        ]
        if youtube_trailers:
            movie.trailer_key = youtube_trailers[0]["key"]
            updated = True

    if updated:
        db.commit()
        db.refresh(movie)
    return movie


def _get_cached_list(cache_key: str) -> Optional[List[Dict[str, Any]]]:
    entry = _TMDB_LIST_CACHE.get(cache_key)
    if not entry:
        return None
    ts, data = entry
    if time.monotonic() - ts > _CACHE_TTL_SECONDS:
        _TMDB_LIST_CACHE.pop(cache_key, None)
        return None
    return data


def _set_cached_list(cache_key: str, data: List[Dict[str, Any]]) -> None:
    _TMDB_LIST_CACHE[cache_key] = (time.monotonic(), data)


def _fallback_catalog_list(db: Session, category: str, limit: int) -> List[Movie]:
    query = db.query(Movie)
    if category in ("trending", "top_rated"):
        query = query.order_by(Movie.rating_avg.desc().nullslast(), Movie.id.asc())
    elif category == "popular":
        query = query.order_by(Movie.rating_count.desc().nullslast(), Movie.id.asc())
    elif category in ("now_playing", "upcoming"):
        query = query.order_by(Movie.release_date.desc().nullslast(), Movie.id.asc())
    else:
        query = query.order_by(Movie.id.asc())
    return query.limit(limit).all()


def fetch_tmdb_category(
    db: Session, category: str, limit: int = 12, page: int = 1
) -> List[Movie]:
    """Fetch TMDB category movies (trending, popular, now_playing, top_rated, upcoming)."""
    endpoint_map = {
        "trending": "/trending/movie/week",
        "popular": "/movie/popular",
        "now_playing": "/movie/now_playing",
        "top_rated": "/movie/top_rated",
        "upcoming": "/movie/upcoming",
    }
    path = endpoint_map.get(category)
    if path and is_tmdb_configured():
        cache_key = f"cat:{category}:p{page}"
        results = _get_cached_list(cache_key)
        if results is None:
            payload = _tmdb_get(path, params={"page": page})
            if payload and isinstance(payload.get("results"), list):
                results = payload["results"]
                _set_cached_list(cache_key, results)
        if results:
            movies = _upsert_tmdb_movies(db, results[:limit])
            if movies:
                return movies

    return _fallback_catalog_list(db, category, limit)


def search_tmdb_movies(
    db: Session, query: str, limit: int = 20, page: int = 1
) -> List[Movie]:
    """Search TMDB movies by query and upsert into SQLite, falling back to local search."""
    cleaned = (query or "").strip()
    if not cleaned:
        return db.query(Movie).order_by(Movie.id.asc()).limit(limit).all()

    if is_tmdb_configured():
        cache_key = f"search:{cleaned.lower()}:p{page}"
        results = _get_cached_list(cache_key)
        if results is None:
            payload = _tmdb_get(
                "/search/movie", params={"query": cleaned, "page": page, "include_adult": "false"}
            )
            if payload and isinstance(payload.get("results"), list):
                results = payload["results"]
                _set_cached_list(cache_key, results)
        if results:
            movies = _upsert_tmdb_movies(db, results[:limit])
            if movies:
                return movies

    pattern = f"%{cleaned}%"
    return (
        db.query(Movie)
        .filter(Movie.title.ilike(pattern) | Movie.overview.ilike(pattern))
        .order_by(Movie.rating_avg.desc().nullslast(), Movie.id.asc())
        .limit(limit)
        .all()
    )


def discover_tmdb_by_genre(
    db: Session, genre_id: int, limit: int = 20, page: int = 1
) -> List[Movie]:
    """Discover TMDB movies by genre_id with local genre filtering fallback."""
    if is_tmdb_configured():
        cache_key = f"genre:{genre_id}:p{page}"
        results = _get_cached_list(cache_key)
        if results is None:
            payload = _tmdb_get(
                "/discover/movie",
                params={"with_genres": genre_id, "sort_by": "popularity.desc", "page": page},
            )
            if payload and isinstance(payload.get("results"), list):
                results = payload["results"]
                _set_cached_list(cache_key, results)
        if results:
            movies = _upsert_tmdb_movies(db, results[:limit])
            if movies:
                return movies

    movies = db.query(Movie).order_by(Movie.rating_avg.desc().nullslast(), Movie.id.asc()).all()
    matched = [
        m
        for m in movies
        if any(g.get("id") == genre_id for g in (m.genres or []) if isinstance(g, dict))
    ]
    return matched[:limit]


def get_tmdb_genres(db: Session) -> List[Dict[str, Any]]:
    """Return official TMDB genres when configured, else genres available in catalog + standard set."""
    if is_tmdb_configured():
        cached = _get_cached_list("genres:list")
        if cached is not None:
            return cached
        payload = _tmdb_get("/genre/movie/list")
        if payload and isinstance(payload.get("genres"), list):
            genres = [
                {"id": g["id"], "name": g["name"]}
                for g in payload["genres"]
                if isinstance(g, dict) and g.get("id") and g.get("name")
            ]
            if genres:
                _set_cached_list("genres:list", genres)
                return genres

    seen: Dict[int, str] = {}
    for m in db.query(Movie).all():
        for g in m.genres or []:
            if isinstance(g, dict) and g.get("id") and g.get("name"):
                seen[int(g["id"])] = g["name"]
    if not seen:
        return TMDB_STANDARD_GENRES
    return [{"id": gid, "name": name} for gid, name in sorted(seen.items(), key=lambda x: x[1])]


def sync_movies_from_tmdb(db: Session, force: bool = False) -> Dict[str, Any]:
    """Populate missing poster_path, backdrop_path, cast, and trailer metadata for existing Movie rows."""
    movies = db.query(Movie).order_by(Movie.id.asc()).all()
    configured = is_tmdb_configured()
    synchronized = 0
    errors = 0

    if configured:
        for movie in movies:
            if not movie.tmdb_id:
                continue
            if movie.poster_path and movie.backdrop_path and not force:
                continue

            data = fetch_tmdb_movie(movie.tmdb_id)
            if not data:
                errors += 1
                continue

            updated = False
            if data.get("poster_path") and (force or not movie.poster_path):
                movie.poster_path = data["poster_path"]
                updated = True
            if data.get("backdrop_path") and (force or not movie.backdrop_path):
                movie.backdrop_path = data["backdrop_path"]
                updated = True
            if not movie.overview and data.get("overview"):
                movie.overview = data["overview"]
                updated = True
            if not movie.release_date and data.get("release_date"):
                movie.release_date = data["release_date"]
                updated = True
            if not movie.runtime and data.get("runtime"):
                movie.runtime = int(data["runtime"])
                updated = True
            if not movie.genres and isinstance(data.get("genres"), list):
                movie.genres = _genres_from_tmdb_item(data)
                updated = True
            if not movie.cast:
                cast_raw = (data.get("credits") or {}).get("cast") or []
                if cast_raw:
                    movie.cast = [
                        {
                            "id": c.get("id"),
                            "name": c.get("name"),
                            "character": c.get("character"),
                            "profile_path": c.get("profile_path"),
                        }
                        for c in cast_raw[:10]
                        if isinstance(c, dict) and c.get("name")
                    ]
                    updated = True
            if not movie.trailer_key:
                videos_raw = (data.get("videos") or {}).get("results") or []
                yt = [
                    v
                    for v in videos_raw
                    if isinstance(v, dict)
                    and v.get("site") == "YouTube"
                    and v.get("key")
                    and v.get("type") in ("Trailer", "Teaser")
                ]
                if yt:
                    movie.trailer_key = yt[0]["key"]
                    updated = True

            if updated:
                synchronized += 1

        if synchronized > 0:
            db.commit()

    with_posters = sum(1 for m in movies if bool(m.poster_path))
    total_movies = len(movies)
    return {
        "configured": configured,
        "total_movies": total_movies,
        "synchronized": synchronized,
        "with_posters": with_posters,
        "using_fallback": total_movies - with_posters,
        "errors": errors,
    }
