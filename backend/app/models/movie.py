from sqlalchemy import Column, Integer, String, Float, JSON
from .user import Base


class Movie(Base):
    __tablename__ = "movies"
    id = Column(Integer, primary_key=True, index=True)
    tmdb_id = Column(Integer, unique=True, index=True, nullable=True)
    title = Column(String, nullable=False, index=True)
    overview = Column(String, nullable=True)
    release_date = Column(String, nullable=True)
    genres = Column(JSON, nullable=True)
    poster_path = Column(String, nullable=True)
    backdrop_path = Column(String, nullable=True)
    cast = Column(JSON, nullable=True)
    trailer_key = Column(String, nullable=True)
    runtime = Column(Integer, nullable=True)
    rating_avg = Column(Float, nullable=True)
    rating_count = Column(Integer, nullable=True, default=0)
