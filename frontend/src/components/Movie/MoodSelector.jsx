import { useEffect, useState } from "react";
import { getMoodRecommendations, getMoods } from "../../services/moodService";
import MovieCard from "./MovieCard";
import Spinner from "../UI/Spinner";

export default function MoodSelector() {
  const [moods, setMoods] = useState([]);
  const [selectedMood, setSelectedMood] = useState("");
  const [moodText, setMoodText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    getMoods()
      .then((res) => setMoods(res.data))
      .catch(() => {});
  }, []);

  const fetchByMood = async (payload) => {
    setLoading(true);
    setError(null);
    try {
      const res = await getMoodRecommendations({ ...payload, limit: 5 });
      setResult(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Could not fetch mood recommendations.");
    } finally {
      setLoading(false);
    }
  };

  const handlePillClick = (moodKey) => {
    setSelectedMood(moodKey);
    setMoodText("");
    fetchByMood({ mood: moodKey });
  };

  const handleTextSubmit = (e) => {
    e.preventDefault();
    if (!moodText.trim()) return;
    setSelectedMood("");
    fetchByMood({ text: moodText.trim() });
  };

  return (
    <section className="my-6 p-4 rounded-lg bg-surface-variant border border-white/10">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
        <div>
          <h2 className="text-lg font-semibold text-onSurface">🎭 Mood-Based Picks</h2>
          <p className="text-xs text-onSurface/70">
            Select a mood or describe how you feel to tailor hybrid recommendations
          </p>
        </div>
        <form onSubmit={handleTextSubmit} className="flex gap-2">
          <input
            type="text"
            value={moodText}
            onChange={(e) => setMoodText(e.target.value)}
            placeholder="e.g. I feel stressed and want a light escape"
            className="px-3 py-1.5 rounded bg-surface text-sm text-onSurface border border-white/10 focus:outline-none focus:border-primary w-64"
          />
          <button
            type="submit"
            className="px-3 py-1.5 bg-primary text-onSurface text-sm rounded hover:bg-primary/80 transition"
          >
            Detect Mood
          </button>
        </form>
      </div>

      <div className="flex flex-wrap gap-2 mb-4">
        {moods.map((m) => (
          <button
            key={m.key}
            type="button"
            onClick={() => handlePillClick(m.key)}
            className={`px-3 py-1 rounded-full text-xs font-medium transition ${
              selectedMood === m.key
                ? "bg-primary text-onSurface"
                : "bg-surface text-onSurface/80 hover:bg-surface/60 border border-white/10"
            }`}
          >
            {m.label}
          </button>
        ))}
      </div>

      {loading && <Spinner size="md" />}
      {error && <p className="text-sm text-red-400">{error}</p>}

      {result && !loading && (
        <div className="mt-4">
          <div className="flex flex-wrap items-center gap-2 mb-3 text-xs text-onSurface/80">
            <span className="px-2 py-0.5 rounded bg-primary/20 text-primary font-semibold uppercase">
              Mood: {result.detected_mood} ({Math.round(result.confidence * 100)}%)
            </span>
            <span>Genres: {result.target_genres.join(", ")}</span>
          </div>
          {result.recommendations.length === 0 ? (
            <p className="text-sm text-onSurface/70">No unseen recommendations matched this mood.</p>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-4">
              {result.recommendations.map((rec) => (
                <div key={rec.internal_id} className="flex flex-col">
                  <MovieCard
                    movie={{
                      id: rec.internal_id,
                      title: rec.title,
                      release_date: rec.release_date,
                      rating_avg: rec.rating_avg,
                      poster_path: rec.poster_path,
                      genres: rec.genres,
                    }}
                  />
                  <p className="text-[11px] text-onSurface/70 mt-1 line-clamp-2">
                    {rec.reason}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
