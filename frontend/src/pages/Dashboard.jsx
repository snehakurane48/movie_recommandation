// src/pages/Dashboard.jsx
import { useEffect, useState } from "react";
import HeroBanner from "../components/Movie/HeroBanner";
import MovieRow from "../components/Movie/MovieRow";
import MovieCard from "../components/Movie/MovieCard";
import MoodSelector from "../components/Movie/MoodSelector";
import Spinner from "../components/UI/Spinner";
import {
  getBecauseYouWatched,
  getHybridRecommendations,
  getMoviesByGenre,
  getNowPlaying,
  getPopular,
  getTopRated,
  getTrending,
  searchMovies,
} from "../services/movieService";

const GENRE_ROWS = [
  { id: 28, title: "Action & Adrenaline" },
  { id: 35, title: "Comedy Collection" },
  { id: 10749, title: "Romance" },
  { id: 53, title: "Thrillers" },
  { id: 878, title: "Sci-Fi Worlds" },
];

function mapHybridToMovie(rec) {
  return {
    id: rec.internal_id,
    title: rec.title,
    overview: rec.overview,
    release_date: rec.release_date,
    rating_avg: rec.rating_avg,
    poster_path: rec.poster_path,
    backdrop_path: rec.backdrop_path,
    genres: rec.genres,
    reason: rec.reason,
  };
}

export default function Dashboard() {
  const [loading, setLoading] = useState(true);
  const [heroMovie, setHeroMovie] = useState(null);
  const [recommended, setRecommended] = useState([]);
  const [becauseWatched, setBecauseWatched] = useState({ source: null, items: [] });
  const [trending, setTrending] = useState([]);
  const [popular, setPopular] = useState([]);
  const [nowPlaying, setNowPlaying] = useState([]);
  const [topRated, setTopRated] = useState([]);
  const [genreCollections, setGenreCollections] = useState({});

  const [searchTerm, setSearchTerm] = useState("");
  const [searchResult, setSearchResult] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);

  useEffect(() => {
    let active = true;
    const loadFeeds = async () => {
      setLoading(true);
      try {
        const [
          hybridRes,
          becauseRes,
          trendingRes,
          popularRes,
          nowPlayingRes,
          topRatedRes,
          ...genreResults
        ] = await Promise.allSettled([
          getHybridRecommendations(12),
          getBecauseYouWatched(10),
          getTrending({ limit: 12 }),
          getPopular({ limit: 12 }),
          getNowPlaying({ limit: 12 }),
          getTopRated({ limit: 12 }),
          ...GENRE_ROWS.map((g) => getMoviesByGenre(g.id, { limit: 12 })),
        ]);

        if (!active) return;

        const trendList = trendingRes.status === "fulfilled" ? trendingRes.value.data : [];
        const popList = popularRes.status === "fulfilled" ? popularRes.value.data : [];
        const hybridRaw =
          hybridRes.status === "fulfilled" ? hybridRes.value.data.recommendations || [] : [];
        const hybridMovies =
          hybridRaw.length > 0 ? hybridRaw.map(mapHybridToMovie) : trendList.length > 0 ? trendList : popList;

        setRecommended(hybridMovies);
        setTrending(trendList);
        setPopular(popList);
        setNowPlaying(nowPlayingRes.status === "fulfilled" ? nowPlayingRes.value.data : []);
        setTopRated(topRatedRes.status === "fulfilled" ? topRatedRes.value.data : []);

        if (becauseRes.status === "fulfilled" && becauseRes.value.data?.source_movie) {
          setBecauseWatched({
            source: becauseRes.value.data.source_movie,
            items: becauseRes.value.data.recommendations || [],
          });
        }

        const genreMap = {};
        GENRE_ROWS.forEach((g, idx) => {
          const res = genreResults[idx];
          if (res?.status === "fulfilled" && Array.isArray(res.value.data)) {
            genreMap[g.id] = res.value.data;
          }
        });
        setGenreCollections(genreMap);

        setHeroMovie(trendList[0] || hybridMovies[0] || popList[0] || null);
      } finally {
        if (active) setLoading(false);
      }
    };

    loadFeeds();
    return () => {
      active = false;
    };
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!searchTerm.trim()) {
      setSearchResult(null);
      return;
    }
    setSearchLoading(true);
    setSearchError(null);
    try {
      const res = await searchMovies(searchTerm.trim());
      setSearchResult(res.data);
    } catch (e) {
      setSearchError(e.response?.data?.detail || "Search failed");
    } finally {
      setSearchLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[70vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="pb-12">
      <HeroBanner movie={heroMovie} />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 -mt-6 relative z-20">
        {/* Inline TMDB + Catalog Search */}
        <form onSubmit={handleSearch} className="flex mb-6 shadow-xl">
          <input
            type="text"
            placeholder="Search movies by title or keyword..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="flex-1 p-3 rounded-l bg-surface-variant/95 text-onSurface border border-white/10 focus:outline-none focus:border-primary"
          />
          <button
            type="submit"
            className="px-5 bg-primary text-white font-semibold rounded-r hover:bg-primary/80 transition"
          >
            Search
          </button>
        </form>

        {searchLoading && <Spinner size="lg" />}
        {searchError && <p className="text-red-400 mb-4">{searchError}</p>}
        {searchResult && (
          <section className="my-8">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-white">Search Results</h2>
              <button
                type="button"
                onClick={() => {
                  setSearchResult(null);
                  setSearchTerm("");
                }}
                className="text-xs text-gray-300 hover:text-primary"
              >
                Clear search
              </button>
            </div>
            {searchResult.length === 0 ? (
              <p className="text-onSurface/70">No movies matched your search.</p>
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
                {searchResult.map((m) => (
                  <MovieCard key={m.id} movie={m} />
                ))}
              </div>
            )}
          </section>
        )}

        <MovieRow
          title="Recommended For You"
          badge="Hybrid ML"
          movies={recommended}
        />

        {becauseWatched.source && becauseWatched.items.length > 0 && (
          <MovieRow
            title={`Because You Watched ${becauseWatched.source.title}`}
            badge="Similar Picks"
            movies={becauseWatched.items}
          />
        )}

        <MovieRow title="Trending Now" movies={trending} />
        <MovieRow title="Popular Movies" movies={popular} />
        <MovieRow title="Latest Releases" movies={nowPlaying} />
        <MovieRow title="Top Rated Movies" movies={topRated} />

        <MoodSelector />

        {GENRE_ROWS.map((g) => (
          <MovieRow
            key={g.id}
            title={g.title}
            movies={genreCollections[g.id] || []}
          />
        ))}
      </main>
    </div>
  );
}
