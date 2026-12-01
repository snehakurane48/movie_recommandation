// src/pages/Watchlist.jsx
import { useEffect, useState } from "react";
import { getWatchlist, removeFromWatchlist } from "../services/watchlistService";
import MovieCard from "../components/Movie/MovieCard";
import Spinner from "../components/UI/Spinner";

export default function Watchlist() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchWatchlist = async () => {
    setLoading(true);
    try {
      const res = await getWatchlist();
      setItems(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to load watchlist.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWatchlist();
  }, []);

  const handleRemove = async (watchId) => {
    try {
      await removeFromWatchlist(watchId);
      setItems((prev) => prev.filter((i) => i.id !== watchId));
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) return <Spinner size="lg" />;
  if (error) return <p className="text-red-400">{error}</p>;
  if (!items?.length) return <p className="text-onSurface/70">Your watchlist is empty.</p>;

  return (
    <main className="max-w-7xl mx-auto p-4">
      <h2 className="text-2xl font-semibold text-onSurface mb-4">Your Watchlist</h2>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
        {items.map((watch) => (
          <div key={watch.id} className="relative">
            <MovieCard movie={watch.movie} />
            <button
              onClick={() => handleRemove(watch.id)}
              className="absolute top-2 right-2 bg-surface-variant text-primary rounded-full p-1 hover:bg-surface"
            >
              ✕
            </button>
          </div>
        ))}
      </div>
    </main>
  );
}
