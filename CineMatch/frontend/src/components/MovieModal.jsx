import { useState, useEffect } from "react";
import { getSimilar, getPosterUrl } from "../api/api";
import { useUser } from "../context/UserContext";
import MovieCard from "./MovieCard";

export default function MovieModal({ movie, onClose, onMovieSelect }) {
  const [poster,  setPoster]  = useState(null);
  const [similar, setSimilar] = useState([]);
  const [loading, setLoading] = useState(true);
  const { isLiked, isDisliked, isWatched, isInList, sendFeedback } = useUser();

  const liked    = isLiked(movie.title);
  const disliked = isDisliked(movie.title);
  const watched  = isWatched(movie.title);
  const inList   = isInList(movie.title);
  const match    = movie.match_score ?? movie.like_probability ?? movie.similarity ?? 0;

  useEffect(() => {
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = ""; };
  }, []);

  useEffect(() => {
    getPosterUrl(movie.tmdb_id || movie.id, movie.title).then(setPoster);
    setLoading(true);
    getSimilar(movie.title)
      .then(setSimilar)
      .catch(() => setSimilar([]))
      .finally(() => setLoading(false));
  }, [movie.title]);

  const handle = (action) => sendFeedback(movie.title, action);

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/80 backdrop-blur-sm" onClick={onClose} />

      {/* Modal */}
      <div className="relative w-full max-w-3xl max-h-[90vh] overflow-y-auto bg-zinc-900 rounded-2xl shadow-2xl border border-zinc-800">
        {/* Close */}
        <button onClick={onClose}
          className="absolute top-4 right-4 z-10 w-9 h-9 rounded-full bg-black/60 hover:bg-black/90 text-white flex items-center justify-center text-lg transition-colors">
          ✕
        </button>

        {/* Hero */}
        <div className="relative h-72 md:h-80 overflow-hidden rounded-t-2xl">
          {poster ? (
            <img src={poster} alt={movie.title} className="w-full h-full object-cover object-top" />
          ) : (
            <div className="w-full h-full bg-zinc-800" />
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-zinc-900 via-zinc-900/50 to-transparent" />
          <div className="absolute bottom-4 left-6 right-14">
            <h2 className="text-white text-2xl md:text-3xl font-black leading-tight">{movie.title}</h2>
            <div className="flex flex-wrap items-center gap-2 mt-2">
              {movie.release_year && <span className="text-zinc-400 text-sm">{movie.release_year}</span>}
              {movie.vote_average > 0 && <span className="text-amber-400 text-sm font-medium">★ {movie.vote_average?.toFixed(1)}</span>}
              {match > 0 && (
                <span className="bg-amber-400/20 text-amber-400 text-xs font-bold px-2 py-0.5 rounded-full">
                  {Math.round(match)}% Match
                </span>
              )}
              {(movie.genres || []).map(g => (
                <span key={g} className="text-[11px] text-zinc-400 bg-zinc-800 px-2 py-0.5 rounded-full">{g}</span>
              ))}
            </div>
          </div>
        </div>

        {/* Body */}
        <div className="p-6 pt-4 space-y-6">
          {/* Actions */}
          <div className="flex flex-wrap gap-2">
            <ActionButton active={liked} onClick={() => handle("like")}
              activeClass="bg-green-500/20 text-green-400 border-green-500/50"
              inactiveClass="bg-zinc-800 text-zinc-300 border-zinc-700 hover:border-green-500/50">
              👍 Like
            </ActionButton>
            <ActionButton active={disliked} onClick={() => handle("dislike")}
              activeClass="bg-red-500/20 text-red-400 border-red-500/50"
              inactiveClass="bg-zinc-800 text-zinc-300 border-zinc-700 hover:border-red-500/50">
              👎 Dislike
            </ActionButton>
            <ActionButton active={watched} onClick={() => handle("watched")}
              activeClass="bg-blue-500/20 text-blue-400 border-blue-500/50"
              inactiveClass="bg-zinc-800 text-zinc-300 border-zinc-700 hover:border-blue-500/50">
              {watched ? "✓ Watched" : "👁 Mark Watched"}
            </ActionButton>
            <ActionButton active={inList} onClick={() => handle(inList ? "remove_list" : "add_list")}
              activeClass="bg-amber-500/20 text-amber-400 border-amber-500/50"
              inactiveClass="bg-zinc-800 text-zinc-300 border-zinc-700 hover:border-amber-500/50">
              {inList ? "✓ In My List" : "+ My List"}
            </ActionButton>
          </div>

          {/* Overview */}
          {movie.overview && (
            <p className="text-zinc-400 text-sm leading-relaxed line-clamp-4">{movie.overview}</p>
          )}

          {/* Match breakdown */}
          {match > 0 && (
            <div className="bg-zinc-800/50 rounded-xl p-4">
              <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Match Score</p>
              <div className="flex items-center gap-3">
                <div className="flex-1 h-2 bg-zinc-700 rounded-full overflow-hidden">
                  <div className="h-full bg-amber-400 rounded-full" style={{ width: `${Math.min(match, 100)}%` }} />
                </div>
                <span className="text-amber-400 font-bold text-sm shrink-0">{Math.round(match)}%</span>
              </div>
            </div>
          )}

          {/* Similar movies */}
          <div>
            <h3 className="text-white font-bold text-lg mb-4">You might like these</h3>
            {loading ? (
              <div className="grid grid-cols-3 gap-3">
                {Array(6).fill(0).map((_, i) => (
                  <div key={i} className="aspect-[2/3] bg-zinc-800 rounded-lg animate-pulse" />
                ))}
              </div>
            ) : similar.length > 0 ? (
              <div className="grid grid-cols-3 md:grid-cols-6 gap-3">
                {similar.map((m, i) => (
                  <MovieCard key={i} movie={m} onClick={(m) => onMovieSelect && onMovieSelect(m)} />
                ))}
              </div>
            ) : (
              <p className="text-zinc-600 text-sm">No similar movies found.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function ActionButton({ children, active, onClick, activeClass, inactiveClass }) {
  return (
    <button onClick={onClick}
      className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-all duration-150 ${active ? activeClass : inactiveClass}`}>
      {children}
    </button>
  );
}
