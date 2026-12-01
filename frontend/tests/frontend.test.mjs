import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import axios from "axios";
import { build } from "esbuild";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendDir = path.resolve(__dirname, "..");

async function compileAndLoad(entryRelPath) {
  const outfile = path.join(
    frontendDir,
    "node_modules",
    ".tmp-test-" + entryRelPath.replace(/[^a-zA-Z0-9]/g, "_") + ".mjs"
  );
  await build({
    entryPoints: [path.join(frontendDir, entryRelPath)],
    bundle: true,
    platform: "node",
    format: "esm",
    outfile,
    jsx: "automatic",
    external: ["react", "react-dom", "react-router-dom", "axios"],
    loader: { ".jpg": "dataurl", ".png": "dataurl", ".css": "empty" },
    define: {
      "import.meta.env": JSON.stringify({ VITE_API_URL: "http://127.0.0.1:8000" }),
    },
  });
  return import(pathToFileURL(outfile).href);
}

test("App defines all Netflix-style routes including /movies, /genres, /chat, /dashboard, /movie/:id, /watchlist, /profile", () => {
  const appSrc = fs.readFileSync(path.join(frontendDir, "src/App.jsx"), "utf8");
  for (const route of [
    "/login",
    "/register",
    "/dashboard",
    "/movies",
    "/genres",
    "/chat",
    "/movie/:id",
    "/watchlist",
    "/profile",
  ]) {
    assert.ok(appSrc.includes(`path="${route}"`), `Missing route ${route}`);
  }
});

test("Header navigation includes Home, Movies, Genres, My Watchlist, AI Chat, and Profile links", () => {
  const headerSrc = fs.readFileSync(
    path.join(frontendDir, "src/components/Layout/Header.jsx"),
    "utf8"
  );
  for (const toPath of ["/dashboard", "/movies", "/genres", "/watchlist", "/chat", "/profile"]) {
    assert.ok(headerSrc.includes(`to="${toPath}"`), `Missing nav link ${toPath}`);
  }
});

test("Dashboard includes HeroBanner, horizontal MovieRow sections, MoodSelector, and Genre collections", () => {
  const dashSrc = fs.readFileSync(path.join(frontendDir, "src/pages/Dashboard.jsx"), "utf8");
  assert.ok(dashSrc.includes("HeroBanner"));
  assert.ok(dashSrc.includes("MovieRow"));
  assert.ok(dashSrc.includes("Recommended For You"));
  assert.ok(dashSrc.includes("Because You Watched"));
  assert.ok(dashSrc.includes("Trending Now"));
  assert.ok(dashSrc.includes("Popular Movies"));
  assert.ok(dashSrc.includes("Latest Releases"));
  assert.ok(dashSrc.includes("Top Rated Movies"));
  assert.ok(dashSrc.includes("MoodSelector"));
});

test("MovieDetail integrates backdrop, cast, trailer, watched status, likes/dislikes, ratings, watchlist, and similar row", () => {
  const detailSrc = fs.readFileSync(
    path.join(frontendDir, "src/pages/MovieDetail.jsx"),
    "utf8"
  );
  assert.ok(detailSrc.includes("backdrop_path"));
  assert.ok(detailSrc.includes("movie.cast"));
  assert.ok(detailSrc.includes("movie.trailer_key"));
  assert.ok(detailSrc.includes("markWatched"));
  assert.ok(detailSrc.includes("createInteraction"));
  assert.ok(detailSrc.includes("getSimilarMovies"));
  assert.ok(detailSrc.includes("RatingStars"));
  assert.ok(detailSrc.includes("MoviePoster"));
});

test("Chat page integrates conversation memory, suggested prompts, and MoviePoster", () => {
  const chatSrc = fs.readFileSync(path.join(frontendDir, "src/pages/Chat.jsx"), "utf8");
  assert.ok(chatSrc.includes("sendChatMessage"));
  assert.ok(chatSrc.includes("getConversationHistory"));
  assert.ok(chatSrc.includes("SUGGESTED_PROMPTS"));
  assert.ok(chatSrc.includes("New Conversation"));
  assert.ok(chatSrc.includes("addToWatchlist"));
  assert.ok(chatSrc.includes("MoviePoster"));
});

test("MoviePoster builds TMDB URLs, handles null/broken posters, and generates unique genre fallbacks", async () => {
  const posterMod = await compileAndLoad("src/components/Movie/MoviePoster.jsx");
  assert.equal(
    posterMod.buildTmdbPosterUrl("/abc123.jpg", "w342"),
    "https://image.tmdb.org/t/p/w342/abc123.jpg"
  );
  assert.equal(
    posterMod.buildTmdbPosterUrl("abc123.jpg", "w500"),
    "https://image.tmdb.org/t/p/w500/abc123.jpg"
  );
  assert.equal(posterMod.buildTmdbPosterUrl(null), null);
  assert.equal(posterMod.buildTmdbPosterUrl("   "), null);

  const scifiStyle = posterMod.getGenreFallbackStyle("Inception", [{ name: "Science Fiction" }]);
  const comedyStyle = posterMod.getGenreFallbackStyle("The Grand Budapest Hotel", [{ name: "Comedy" }]);
  assert.notEqual(scifiStyle.gradient, comedyStyle.gradient);
  assert.equal(scifiStyle.primaryGenre, "Science Fiction");

  const posterSrc = fs.readFileSync(
    path.join(frontendDir, "src/components/Movie/MoviePoster.jsx"),
    "utf8"
  );
  assert.ok(posterSrc.includes("onError={() => setImgFailed(true)}"));
  assert.ok(posterSrc.includes('data-testid="fallback-poster"'));
});

test("Frontend source code never references TMDB_API_KEY", () => {
  const srcRoot = path.join(frontendDir, "src");
  const walk = (dir) =>
    fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
      const full = path.join(dir, entry.name);
      return entry.isDirectory() ? walk(full) : [full];
    });
  for (const file of walk(srcRoot)) {
    if (/\.(js|jsx|ts|tsx)$/.test(file)) {
      const text = fs.readFileSync(file, "utf8");
      assert.ok(!text.includes("TMDB_API_KEY"), `Found TMDB_API_KEY in ${file}`);
    }
  }
});

test("Frontend service modules issue requests to exact backend endpoints", async () => {
  globalThis.localStorage = {
    _data: { access_token: "test-jwt" },
    getItem(k) {
      return this._data[k] ?? null;
    },
    setItem(k, v) {
      this._data[k] = String(v);
    },
    removeItem(k) {
      delete this._data[k];
    },
  };

  const calls = [];
  axios.defaults.adapter = async (config) => {
    calls.push({
      method: config.method,
      url: config.url,
      auth: config.headers?.Authorization,
      data: config.data,
      params: config.params,
    });
    return { status: 200, data: {}, headers: {}, config };
  };

  const watchedMod = await compileAndLoad("src/services/watchedService.ts");
  const moodMod = await compileAndLoad("src/services/moodService.ts");
  const chatMod = await compileAndLoad("src/services/chatService.ts");
  const movieMod = await compileAndLoad("src/services/movieService.ts");

  await watchedMod.markWatched(3);
  await watchedMod.getWatched();
  await watchedMod.unmarkWatched(3);
  await moodMod.getMoods();
  await moodMod.getMoodRecommendations({ mood: "happy", limit: 5 });
  await chatMod.sendChatMessage("Movies like Inception", 12);
  await chatMod.getConversationHistory(12);
  await movieMod.getHybridRecommendations(10);
  await movieMod.getSimilarMovies(1, 5);
  await movieMod.getBecauseYouWatched(10);
  await movieMod.getNowPlaying({ limit: 12 });
  await movieMod.getTopRated({ limit: 12 });
  await movieMod.getUpcoming({ limit: 12 });
  await movieMod.getGenres();
  await movieMod.searchMovies("Inception");

  const urls = calls.map((c) => `${c.method?.toUpperCase()} ${c.url}`);
  assert.ok(calls.every((c) => c.auth === "Bearer test-jwt"));
  assert.deepEqual(urls, [
    "POST /api/v1/watched/",
    "GET /api/v1/watched/",
    "DELETE /api/v1/watched/3",
    "GET /api/v1/moods",
    "POST /api/v1/recommendations/mood",
    "POST /api/v1/agent/chat",
    "GET /api/v1/agent/conversations/12",
    "GET /api/v1/recommendations/hybrid",
    "GET /api/v1/recommendations/similar/1",
    "GET /api/v1/recommendations/because-you-watched",
    "GET /api/v1/movies/now-playing",
    "GET /api/v1/movies/top-rated",
    "GET /api/v1/movies/upcoming",
    "GET /api/v1/movies/genres",
    "GET /api/v1/movies/search",
  ]);
});
