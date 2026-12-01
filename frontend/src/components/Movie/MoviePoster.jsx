import { useEffect, useState } from "react";

const TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p";

const GENRE_GRADIENTS = {
  "Science Fiction": [
    "from-indigo-950 via-cyan-900 to-slate-950",
    "from-sky-950 via-blue-900 to-indigo-950",
  ],
  Action: [
    "from-red-950 via-orange-900 to-zinc-950",
    "from-rose-950 via-red-900 to-neutral-950",
  ],
  Adventure: [
    "from-amber-950 via-teal-900 to-slate-950",
    "from-emerald-950 via-cyan-900 to-zinc-950",
  ],
  Drama: [
    "from-stone-900 via-rose-950 to-neutral-950",
    "from-slate-900 via-amber-950 to-zinc-950",
  ],
  Crime: [
    "from-zinc-950 via-slate-800 to-red-950",
    "from-neutral-950 via-emerald-950 to-stone-950",
  ],
  Thriller: [
    "from-slate-950 via-purple-950 to-zinc-950",
    "from-zinc-950 via-rose-950 to-slate-950",
  ],
  Comedy: [
    "from-amber-900 via-rose-900 to-slate-950",
    "from-orange-900 via-fuchsia-950 to-zinc-950",
  ],
  Animation: [
    "from-teal-900 via-indigo-900 to-purple-950",
    "from-cyan-900 via-violet-900 to-slate-950",
  ],
  Family: [
    "from-emerald-900 via-sky-900 to-indigo-950",
    "from-teal-900 via-amber-900 to-slate-950",
  ],
  Fantasy: [
    "from-violet-950 via-fuchsia-900 to-slate-950",
    "from-purple-950 via-indigo-900 to-zinc-950",
  ],
  Romance: [
    "from-rose-950 via-pink-900 to-purple-950",
    "from-fuchsia-950 via-rose-900 to-slate-950",
  ],
  Music: [
    "from-amber-950 via-violet-900 to-slate-950",
    "from-indigo-950 via-rose-900 to-zinc-950",
  ],
  default: [
    "from-zinc-900 via-red-950 to-black",
    "from-slate-900 via-indigo-950 to-black",
  ],
};

function hashTitle(title) {
  let h = 0;
  for (let i = 0; i < title.length; i += 1) {
    h = (h * 31 + title.charCodeAt(i)) >>> 0;
  }
  return h;
}

export function buildTmdbPosterUrl(posterPath, size = "w342") {
  if (!posterPath || typeof posterPath !== "string") return null;
  const trimmed = posterPath.trim();
  if (!trimmed) return null;
  if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
    return trimmed;
  }
  const normalized = trimmed.startsWith("/") ? trimmed : `/${trimmed}`;
  return `${TMDB_IMAGE_BASE}/${size}${normalized}`;
}

export function getGenreFallbackStyle(title = "", genres = []) {
  const genreNames = Array.isArray(genres)
    ? genres
        .map((g) => (typeof g === "string" ? g : g?.name))
        .filter(Boolean)
    : [];
  const primaryGenre = genreNames[0] || "Cinema";
  const palette = GENRE_GRADIENTS[primaryGenre] || GENRE_GRADIENTS.default;
  const variantIdx = hashTitle(title || primaryGenre) % palette.length;
  return {
    gradient: palette[variantIdx],
    genreNames,
    primaryGenre,
  };
}

export default function MoviePoster({
  title = "Untitled Movie",
  releaseDate = "",
  genres = [],
  posterPath = null,
  size = "w342",
  className = "",
  compact = false,
}) {
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    setImgFailed(false);
  }, [posterPath]);

  const imgUrl = !imgFailed ? buildTmdbPosterUrl(posterPath, size) : null;
  const year = releaseDate ? String(releaseDate).slice(0, 4) : "";
  const { gradient, genreNames } = getGenreFallbackStyle(title, genres);
  const displayGenres = genreNames.slice(0, 2);

  return (
    <div
      className={`relative aspect-[2/3] w-full overflow-hidden bg-surface-variant ${className}`}
    >
      {imgUrl ? (
        <img
          src={imgUrl}
          alt={title}
          loading="lazy"
          onError={() => setImgFailed(true)}
          className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
        />
      ) : (
        <div
          data-testid="fallback-poster"
          aria-label={`${title} poster artwork`}
          className={`w-full h-full bg-gradient-to-br ${gradient} p-3 flex flex-col justify-between relative select-none transition-transform duration-300 group-hover:scale-105`}
        >
          <div className="absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_top_right,rgba(255,255,255,0.35),transparent_55%)] pointer-events-none" />
          <div className="relative z-10 flex items-center justify-between gap-1">
            <span className="text-[10px] uppercase tracking-widest text-white/75 font-semibold px-1.5 py-0.5 rounded bg-black/35 border border-white/15">
              {year || "FILM"}
            </span>
            <span className="text-[10px] text-primary font-bold tracking-wider">
              CINEMATE
            </span>
          </div>

          <div className="relative z-10 my-auto py-2">
            <div className="w-8 h-0.5 bg-primary mb-2 rounded-full" />
            <h4
              className={`font-bold text-white leading-tight tracking-tight drop-shadow ${
                compact ? "text-base" : "text-lg"
              } line-clamp-3`}
            >
              {title || "Untitled Movie"}
            </h4>
          </div>

          <div className="relative z-10 flex flex-wrap gap-1">
            {displayGenres.length > 0 ? (
              displayGenres.map((g) => (
                <span
                  key={g}
                  className="text-[10px] px-1.5 py-0.5 rounded bg-black/40 text-white/85 border border-white/10"
                >
                  {g}
                </span>
              ))
            ) : (
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-black/40 text-white/75 border border-white/10">
                Feature Film
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
