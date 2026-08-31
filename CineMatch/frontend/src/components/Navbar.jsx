import { useState, useEffect, useRef, useCallback } from "react";
import { Link, useLocation } from "react-router-dom";
import { searchMovies } from "../api/api";

export default function Navbar({ onSearch, onMovieSelect }) {
  const [query, setQuery]       = useState("");
  const [suggestions, setSugg]  = useState([]);
  const [open, setOpen]         = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const debounceRef             = useRef(null);
  const location                = useLocation();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const handleInput = useCallback((e) => {
    const val = e.target.value;
    setQuery(val);
    clearTimeout(debounceRef.current);
    if (val.length < 2) { setSugg([]); setOpen(false); return; }
    debounceRef.current = setTimeout(async () => {
      try {
        const res = await searchMovies(val, 8);
        setSugg(res);
        setOpen(res.length > 0);
      } catch { setSugg([]); }
    }, 300);
  }, []);

  const handleSelect = (movie) => {
    setQuery(movie.title);
    setOpen(false);
    onMovieSelect && onMovieSelect(movie);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSearch && onSearch(query);
    setOpen(false);
  };

  return (
    <nav className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
      scrolled ? "bg-zinc-950/95 backdrop-blur-md shadow-lg shadow-black/50" : "bg-gradient-to-b from-black/80 to-transparent"
    }`}>
      <div className="max-w-7xl mx-auto px-4 h-16 flex items-center gap-6">
        {/* Logo */}
        <Link to="/" className="text-amber-400 font-black text-2xl tracking-tight shrink-0" style={{ fontFamily: "'Georgia', serif", letterSpacing: "-0.03em" }}>
          Cine<span className="text-white">Match</span>
        </Link>

        {/* Nav links */}
        <div className="hidden md:flex gap-1">
          {[{ to: "/", label: "Home" }, { to: "/mylist", label: "My List" }].map(({ to, label }) => (
            <Link key={to} to={to}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                location.pathname === to ? "text-white bg-white/10" : "text-zinc-400 hover:text-white"
              }`}>
              {label}
            </Link>
          ))}
        </div>

        {/* Search */}
        <form onSubmit={handleSubmit} className="relative flex-1 max-w-md ml-auto">
          <div className="relative">
            <span className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400 text-sm">🔍</span>
            <input
              value={query}
              onChange={handleInput}
              onFocus={() => suggestions.length > 0 && setOpen(true)}
              onBlur={() => setTimeout(() => setOpen(false), 150)}
              placeholder="Search movies..."
              className="w-full bg-zinc-800/80 border border-zinc-700 text-white text-sm pl-9 pr-4 py-2 rounded-lg placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-400/50 focus:border-amber-400/50 transition-all"
            />
          </div>

          {open && suggestions.length > 0 && (
            <div className="absolute top-full mt-1 left-0 right-0 bg-zinc-900 border border-zinc-700 rounded-xl shadow-2xl overflow-hidden z-50">
              {suggestions.map((m, i) => (
                <button key={i} type="button" onMouseDown={() => handleSelect(m)}
                  className="w-full text-left px-4 py-2.5 hover:bg-zinc-800 transition-colors flex items-center justify-between gap-3 group">
                  <span className="text-white text-sm font-medium truncate">{m.title}</span>
                  <span className="text-zinc-500 text-xs shrink-0">{m.year} · {m.genre}</span>
                </button>
              ))}
            </div>
          )}
        </form>
      </div>
    </nav>
  );
}
