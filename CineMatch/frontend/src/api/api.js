import axios from "axios";

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const api  = axios.create({ baseURL: BASE, timeout: 10000 });

export const getTrending      = ()            => api.get("/movies/trending").then(r => r.data.movies);
export const getAllTitles      = ()            => api.get("/movies/all").then(r => r.data.titles);
export const searchMovies     = (q, limit=10) => api.post("/search", { query: q, limit }).then(r => r.data.results);
export const getRecommend     = (name, uid)   => api.post("/recommend", { movie_name: name, user_id: uid }).then(r => r.data);
export const getSimilar       = (name)        => api.post("/similar", { movie_name: name, top_n: 6 }).then(r => r.data.similar);
export const postFeedback     = (uid, name, action) => api.post("/feedback", { user_id: uid, movie_name: name, action }).then(r => r.data);
export const getUserPrefs     = (uid)         => api.get(`/user/${uid}/preferences`).then(r => r.data);
export const resetUserPrefs   = (uid)         => api.delete(`/user/${uid}/preferences`).then(r => r.data);

// TMDB poster URL helper (frontend calls TMDB directly if you have a key)
const TMDB_KEY   = import.meta.env.VITE_TMDB_API_KEY || "";
const IMG_BASE   = "https://image.tmdb.org/t/p/w500";
const FALLBACK   = `https://placehold.co/300x450/1a1a2e/ffffff?text=No+Poster`;

const _posterCache = {};

export async function getPosterUrl(tmdbId, title = "") {
  if (_posterCache[tmdbId]) return _posterCache[tmdbId];

  if (TMDB_KEY) {
    try {
      const r = await axios.get(`https://api.themoviedb.org/3/movie/${tmdbId}`, {
        params: { api_key: TMDB_KEY }, timeout: 4000,
      });
      const path = r.data?.poster_path;
      const url  = path ? `${IMG_BASE}${path}` : FALLBACK;
      _posterCache[tmdbId] = url;
      return url;
    } catch {}
  }

  // Fallback: gradient placeholder based on title char code
  const colors = ["1a1a2e,e94560","0f3460,533483","16213e,0f3460","1b1b2f,e43f5a","2c2c54,474787"];
  const idx    = title.charCodeAt(0) % colors.length;
  return `https://placehold.co/300x450/${colors[idx].replace(",", "/")}?text=${encodeURIComponent(title.slice(0, 12))}`;
}
