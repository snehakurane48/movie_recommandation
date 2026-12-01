import { useRef } from "react";
import MovieCard from "./MovieCard";

export default function MovieRow({ title, movies = [], badge = null }) {
  const rowRef = useRef(null);

  if (!movies || movies.length === 0) return null;

  const scroll = (direction) => {
    if (!rowRef.current) return;
    const delta = direction === "left" ? -520 : 520;
    rowRef.current.scrollBy({ left: delta, behavior: "smooth" });
  };

  return (
    <section className="my-8 relative group/row">
      <div className="flex items-center justify-between mb-3 px-1">
        <div className="flex items-center gap-2.5">
          <h2 className="text-lg sm:text-xl font-bold text-white tracking-tight">
            {title}
          </h2>
          {badge && (
            <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/20 text-primary border border-primary/30 font-semibold">
              {badge}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => scroll("left")}
            aria-label={`Scroll ${title} left`}
            className="w-8 h-8 rounded-full bg-surface-variant/90 border border-white/10 text-white hover:border-primary hover:bg-primary/80 transition flex items-center justify-center text-sm"
          >
            ‹
          </button>
          <button
            type="button"
            onClick={() => scroll("right")}
            aria-label={`Scroll ${title} right`}
            className="w-8 h-8 rounded-full bg-surface-variant/90 border border-white/10 text-white hover:border-primary hover:bg-primary/80 transition flex items-center justify-center text-sm"
          >
            ›
          </button>
        </div>
      </div>

      <div
        ref={rowRef}
        className="flex gap-3.5 overflow-x-auto scroll-smooth snap-x no-scrollbar pb-2 px-1"
      >
        {movies.map((movie) => (
          <div key={movie.id} className="w-36 sm:w-44 md:w-48 shrink-0 snap-start">
            <MovieCard movie={movie} subtitle={movie.reason || null} />
          </div>
        ))}
      </div>
    </section>
  );
}
