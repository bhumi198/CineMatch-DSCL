"""
TMDB poster fetcher.
Set TMDB_API_KEY in your environment or replace the string below.
Free key: https://www.themoviedb.org/settings/api
"""
import os
import requests

TMDB_API_KEY  = os.getenv("TMDB_API_KEY", "YOUR_TMDB_API_KEY_HERE")
BASE_URL      = "https://api.themoviedb.org/3"
IMAGE_BASE    = "https://image.tmdb.org/t/p/w500"
FALLBACK      = "https://via.placeholder.com/500x750?text=No+Poster"

_cache: dict = {}

def get_poster_url(tmdb_id: int, title: str = "") -> str:
    """Return poster URL for a TMDB movie id."""
    if tmdb_id in _cache:
        return _cache[tmdb_id]

    if TMDB_API_KEY == "YOUR_TMDB_API_KEY_HERE":
        return _search_by_title(title) or FALLBACK

    try:
        resp = requests.get(
            f"{BASE_URL}/movie/{tmdb_id}",
            params={"api_key": TMDB_API_KEY},
            timeout=4
        )
        if resp.ok:
            data = resp.json()
            path = data.get("poster_path")
            url  = f"{IMAGE_BASE}{path}" if path else FALLBACK
            _cache[tmdb_id] = url
            return url
    except Exception:
        pass
    return FALLBACK

def _search_by_title(title: str) -> str | None:
    """Fallback: search TMDB by title."""
    if not title or TMDB_API_KEY == "YOUR_TMDB_API_KEY_HERE":
        return None
    try:
        resp = requests.get(
            f"{BASE_URL}/search/movie",
            params={"api_key": TMDB_API_KEY, "query": title},
            timeout=4
        )
        if resp.ok:
            results = resp.json().get("results", [])
            if results and results[0].get("poster_path"):
                return f"{IMAGE_BASE}{results[0]['poster_path']}"
    except Exception:
        pass
    return None
