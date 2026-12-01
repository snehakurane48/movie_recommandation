// src/components/Layout/Header.jsx
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";
import { useState } from "react";

export default function Header() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [quickSearch, setQuickSearch] = useState("");

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    const q = quickSearch.trim();
    if (!q) return;
    setMobileOpen(false);
    navigate(`/movies?search=${encodeURIComponent(q)}`);
  };

  const navLinkClass = (path) =>
    `text-sm font-medium transition ${
      location.pathname === path ? "text-primary font-semibold" : "text-gray-200 hover:text-white"
    }`;

  return (
    <header className="sticky top-0 z-40 bg-black/85 backdrop-blur-md border-b border-white/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16 gap-4">
        <div className="flex items-center gap-6">
          <Link to="/dashboard" className="text-xl sm:text-2xl font-extrabold tracking-tight text-primary shrink-0">
            🎬 CineMate AI
          </Link>
          <nav className="hidden lg:flex items-center space-x-5">
            <Link to="/dashboard" className={navLinkClass("/dashboard")}>Home</Link>
            <Link to="/movies" className={navLinkClass("/movies")}>Movies</Link>
            <Link to="/genres" className={navLinkClass("/genres")}>Genres</Link>
            <Link to="/watchlist" className={navLinkClass("/watchlist")}>My Watchlist</Link>
            <Link to="/chat" className={navLinkClass("/chat")}>AI Chat</Link>
            <Link to="/profile" className={navLinkClass("/profile")}>Profile</Link>
          </nav>
        </div>

        <div className="flex items-center space-x-3">
          <form onSubmit={handleSearchSubmit} className="hidden sm:flex items-center">
            <input
              type="text"
              value={quickSearch}
              onChange={(e) => setQuickSearch(e.target.value)}
              placeholder="Search titles..."
              className="w-40 md:w-52 px-3 py-1.5 text-xs rounded-l bg-surface-variant text-white border border-white/15 focus:outline-none focus:border-primary"
            />
            <button
              type="submit"
              className="px-3 py-1.5 text-xs bg-primary text-white font-semibold rounded-r hover:bg-primary/80 transition"
            >
              Search
            </button>
          </form>
          <span className="hidden xl:inline text-xs text-gray-400">{user?.email}</span>
          <button
            onClick={handleLogout}
            className="px-3 py-1.5 text-xs sm:text-sm bg-primary text-white font-medium rounded hover:bg-primary/80 transition"
          >
            Logout
          </button>
          <button
            type="button"
            onClick={() => setMobileOpen((o) => !o)}
            className="lg:hidden px-2.5 py-1 rounded border border-white/15 text-white"
            aria-label="Toggle navigation"
          >
            ☰
          </button>
        </div>
      </div>

      {mobileOpen && (
        <nav className="lg:hidden px-4 pb-4 pt-2 flex flex-col space-y-2.5 border-t border-white/10 bg-black/95">
          <form onSubmit={handleSearchSubmit} className="flex sm:hidden pb-2">
            <input
              type="text"
              value={quickSearch}
              onChange={(e) => setQuickSearch(e.target.value)}
              placeholder="Search movies..."
              className="flex-1 px-3 py-1.5 text-xs rounded-l bg-surface-variant text-white border border-white/15"
            />
            <button type="submit" className="px-3 py-1.5 text-xs bg-primary text-white rounded-r">
              Go
            </button>
          </form>
          <Link to="/dashboard" onClick={() => setMobileOpen(false)} className={navLinkClass("/dashboard")}>Home</Link>
          <Link to="/movies" onClick={() => setMobileOpen(false)} className={navLinkClass("/movies")}>Movies</Link>
          <Link to="/genres" onClick={() => setMobileOpen(false)} className={navLinkClass("/genres")}>Genres</Link>
          <Link to="/watchlist" onClick={() => setMobileOpen(false)} className={navLinkClass("/watchlist")}>My Watchlist</Link>
          <Link to="/chat" onClick={() => setMobileOpen(false)} className={navLinkClass("/chat")}>AI Chat</Link>
          <Link to="/profile" onClick={() => setMobileOpen(false)} className={navLinkClass("/profile")}>Profile</Link>
        </nav>
      )}
    </header>
  );
}
