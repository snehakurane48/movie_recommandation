import { useEffect, useState } from "react";
import MovieCard from "../components/Movie/MovieCard";
import Spinner from "../components/UI/Spinner";
import { getGenres, getMoviesByGenre } from "../services/movieService";

export default function Genres() {
  const [genres, setGenres] = useState([]);
  const [selectedGenre, setSelectedGenre] = useState(null);
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getGenres()
      .then((res) => {
        const list = res.data || [];
        setGenres(list);
        if (list.length > 0) {
          selectGenre(list[0]);
        } else {
          setLoading(false);
        }
      })
      .catch(() => setLoading(false));
  }, []);

  const selectGenre = async (genre) => {
    setSelectedGenre(genre);
    setLoading(true);
    try {
      const res = await getMoviesByGenre(genre.id, { limit: 24 });
      setMovies(res.data || []);
    } catch {
      setMovies([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl sm:text-3xl font-bold text-white mb-2">Explore by Genre</h1>
      <p className="text-sm text-gray-400 mb-6">
        Discover curated collections powered by TMDB and the CineMate catalog
      </p>

      <div className="flex flex-wrap gap-2 mb-8">
        {genres.map((g) => (
          <button
            key={g.id}
            type="button"
            onClick={() => selectGenre(g)}
            className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition ${
              selectedGenre?.id === g.id
                ? "bg-primary text-white"
                : "bg-surface-variant text-gray-300 border border-white/10 hover:border-primary/60"
            }`}
          >
            {g.name}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 flex justify-center">
          <Spinner size="lg" />
        </div>
      ) : movies.length === 0 ? (
        <p className="text-gray-400">
          No movies available in {selectedGenre?.name || "this genre"} yet.
        </p>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
          {movies.map((m) => (
            <MovieCard key={m.id} movie={m} />
          ))}
        </div>
      )}
    </main>
  );
}
