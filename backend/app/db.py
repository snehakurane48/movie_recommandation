# backend/app/db.py
"""Database connection utilities and initialization helpers."""
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from .core.config import settings
from .models import Base, Movie, Genre  # noqa: F401

if settings.DATABASE_URL.startswith("sqlite:///"):
    db_file = Path(settings.DATABASE_URL.removeprefix("sqlite:///"))
    db_file.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

_SAMPLE_MOVIES = [
    {
        "tmdb_id": 27205,
        "title": "Inception",
        "overview": "A thief who steals corporate secrets through dream-sharing technology is given the inverse task of planting an idea into the mind of a CEO.",
        "release_date": "2010-07-16",
        "genres": [{"id": 28, "name": "Action"}, {"id": 878, "name": "Science Fiction"}, {"id": 53, "name": "Thriller"}],
        "runtime": 148,
        "rating_avg": 4.7,
        "rating_count": 3200,
    },
    {
        "tmdb_id": 157336,
        "title": "Interstellar",
        "overview": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.",
        "release_date": "2014-11-07",
        "genres": [{"id": 12, "name": "Adventure"}, {"id": 18, "name": "Drama"}, {"id": 878, "name": "Science Fiction"}],
        "runtime": 169,
        "rating_avg": 4.8,
        "rating_count": 3500,
    },
    {
        "tmdb_id": 155,
        "title": "The Dark Knight",
        "overview": "Batman raises the stakes in his war on crime and faces the Joker, a criminal mastermind who thrusts Gotham into anarchy.",
        "release_date": "2008-07-18",
        "genres": [{"id": 28, "name": "Action"}, {"id": 80, "name": "Crime"}, {"id": 18, "name": "Drama"}],
        "runtime": 152,
        "rating_avg": 4.9,
        "rating_count": 4100,
    },
    {
        "tmdb_id": 278,
        "title": "The Shawshank Redemption",
        "overview": "Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.",
        "release_date": "1994-09-23",
        "genres": [{"id": 18, "name": "Drama"}, {"id": 80, "name": "Crime"}],
        "runtime": 142,
        "rating_avg": 4.9,
        "rating_count": 3900,
    },
    {
        "tmdb_id": 603,
        "title": "The Matrix",
        "overview": "A computer hacker learns from mysterious rebels about the true nature of his reality and his role in the war against its controllers.",
        "release_date": "1999-03-31",
        "genres": [{"id": 28, "name": "Action"}, {"id": 878, "name": "Science Fiction"}],
        "runtime": 136,
        "rating_avg": 4.6,
        "rating_count": 2900,
    },
    {
        "tmdb_id": 496243,
        "title": "Parasite",
        "overview": "Greed and class discrimination threaten the newly formed symbiotic relationship between the wealthy Park family and the destitute Kim clan.",
        "release_date": "2019-05-30",
        "genres": [{"id": 35, "name": "Comedy"}, {"id": 18, "name": "Drama"}, {"id": 53, "name": "Thriller"}],
        "runtime": 132,
        "rating_avg": 4.7,
        "rating_count": 2600,
    },
    {
        "tmdb_id": 129,
        "title": "Spirited Away",
        "overview": "During her family's move to the suburbs, a sullen 10-year-old girl wanders into a world ruled by gods, witches, and spirits.",
        "release_date": "2001-07-20",
        "genres": [{"id": 16, "name": "Animation"}, {"id": 10751, "name": "Family"}, {"id": 14, "name": "Fantasy"}],
        "runtime": 125,
        "rating_avg": 4.8,
        "rating_count": 2400,
    },
    {
        "tmdb_id": 120467,
        "title": "The Grand Budapest Hotel",
        "overview": "A writer encounters the owner of an aging high-class hotel, who tells him of his early years serving as a lobby boy.",
        "release_date": "2014-03-07",
        "genres": [{"id": 35, "name": "Comedy"}, {"id": 18, "name": "Drama"}],
        "runtime": 99,
        "rating_avg": 4.4,
        "rating_count": 1800,
    },
    {
        "tmdb_id": 313369,
        "title": "La La Land",
        "overview": "While navigating their careers in Los Angeles, a pianist and an actress fall in love while attempting to reconcile their aspirations.",
        "release_date": "2016-12-09",
        "genres": [{"id": 35, "name": "Comedy"}, {"id": 18, "name": "Drama"}, {"id": 10749, "name": "Romance"}],
        "runtime": 128,
        "rating_avg": 4.3,
        "rating_count": 2100,
    },
    {
        "tmdb_id": 545611,
        "title": "Everything Everywhere All at Once",
        "overview": "An aging Chinese immigrant is swept up in an insane adventure, where she alone can save the world by exploring other universes.",
        "release_date": "2022-03-25",
        "genres": [{"id": 28, "name": "Action"}, {"id": 12, "name": "Adventure"}, {"id": 878, "name": "Science Fiction"}],
        "runtime": 139,
        "rating_avg": 4.5,
        "rating_count": 2200,
    },
    {
        "tmdb_id": 438631,
        "title": "Dune",
        "overview": "Paul Atreides, a brilliant and gifted young man born into a great destiny beyond his understanding, must travel to the most dangerous planet in the universe.",
        "release_date": "2021-10-22",
        "genres": [{"id": 878, "name": "Science Fiction"}, {"id": 12, "name": "Adventure"}],
        "runtime": 155,
        "rating_avg": 4.4,
        "rating_count": 2500,
    },
    {
        "tmdb_id": 244786,
        "title": "Whiplash",
        "overview": "A promising young drummer enrolls at a cut-throat music conservatory where his dreams of greatness are mentored by an abusive instructor.",
        "release_date": "2014-10-10",
        "genres": [{"id": 18, "name": "Drama"}, {"id": 10402, "name": "Music"}],
        "runtime": 107,
        "rating_avg": 4.7,
        "rating_count": 2300,
    },
]


def _ensure_movie_columns() -> None:
    """Safely add newly introduced Movie columns to existing SQLite tables."""
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(movies)")).fetchall()}
        if not cols:
            return
        if "backdrop_path" not in cols:
            conn.execute(text("ALTER TABLE movies ADD COLUMN backdrop_path VARCHAR"))
        if "cast" not in cols:
            conn.execute(text("ALTER TABLE movies ADD COLUMN cast JSON"))
        if "trailer_key" not in cols:
            conn.execute(text("ALTER TABLE movies ADD COLUMN trailer_key VARCHAR"))


def init_db() -> None:
    """Create database tables, migrate columns if needed, seed initial movies, and sync TMDB posters."""
    Base.metadata.create_all(bind=engine)
    _ensure_movie_columns()
    db = SessionLocal()
    try:
        if db.query(Movie).count() == 0:
            seen_genres = {}
            for item in _SAMPLE_MOVIES:
                db.add(Movie(**item))
                for g in item.get("genres", []):
                    seen_genres[g["name"]] = True
            for gname in seen_genres:
                if not db.query(Genre).filter(Genre.name == gname).first():
                    db.add(Genre(name=gname))
            db.commit()
        from .services.tmdb_service import is_tmdb_configured, sync_movies_from_tmdb

        if is_tmdb_configured():
            sync_movies_from_tmdb(db)
    finally:
        db.close()
