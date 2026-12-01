import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { getConversationHistory, sendChatMessage } from "../services/chatService";
import { addToWatchlist } from "../services/watchlistService";
import Spinner from "../components/UI/Spinner";
import MoviePoster from "../components/Movie/MoviePoster";

const SUGGESTED_PROMPTS = [
  "Recommend movies like Inception",
  "Find a suspenseful thriller",
  "Suggest a relaxing comedy",
  "Recommend movies based on my ratings",
  "Find thoughtful science-fiction movies",
];

const STORAGE_KEY = "cinemate_chat_conversation_id";

export default function Chat() {
  const [conversationId, setConversationId] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    return saved ? Number(saved) : null;
  });
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastFailedMessage, setLastFailedMessage] = useState(null);
  const [watchlistAdded, setWatchlistAdded] = useState({});
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    if (!conversationId) return;
    getConversationHistory(conversationId)
      .then((res) => {
        const restored = (res.data.messages || []).map((m) => ({
          role: m.role,
          content: m.content,
          recommendations: [],
        }));
        setMessages(restored);
      })
      .catch(() => {
        localStorage.removeItem(STORAGE_KEY);
        setConversationId(null);
      });
  }, [conversationId]);

  const submitMessage = async (textToSend) => {
    const trimmed = textToSend.trim();
    if (!trimmed || loading) return;

    setError(null);
    setLastFailedMessage(null);
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: trimmed, recommendations: [] }]);
    setLoading(true);

    try {
      const res = await sendChatMessage(trimmed, conversationId);
      const data = res.data;
      if (data.conversation_id) {
        setConversationId(data.conversation_id);
        localStorage.setItem(STORAGE_KEY, String(data.conversation_id));
      }
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.response,
          recommendations: data.recommendations || [],
          preferences: data.extracted_preferences,
        },
      ]);
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to reach CineMate AI assistant.");
      setLastFailedMessage(trimmed);
    } finally {
      setLoading(false);
    }
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    submitMessage(input);
  };

  const handleNewConversation = () => {
    localStorage.removeItem(STORAGE_KEY);
    setConversationId(null);
    setMessages([]);
    setError(null);
    setLastFailedMessage(null);
  };

  const handleAddWatchlist = async (movieId) => {
    try {
      await addToWatchlist(movieId);
      setWatchlistAdded((prev) => ({ ...prev, [movieId]: true }));
    } catch {
      setWatchlistAdded((prev) => ({ ...prev, [movieId]: true }));
    }
  };

  return (
    <main className="max-w-5xl mx-auto p-4 flex flex-col h-[calc(100vh-4.5rem)] text-onSurface">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-primary">💬 CineMate AI Chat</h1>
          <p className="text-xs text-onSurface/70">
            Ask for movie picks by mood, genre, rating, or similar titles
          </p>
        </div>
        <button
          type="button"
          onClick={handleNewConversation}
          className="px-3 py-1.5 text-sm bg-surface-variant border border-white/10 rounded hover:border-primary transition"
        >
          + New Conversation
        </button>
      </div>

      <div className="flex-1 overflow-y-auto rounded-lg bg-surface-variant/60 border border-white/10 p-4 space-y-4">
        {messages.length === 0 && !loading && (
          <div className="h-full flex flex-col items-center justify-center text-center py-8">
            <h2 className="text-lg font-semibold mb-2">Start a movie conversation</h2>
            <p className="text-sm text-onSurface/70 mb-5 max-w-md">
              Recommendations are powered by our hybrid ML engine and real catalog metadata.
            </p>
            <div className="flex flex-wrap justify-center gap-2 max-w-xl">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => submitMessage(prompt)}
                  className="px-3 py-1.5 text-xs rounded-full bg-surface border border-white/10 hover:border-primary transition"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
          >
            <div
              className={`max-w-2xl px-4 py-2.5 rounded-lg text-sm ${
                msg.role === "user"
                  ? "bg-primary text-onSurface"
                  : "bg-surface text-onSurface border border-white/10"
              }`}
            >
              {msg.content}
            </div>

            {msg.recommendations && msg.recommendations.length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 mt-3 w-full">
                {msg.recommendations.map((rec) => {
                  const year = rec.release_date
                    ? String(rec.release_date).slice(0, 4)
                    : "";
                  const genreText = (rec.genres || [])
                    .map((g) => g.name)
                    .filter(Boolean)
                    .join(", ");
                  return (
                    <div
                      key={rec.internal_id}
                      className="group bg-surface rounded-lg overflow-hidden border border-white/10 flex flex-col"
                    >
                      <MoviePoster
                        title={rec.title}
                        releaseDate={rec.release_date}
                        genres={rec.genres}
                        posterPath={rec.poster_path}
                        size="w342"
                        compact
                      />
                      <div className="p-3 flex-1 flex flex-col justify-between">
                        <div>
                          <h3 className="font-semibold text-sm truncate">{rec.title}</h3>
                          <p className="text-xs text-onSurface/70">
                            {year}
                            {year && genreText ? " • " : ""}
                            {genreText}
                          </p>
                          {rec.rating_avg != null && (
                            <p className="text-xs text-primary mt-1">
                              ⭐ {Number(rec.rating_avg).toFixed(1)}
                            </p>
                          )}
                          <p className="text-xs text-onBackground mt-2">{rec.reason}</p>
                        </div>
                        <div className="flex gap-2 mt-3">
                          <Link
                            to={`/movie/${rec.internal_id}`}
                            className="flex-1 text-center py-1 text-xs bg-surface-variant border border-white/10 rounded hover:border-primary transition"
                          >
                            View Details
                          </Link>
                          <button
                            type="button"
                            onClick={() => handleAddWatchlist(rec.internal_id)}
                            disabled={Boolean(watchlistAdded[rec.internal_id])}
                            className="flex-1 py-1 text-xs bg-primary text-onSurface rounded hover:bg-primary/80 transition disabled:opacity-60"
                          >
                            {watchlistAdded[rec.internal_id] ? "In Watchlist" : "+ Watchlist"}
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-sm text-onSurface/70">
            <Spinner size="sm" />
            <span>CineMate AI is finding recommendations...</span>
          </div>
        )}

        {error && (
          <div className="p-3 rounded bg-red-900/40 border border-red-500/50 text-red-200 text-sm flex items-center justify-between">
            <span>{error}</span>
            {lastFailedMessage && (
              <button
                type="button"
                onClick={() => submitMessage(lastFailedMessage)}
                className="px-3 py-1 bg-primary text-onSurface rounded text-xs"
              >
                Retry
              </button>
            )}
          </div>
        )}

        <div ref={endRef} />
      </div>

      <form onSubmit={handleFormSubmit} className="mt-3 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask for movie recommendations (e.g. 'Movies like Inception')..."
          className="flex-1 p-3 rounded bg-surface-variant text-onSurface border border-white/10 focus:outline-none focus:border-primary"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-5 py-3 bg-primary text-onSurface font-semibold rounded hover:bg-primary/80 transition disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </main>
  );
}
