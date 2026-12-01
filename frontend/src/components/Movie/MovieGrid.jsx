// src/components/Movie/MovieGrid.jsx
import { useEffect, useState } from "react";
import MovieCard from "./MovieCard";
import Spinner from "../UI/Spinner";
import { getMovies } from "../../services/movieService";

export default function MovieGrid({ title, queryParams = {} }) {
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const limit = 12; // movies per page

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getMovies({ ...queryParams, skip: (page - 1) * limit, limit });
      setMovies(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Unable to load movies.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, queryParams]);

  if (loading) return <Spinner size="lg" />;
  if (error) return <p className="text-red-400">{error}</p>;
  if (!movies?.length) return <p className="text-onSurface/70">No movies found.</p>;

  return (
    <section className="my-8">
      <h2 className="text-xl font-semibold text-onSurface mb-4">{title}</h2>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {movies.map((m) => (
          <MovieCard key={m.id} movie={m} />
        ))}
      </div>
      {/* Simple pagination controls */}
      <div className="flex justify-center mt-6 space-x-4">
        <button
          onClick={() => setPage((p) => Math.max(p - 1, 1))}
          disabled={page === 1}
          className="px-3 py-1 bg-surface-variant text-onSurface rounded disabled:opacity-50"
        >
          Prev
        </button>
        <span className="text-onSurface">Page {page}</span>
        <button
          onClick={() => setPage((p) => p + 1)}
          className="px-3 py-1 bg-surface-variant text-onSurface rounded"
        >
          Next
        </button>
      </div>
    </section>
  );
}
