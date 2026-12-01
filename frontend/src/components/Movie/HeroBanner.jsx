import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { buildTmdbPosterUrl, getGenreFallbackStyle } from "./MoviePoster";
import { addToWatchlist } from "../../services/watchlistService";

export default function HeroBanner({ movie }) {
  const [backdropFailed, setBackdropFailed] = useState(false);
  const [addedWatchlist, setAddedWatchlist] = useState(false);

  useEffect(() => {
    setBackdropFailed(false);
    setAddedWatchlist(false);
  }, [movie?.id]);

  if (!movie) return null;

  const backdropUrl = !backdropFailed
    ? buildTmdbPosterUrl(movie.backdrop_path || movie.poster_path, "original")
    : null;
  const year = movie.release_date ? String(movie.release_date).slice(0, 4) : "";
  const { gradient, genreNames } = getGenreFallbackStyle(movie.title, movie.genres);

  const handleQuickWatchlist = async () => {
    try {
      await addToWatchlist(movie.id);
      setAddedWatchlist(true);
    } catch {
      setAddedWatchlist(true);
    }
  };

  return (
    <section className="relative w-full h-[500px] sm:h-[560px] overflow-hidden bg-background">
      {backdropUrl ? (
        <img
          src={backdropUrl}
          alt={movie.title}
          onError={() => setBackdropFailed(true)}
          className="absolute inset-0 w-full h-full object-cover object-center opacity-70 scale-105"
        />
      ) : (
        <div
          className={`absolute inset-0 bg-gradient-to-br ${gradient} opacity-95`}
        >
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_75%_25%,rgba(229,9,20,0.28),transparent_55%)]" />
        </div>
      )}

      {/* Netflix-style dark gradient vignettes */}
      <div className="absolute inset-0 bg-gradient-to-t from-background via-background/50 to-black/40" />
      <div className="absolute inset-0 bg-gradient-to-r from-background via-background/75 to-transparent" />

      <div className="relative z-10 max-w-7xl mx-auto h-full px-4 sm:px-6 lg:px-8 flex flex-col justify-end pb-12 sm:pb-16">
        <div className="max-w-2xl">
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <span className="px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-widest bg-primary text-white rounded">
              Featured Pick
            </span>
            {movie.rating_avg != null && (
              <span className="px-2 py-0.5 text-xs font-semibold bg-black/60 border border-white/15 rounded text-yellow-400">
                ★ {Number(movie.rating_avg).toFixed(1)}
              </span>
            )}
            {year && <span className="text-xs text-white/80 font-medium">{year}</span>}
            {genreNames.length > 0 && (
              <span className="text-xs text-white/75">
                • {genreNames.slice(0, 3).join(" • ")}
              </span>
            )}
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-white drop-shadow-lg mb-3">
            {movie.title}
          </h1>

          {movie.overview && (
            <p className="text-sm sm:text-base text-gray-200 line-clamp-3 mb-6 max-w-xl leading-relaxed">
              {movie.overview}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Link
              to={`/movie/${movie.id}`}
              className="inline-flex items-center gap-2 px-6 py-2.5 rounded bg-white text-black font-semibold text-sm hover:bg-white/85 transition shadow-lg"
            >
              ▶ View Details
            </Link>
            <button
              type="button"
              onClick={handleQuickWatchlist}
              disabled={addedWatchlist}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded bg-white/15 backdrop-blur border border-white/20 text-white font-semibold text-sm hover:bg-white/25 transition disabled:opacity-75"
            >
              {addedWatchlist ? "✓ In My Watchlist" : "+ My Watchlist"}
            </button>
            <Link
              to="/chat"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded bg-primary/90 text-white font-semibold text-sm hover:bg-primary transition"
            >
              ✨ Ask CineMate AI
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
