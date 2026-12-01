// src/pages/Profile.jsx
import { useEffect, useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { getWatched, unmarkWatched } from "../services/watchedService";
import MovieCard from "../components/Movie/MovieCard";
import Spinner from "../components/UI/Spinner";

export default function Profile() {
  const { user, logout } = useAuth();
  const [watched, setWatched] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getWatched()
      .then((res) => setWatched(res.data || []))
      .catch(() => setWatched([]))
      .finally(() => setLoading(false));
  }, []);

  const handleUnwatch = async (movieId) => {
    try {
      await unmarkWatched(movieId);
      setWatched((prev) => prev.filter((item) => item.movie_id !== movieId));
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <main className="max-w-5xl mx-auto p-4 text-onSurface">
      <div className="bg-surface-variant p-6 rounded-lg mb-8 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold mb-2">Profile</h1>
          <p className="text-sm"><strong>Name:</strong> {user?.display_name || "-"}</p>
          <p className="text-sm"><strong>Email:</strong> {user?.email}</p>
        </div>
        <button
          onClick={logout}
          className="px-4 py-2 bg-primary text-onSurface rounded hover:bg-primary/80 transition self-start"
        >
          Logout
        </button>
      </div>

      <section>
        <h2 className="text-xl font-semibold mb-4">Watched Movies ({watched.length})</h2>
        {loading ? (
          <Spinner size="md" />
        ) : watched.length === 0 ? (
          <p className="text-onSurface/70">You have not marked any movies as watched yet.</p>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
            {watched.map((entry) => (
              <div key={entry.id} className="relative">
                {entry.movie && <MovieCard movie={entry.movie} />}
                <button
                  type="button"
                  onClick={() => handleUnwatch(entry.movie_id)}
                  title="Remove watched status"
                  className="mt-2 w-full py-1 text-xs bg-surface-variant border border-white/10 rounded hover:border-primary transition"
                >
                  Unmark Watched
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
