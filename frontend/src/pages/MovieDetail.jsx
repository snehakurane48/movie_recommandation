// src/pages/MovieDetail.jsx
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getMovie, getSimilarMovies } from "../services/movieService";
import { addToWatchlist, removeFromWatchlist, getWatchlist } from "../services/watchlistService";
import { getWatched, markWatched, unmarkWatched } from "../services/watchedService";
import { createInteraction } from "../services/interactionService";
import RatingStars from "../components/Movie/RatingStars";
import MovieRow from "../components/Movie/MovieRow";
import MoviePoster, { buildTmdbPosterUrl, getGenreFallbackStyle } from "../components/Movie/MoviePoster";
import Spinner from "../components/UI/Spinner";
import { useAuth } from "../hooks/useAuth";

export default function MovieDetail() {
  const { id } = useParams();
  const movieId = Number(id);
  const [movie, setMovie] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [inWatchlist, setInWatchlist] = useState(false);
  const [isWatched, setIsWatched] = useState(false);
  const [feedbackMsg, setFeedbackMsg] = useState(null);
  const [similarMovies, setSimilarMovies] = useState([]);
  const [backdropFailed, setBackdropFailed] = useState(false);
  useAuth();

  const fetchMovie = async () => {
    setLoading(true);
    setError(null);
    setBackdropFailed(false);
    try {
      const res = await getMovie(movieId);
      setMovie(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to load movie.");
    } finally {
      setLoading(false);
    }
  };

  const checkWatchlistAndWatched = async () => {
    try {
      const [wlRes, watchedRes] = await Promise.all([getWatchlist(), getWatched()]);
      setInWatchlist(wlRes.data.some((item) => item.movie_id === movieId));
      setIsWatched(watchedRes.data.some((item) => item.movie_id === movieId));
    } catch {
      // ignore auth/fetch errors
    }
  };

  const fetchSimilar = async () => {
    try {
      const simRes = await getSimilarMovies(movieId, 8);
      const recs = simRes.data.recommendations || [];
      const details = await Promise.all(
        recs.map((r) =>
          getMovie(r.internal_id)
            .then((d) => d.data)
            .catch(() => ({ id: r.internal_id, title: r.title }))
        )
      );
      setSimilarMovies(details);
    } catch {
      setSimilarMovies([]);
    }
  };

  useEffect(() => {
    setFeedbackMsg(null);
    fetchMovie();
    fetchSimilar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  useEffect(() => {
    if (movie) checkWatchlistAndWatched();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [movie]);

  const handleWatchlist = async () => {
    try {
      if (inWatchlist) {
        const listRes = await getWatchlist();
        const entry = listRes.data.find((i) => i.movie_id === movieId);
        if (entry) await removeFromWatchlist(entry.id);
        setInWatchlist(false);
      } else {
        await addToWatchlist(movieId);
        setInWatchlist(true);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleWatchedToggle = async () => {
    try {
      if (isWatched) {
        await unmarkWatched(movieId);
        setIsWatched(false);
        setFeedbackMsg("Removed from watched history.");
      } else {
        await markWatched(movieId);
        setIsWatched(true);
        setFeedbackMsg("Marked as watched. It will be excluded from new recommendations.");
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleReaction = async (type) => {
    try {
      await createInteraction(movieId, type);
      setFeedbackMsg(
        type === "like"
          ? "Liked! Similar movies will be prioritized."
          : "Disliked. We will filter this out from future recommendations."
      );
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }
  if (error) return <p className="text-red-400 p-6">{error}</p>;
  if (!movie) return null;

  const year = movie.release_date ? String(movie.release_date).slice(0, 4) : "";
  const backdropUrl = !backdropFailed
    ? buildTmdbPosterUrl(movie.backdrop_path || movie.poster_path, "original")
    : null;
  const { gradient } = getGenreFallbackStyle(movie.title, movie.genres);

  return (
    <div className="pb-14 text-onSurface">
      {/* Backdrop Hero Section */}
      <div className="relative overflow-hidden">
        {backdropUrl ? (
          <img
            src={backdropUrl}
            alt={movie.title}
            onError={() => setBackdropFailed(true)}
            className="absolute inset-0 w-full h-full object-cover opacity-35"
          />
        ) : (
          <div className={`absolute inset-0 bg-gradient-to-br ${gradient} opacity-60`} />
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-background via-background/85 to-black/50" />

        <main className="relative z-10 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
          <div className="flex flex-col md:flex-row gap-8">
            <div className="w-56 sm:w-64 md:w-72 mx-auto md:mx-0 shrink-0 rounded-lg overflow-hidden shadow-2xl border border-white/15">
              <MoviePoster
                title={movie.title}
                releaseDate={movie.release_date}
                genres={movie.genres}
                posterPath={movie.poster_path}
                size="w500"
              />
            </div>

            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2 mb-2 text-xs text-gray-300">
                {movie.rating_avg != null && (
                  <span className="px-2 py-0.5 rounded bg-yellow-500/20 text-yellow-400 font-semibold border border-yellow-500/30">
                    ★ {Number(movie.rating_avg).toFixed(1)} / 5
                  </span>
                )}
                {movie.release_date && <span>Release: {movie.release_date}</span>}
                {movie.runtime && <span>• {movie.runtime} min</span>}
              </div>

              <h1 className="text-3xl sm:text-4xl font-extrabold text-white mb-3">
                {movie.title}
              </h1>

              {movie.genres?.length > 0 && (
                <div className="flex flex-wrap gap-2 mb-4">
                  {movie.genres.map((g) => (
                    <span
                      key={g.id || g.name}
                      className="px-2.5 py-0.5 text-xs rounded-full bg-white/10 border border-white/15 text-gray-200"
                    >
                      {g.name}
                    </span>
                  ))}
                </div>
              )}

              <p className="text-sm sm:text-base text-gray-200 leading-relaxed mb-6">
                {movie.overview || "No overview available."}
              </p>

              <div className="flex flex-wrap items-center gap-3 mb-4">
                <RatingStars movieId={movie.id} />
                <button
                  type="button"
                  onClick={() => handleReaction("like")}
                  className="px-3.5 py-1.5 bg-surface-variant border border-white/15 text-white text-sm rounded hover:border-primary transition"
                >
                  👍 Like
                </button>
                <button
                  type="button"
                  onClick={() => handleReaction("dislike")}
                  className="px-3.5 py-1.5 bg-surface-variant border border-white/15 text-white text-sm rounded hover:border-primary transition"
                >
                  👎 Dislike
                </button>
                <button
                  type="button"
                  onClick={handleWatchlist}
                  className="px-4 py-1.5 bg-primary text-white text-sm font-semibold rounded hover:bg-primary/80 transition"
                >
                  {inWatchlist ? "✓ In Watchlist" : "+ My Watchlist"}
                </button>
                <button
                  type="button"
                  onClick={handleWatchedToggle}
                  className={`px-4 py-1.5 text-sm font-semibold rounded transition ${
                    isWatched
                      ? "bg-green-700 text-white hover:bg-green-600"
                      : "bg-surface-variant border border-white/15 text-white hover:border-green-500"
                  }`}
                >
                  {isWatched ? "✓ Watched" : "Mark as Watched"}
                </button>
              </div>
              {feedbackMsg && (
                <p className="text-sm text-green-400 mt-2">{feedbackMsg}</p>
              )}
            </div>
          </div>
        </main>
      </div>

      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 mt-6 space-y-10">
        {Array.isArray(movie.cast) && movie.cast.length > 0 && (
          <section>
            <h2 className="text-xl font-bold text-white mb-4">Top Cast</h2>
            <div className="flex gap-4 overflow-x-auto no-scrollbar pb-2">
              {movie.cast.map((actor) => (
                <div
                  key={actor.id || actor.name}
                  className="w-28 shrink-0 bg-surface-variant rounded-lg overflow-hidden border border-white/10"
                >
                  {actor.profile_path ? (
                    <img
                      src={`https://image.tmdb.org/t/p/w185${actor.profile_path}`}
                      alt={actor.name}
                      className="w-full h-36 object-cover"
                    />
                  ) : (
                    <div className="w-full h-36 bg-surface flex items-center justify-center text-lg font-bold text-gray-400">
                      {actor.name?.slice(0, 2).toUpperCase()}
                    </div>
                  )}
                  <div className="p-2">
                    <p className="text-xs font-semibold text-white truncate">{actor.name}</p>
                    {actor.character && (
                      <p className="text-[11px] text-gray-400 truncate">{actor.character}</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {movie.trailer_key && (
          <section>
            <h2 className="text-xl font-bold text-white mb-4">Official Trailer</h2>
            <div className="aspect-video w-full max-w-3xl rounded-lg overflow-hidden border border-white/10 bg-black">
              <iframe
                title={`${movie.title} Trailer`}
                src={`https://www.youtube.com/embed/${movie.trailer_key}`}
                className="w-full h-full"
                allowFullScreen
              />
            </div>
          </section>
        )}

        {similarMovies.length > 0 && (
          <MovieRow title={`More Like ${movie.title}`} movies={similarMovies} />
        )}
      </div>
    </div>
  );
}
