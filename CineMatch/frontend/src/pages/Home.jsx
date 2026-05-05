import { useState, useEffect, useCallback } from "react";
import { getTrending, getRecommend, searchMovies, getPosterUrl } from "../api/api";
import { useUser } from "../context/UserContext";
import MovieCard from "../components/MovieCard";
import MovieModal from "../components/MovieModal";
import Navbar from "../components/Navbar";

export default function Home() {
  const { userId, prefs } = useUser();
  const [trending,    setTrending]    = useState([]);
  const [recs,        setRecs]        = useState([]);
  const [recTitle,    setRecTitle]    = useState("");
  const [explanation, setExplanation] = useState("");
  const [modalMovie,  setModalMovie]  = useState(null);
  const [heroPoster,  setHeroPoster]  = useState(null);
  const [loading,     setLoading]     = useState(false);
  const [error,       setError]       = useState("");

  useEffect(() => {
    getTrending().then(setTrending).catch(() => {});
  }, []);

  // Auto-recommend based on first liked movie
  useEffect(() => {
    if (prefs.liked.length > 0 && recs.length === 0) {
      fetchRecs(prefs.liked[0]);
    }
  }, [prefs.liked]);

  useEffect(() => {
    const movie = recs[0] || trending[0];
    if (!movie) return;
    getPosterUrl(movie.tmdb_id || movie.id, movie.title)
      .then(setHeroPoster)
      .catch(() => setHeroPoster(null));
  }, [recs, trending]);

  const fetchRecs = useCallback(async (title) => {
    if (!title.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await getRecommend(title, userId);
      setRecs(data.recommendations || []);
      setRecTitle(title);
      setExplanation(data.explanation || "");
    } catch (e) {
      setError(`"${title}" not found. Try another movie.`);
      setRecs([]);
    } finally {
      setLoading(false);
    }
  }, [userId]);

  const handleMovieSelect = (movie) => {
    setModalMovie(movie);
    fetchRecs(movie.title);
  };

  const handleModalNav = (movie) => {
    setModalMovie(movie);
  };

  const Section = ({ title, movies, showRank }) => (
    movies.length > 0 ? (
      <section className="mb-10">
        <h2 className="text-white text-xl font-bold mb-4 px-1">{title}</h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3">
          {movies.map((m, i) => (
            <MovieCard key={m.title + i} movie={{ ...m, rank: i + 1 }} showRank={showRank}
              onClick={() => setModalMovie(m)} />
          ))}
        </div>
      </section>
    ) : null
  );

  return (
    <div className="min-h-screen bg-zinc-950 text-white">
      <Navbar
        onSearch={fetchRecs}
        onMovieSelect={handleMovieSelect}
      />

      {/* Hero search area */}
      <div
        className="pt-24 pb-8 px-4 max-w-7xl mx-auto relative overflow-hidden rounded-[2rem] shadow-2xl"
        style={heroPoster ? {
          backgroundImage: `url(${heroPoster})`,
          backgroundSize: "cover",
          backgroundPosition: "center",
        } : undefined}
      >
        <div className="absolute inset-0 bg-black/80 backdrop-blur-xl" />
        <div className="relative text-center mb-8">
          <h1 className="text-4xl md:text-5xl font-black mb-2" style={{ fontFamily: "Georgia, serif" }}>
            Cine<span className="text-amber-400">Match</span>
          </h1>
          <p className="text-zinc-300 text-sm max-w-2xl mx-auto">
            Tell us a movie you love and we'll find 10 you'll enjoy just as much.
          </p>
        </div>

        {/* Inline search */}
        <div className="max-w-lg mx-auto flex gap-2 relative">
          <SearchBox onSearch={fetchRecs} />
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 pb-16">
        {/* Error */}
        {error && (
          <div className="mb-6 bg-red-500/10 border border-red-500/30 text-red-400 rounded-xl px-4 py-3 text-sm">
            {error}
          </div>
        )}

        {/* Recommendations */}
        {loading ? (
          <LoadingGrid title={`Finding movies like "${recTitle}"...`} />
        ) : recs.length > 0 ? (
          <section className="mb-10">
            <div className="flex items-start justify-between mb-4 px-1">
              <div>
                <h2 className="text-white text-xl font-bold">Because you liked <span className="text-amber-400">{recTitle}</span></h2>
                {explanation && <p className="text-zinc-500 text-xs mt-0.5">{explanation}</p>}
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
              {recs.map((m, i) => (
                <MovieCard key={m.title + i} movie={{ ...m, rank: i + 1 }} showRank
                  onClick={() => setModalMovie(m)} />
              ))}
            </div>
          </section>
        ) : null}

        {/* Trending */}
        <Section title="🔥 Trending Now" movies={trending} />
      </div>

      {/* Modal */}
      {modalMovie && (
        <MovieModal
          movie={modalMovie}
          onClose={() => setModalMovie(null)}
          onMovieSelect={handleModalNav}
        />
      )}
    </div>
  );
}

function SearchBox({ onSearch }) {
  const [query, setQuery]     = useState("");
  const [suggs, setSuggs]     = useState([]);
  const [open,  setOpen]      = useState(false);
  const debounce              = useState(null);

  const handleChange = async (e) => {
    const val = e.target.value;
    setQuery(val);
    clearTimeout(debounce[0]);
    if (val.length < 2) { setSuggs([]); setOpen(false); return; }
    debounce[0] = setTimeout(async () => {
      try {
        const res = await searchMovies(val, 8);
        setSuggs(res); setOpen(res.length > 0);
      } catch {}
    }, 300);
  };

  const submit = (title) => {
    setQuery(title);
    setOpen(false);
    onSearch(title);
  };

  return (
    <div className="relative flex-1">
      <input
        value={query}
        onChange={handleChange}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={e => e.key === "Enter" && submit(query)}
        placeholder="Search for a movie..."
        className="w-full bg-zinc-800 border border-zinc-700 text-white text-sm px-4 py-3 rounded-xl placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-400/60 focus:border-amber-400/60"
      />
      <button onClick={() => submit(query)}
        className="absolute right-2 top-1/2 -translate-y-1/2 bg-amber-400 hover:bg-amber-300 text-black text-xs font-bold px-3 py-1.5 rounded-lg transition-colors">
        Find
      </button>
      {open && suggs.length > 0 && (
        <div className="absolute top-full mt-1 left-0 right-0 bg-zinc-900 border border-zinc-700 rounded-xl shadow-2xl overflow-hidden z-50">
          {suggs.map((m, i) => (
            <button key={i} type="button" onMouseDown={() => submit(m.title)}
              className="w-full text-left px-4 py-2.5 hover:bg-zinc-800 flex items-center justify-between gap-2">
              <span className="text-white text-sm">{m.title}</span>
              <span className="text-zinc-500 text-xs">{m.year}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function LoadingGrid({ title }) {
  return (
    <section className="mb-10">
      <h2 className="text-white text-xl font-bold mb-4 px-1 animate-pulse">{title}</h2>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3">
        {Array(10).fill(0).map((_, i) => (
          <div key={i} className="aspect-[2/3] bg-zinc-800 rounded-xl animate-pulse" />
        ))}
      </div>
    </section>
  );
}
