// src/components/Movie/MovieCard.jsx
import { useState } from "react";
import { Link } from "react-router-dom";
import MoviePoster from "./MoviePoster";
import { addToWatchlist } from "../../services/watchlistService";
import { markWatched } from "../../services/watchedService";

export default function MovieCard({ movie, subtitle = null }) {
  const { id, title, release_date, rating_avg, poster_path, genres } = movie;
  const year = release_date ? String(release_date).slice(0, 4) : "";
  const genreText = Array.isArray(genres)
    ? genres
        .map((g) => (typeof g === "string" ? g : g?.name))
        .filter(Boolean)
        .slice(0, 2)
        .join(" • ")
    : "";

  const [inWatchlist, setInWatchlist] = useState(false);
  const [watched, setWatched] = useState(false);

  const handleQuickWatchlist = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    try {
      await addToWatchlist(id);
      setInWatchlist(true);
    } catch {
      setInWatchlist(true);
    }
  };

  const handleQuickWatched = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    try {
      await markWatched(id);
      setWatched(true);
    } catch {
      setWatched(true);
    }
  };

  return (
    <Link to={`/movie/${id}`} className="group block focus:outline-none">
      <div className="relative rounded-lg overflow-hidden shadow-lg bg-surface-variant border border-white/10 transition-all duration-300 group-hover:scale-[1.04] group-hover:border-primary/60 group-hover:shadow-2xl">
        <MoviePoster
          title={title}
          releaseDate={release_date}
          genres={genres}
          posterPath={poster_path}
          size="w342"
        />

        {/* Hover cinematic overlay with metadata & quick actions */}
        <div className="absolute inset-0 bg-gradient-to-t from-black via-black/80 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-200 flex flex-col justify-end p-3">
          <h3 className="text-sm font-bold text-white leading-snug line-clamp-2">
            {title}
          </h3>
          <div className="flex items-center gap-2 text-[11px] text-gray-300 mt-1">
            {rating_avg != null && (
              <span className="text-yellow-400 font-semibold">
                ★ {Number(rating_avg).toFixed(1)}
              </span>
            )}
            {year && <span>{year}</span>}
          </div>
          {genreText && (
            <p className="text-[10px] text-gray-400 truncate mt-0.5">{genreText}</p>
          )}
          <div className="flex items-center gap-1.5 mt-2.5">
            <span className="flex-1 text-center py-1 rounded bg-white text-black text-[11px] font-semibold">
              Details
            </span>
            <button
              type="button"
              onClick={handleQuickWatchlist}
              title="Add to Watchlist"
              className="px-2 py-1 rounded bg-white/15 hover:bg-primary text-white text-[11px] font-medium transition"
            >
              {inWatchlist ? "✓" : "+ List"}
            </button>
            <button
              type="button"
              onClick={handleQuickWatched}
              title="Mark as Watched"
              className={`px-2 py-1 rounded text-[11px] font-medium transition ${
                watched ? "bg-green-600 text-white" : "bg-white/15 hover:bg-green-700 text-white"
              }`}
            >
              {watched ? "✓" : "👁"}
            </button>
          </div>
        </div>
      </div>

      {/* Persistent compact caption below card */}
      <div className="mt-1.5 px-0.5">
        <h3 className="text-xs sm:text-sm font-semibold text-onSurface truncate">
          {title}
        </h3>
        <div className="flex items-center justify-between text-[11px] text-onSurface/65">
          <span>{year || "Movie"}</span>
          {rating_avg != null && (
            <span className="text-primary font-medium">★ {Number(rating_avg).toFixed(1)}</span>
          )}
        </div>
        {subtitle && (
          <p className="text-[11px] text-onSurface/60 line-clamp-1 mt-0.5">{subtitle}</p>
        )}
      </div>
    </Link>
  );
}
