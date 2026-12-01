import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import MovieCard from "../components/Movie/MovieCard";
import Spinner from "../components/UI/Spinner";
import {
  getMovies,
  getNowPlaying,
  getPopular,
  getTopRated,
  getTrending,
  getUpcoming,
  searchMovies,
} from "../services/movieService";

const TABS = [
  { key: "all", label: "All Catalog" },
  { key: "trending", label: "Trending" },
  { key: "popular", label: "Popular" },
  { key: "now_playing", label: "Latest Releases" },
  { key: "top_rated", label: "Top Rated" },
  { key: "upcoming", label: "Upcoming" },
];

export default function Movies() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get("search") || "";

  const [activeTab, setActiveTab] = useState("all");
  const [query, setQuery] = useState(initialQuery);
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const qParam = searchParams.get("search") || "";
    setQuery(qParam);
    if (qParam) {
      runSearch(qParam);
    } else {
      loadTab(activeTab);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const loadTab = async (tabKey) => {
    setActiveTab(tabKey);
    setLoading(true);
    setError(null);
    try {
      let res;
      if (tabKey === "trending") res = await getTrending({ limit: 24 });
      else if (tabKey === "popular") res = await getPopular({ limit: 24 });
      else if (tabKey === "now_playing") res = await getNowPlaying({ limit: 24 });
      else if (tabKey === "top_rated") res = await getTopRated({ limit: 24 });
      else if (tabKey === "upcoming") res = await getUpcoming({ limit: 24 });
      else res = await getMovies({ limit: 48 });
      setMovies(res.data || []);
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to load movies.");
    } finally {
      setLoading(false);
    }
  };

  const runSearch = async (term) => {
    setLoading(true);
    setError(null);
    try {
      const res = await searchMovies(term, { limit: 24 });
      setMovies(res.data || []);
    } catch (e) {
      setError(e.response?.data?.detail || "Search failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const cleaned = query.trim();
    if (cleaned) {
      setSearchParams({ search: cleaned });
    } else {
      setSearchParams({});
      loadTab(activeTab);
    }
  };

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
        <h1 className="text-2xl sm:text-3xl font-bold text-white">Browse Movies</h1>
        <form onSubmit={handleSubmit} className="flex w-full md:w-96">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search TMDB & catalog..."
            className="flex-1 p-2.5 rounded-l bg-surface-variant text-white border border-white/10 focus:outline-none focus:border-primary text-sm"
          />
          <button
            type="submit"
            className="px-4 bg-primary text-white text-sm font-semibold rounded-r hover:bg-primary/80 transition"
          >
            Search
          </button>
        </form>
      </div>

      <div className="flex flex-wrap gap-2 mb-6">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => {
              setQuery("");
              setSearchParams({});
              loadTab(t.key);
            }}
            className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition ${
              !searchParams.get("search") && activeTab === t.key
                ? "bg-primary text-white"
                : "bg-surface-variant text-gray-300 border border-white/10 hover:border-primary/60"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 flex justify-center">
          <Spinner size="lg" />
        </div>
      ) : error ? (
        <p className="text-red-400">{error}</p>
      ) : movies.length === 0 ? (
        <p className="text-gray-400">No movies found.</p>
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
