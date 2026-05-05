import { useState, useEffect } from "react";
import { useUser } from "../context/UserContext";
import { getPosterUrl } from "../api/api";

export default function MovieCard({ movie, onClick, showRank = false }) {
  const { isLiked, isDisliked, isWatched, isInList, sendFeedback } = useUser();
  const [poster, setPoster]   = useState(null);
  const [imgErr, setImgErr]   = useState(false);

  const liked    = isLiked(movie.title);
  const disliked = isDisliked(movie.title);
  const watched  = isWatched(movie.title);
  const inList   = isInList(movie.title);
  const match    = movie.match_score ?? movie.similarity_score ?? movie.similarity ?? 0;

  useEffect(() => {
    getPosterUrl(movie.tmdb_id || movie.id, movie.title).then(setPoster);
  }, [movie.tmdb_id, movie.id, movie.title]);

  const handle = (e, action) => {
    e.stopPropagation();
    sendFeedback(movie.title, action);
  };

  const cardStyle = watched
    ? "grayscale opacity-50"
    : disliked
    ? "opacity-60"
    : liked
    ? "ring-2 ring-amber-400 shadow-amber-400/30 shadow-lg"
    : "";

  return (
    <div
      onClick={() => onClick && onClick(movie)}
      className={`relative group rounded-xl overflow-hidden cursor-pointer transition-all duration-300 hover:scale-[1.03] hover:z-10 bg-zinc-900 ${cardStyle}`}
    >
      {/* Poster */}
      <div className="aspect-[2/3] relative overflow-hidden">
        {poster && !imgErr ? (
          <img
            src={poster}
            alt={movie.title}
            loading="lazy"
            onError={() => setImgErr(true)}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex items-end justify-center bg-gradient-to-br from-zinc-800 to-zinc-900 p-3">
            <span className="text-zinc-400 text-xs text-center font-medium leading-tight">{movie.title}</span>
          </div>
        )}

        {/* Rank badge */}
        {showRank && (
          <div className="absolute top-2 right-2 w-7 h-7 rounded-full bg-black/70 flex items-center justify-center text-xs font-bold text-amber-400">
            {movie.rank || ""}
          </div>
        )}

        {/* Watched badge */}
        {watched && (
          <div className="absolute top-2 left-2 bg-zinc-700/90 text-zinc-300 text-[10px] px-2 py-0.5 rounded-full font-medium">
            WATCHED
          </div>
        )}

        {/* Hover overlay */}
        <div className="absolute inset-0 bg-gradient-to-t from-black via-black/40 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-200 flex flex-col justify-end p-3 gap-1.5">
          {/* Match bar */}
          {match > 0 && (
            <div className="mb-1">
              <div className="flex justify-between items-center mb-0.5">
                <span className="text-[10px] text-zinc-400 uppercase tracking-wider">Match</span>
                <span className="text-[10px] text-amber-400 font-bold">{Math.round(match)}%</span>
              </div>
              <div className="h-1 bg-zinc-700 rounded-full overflow-hidden">
                <div className="h-full bg-amber-400 rounded-full transition-all" style={{ width: `${Math.min(match, 100)}%` }} />
              </div>
            </div>
          )}

          {/* Action buttons */}
          <div className="flex gap-1.5 flex-wrap">
            <ActionBtn
              active={liked} color="text-green-400"
              onClick={e => handle(e, "like")} title="Like"
            >
              👍
            </ActionBtn>
            <ActionBtn
              active={disliked} color="text-red-400"
              onClick={e => handle(e, "dislike")} title="Dislike"
            >
              👎
            </ActionBtn>
            <ActionBtn
              active={watched} color="text-blue-400"
              onClick={e => handle(e, "watched")} title={watched ? "Unwatch" : "Watched"}
            >
              {watched ? "✓" : "👁"}
            </ActionBtn>
            <ActionBtn
              active={inList} color="text-amber-400"
              onClick={e => handle(e, inList ? "remove_list" : "add_list")} title={inList ? "Remove" : "My List"}
            >
              {inList ? "✓" : "+"}
            </ActionBtn>
          </div>
        </div>
      </div>

      {/* Card footer */}
      <div className="p-2.5">
        <p className="text-white text-xs font-semibold truncate leading-tight">{movie.title}</p>
        <div className="flex items-center justify-between mt-1">
          <span className="text-zinc-500 text-[10px]">{movie.release_year || movie.year || ""}</span>
          {movie.vote_average > 0 && (
            <span className="text-amber-400 text-[10px] font-medium">★ {movie.vote_average?.toFixed(1)}</span>
          )}
        </div>
        {movie.primary_genre && (
          <span className="inline-block mt-1 text-[9px] text-zinc-500 bg-zinc-800 px-1.5 py-0.5 rounded-full">
            {movie.primary_genre}
          </span>
        )}
      </div>
    </div>
  );
}

function ActionBtn({ children, active, color, onClick, title }) {
  return (
    <button
      onClick={onClick}
      title={title}
      className={`w-7 h-7 rounded-full flex items-center justify-center text-xs transition-all
        ${active ? `${color} bg-white/20` : "text-white bg-black/50 hover:bg-white/20"}`}
    >
      {children}
    </button>
  );
}
