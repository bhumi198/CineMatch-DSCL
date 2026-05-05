from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn

from recommender import CineMatchRecommender

app = FastAPI(title="CineMatch API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

recommender = CineMatchRecommender()

# ── Request Models ────────────────────────────────────────────

class RecommendRequest(BaseModel):
    movie_name: str
    user_id: Optional[str] = "default"
    top_n: Optional[int] = 10

class SimilarRequest(BaseModel):
    movie_name: str
    top_n: Optional[int] = 6

class FeedbackRequest(BaseModel):
    user_id: str
    movie_name: str
    action: str  # "like" | "dislike" | "watched" | "add_list" | "remove"

class SearchRequest(BaseModel):
    query: str
    limit: Optional[int] = 10

# ── Routes ────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "CineMatch API running", "movies_loaded": len(recommender.df)}

@app.get("/movies/trending")
def trending_movies():
    """Return top trending movies by popularity for cold start."""
    movies = recommender.get_trending(n=20)
    return {"movies": movies}

@app.get("/movies/all")
def all_movies():
    """Return all movie titles for search autocomplete."""
    titles = recommender.df["title"].dropna().tolist()
    return {"titles": sorted(titles)}

@app.post("/search")
def search_movies(req: SearchRequest):
    results = recommender.search(req.query, req.limit)
    return {"results": results}

@app.post("/recommend")
def recommend(req: RecommendRequest):
    try:
        results = recommender.more_like_this(
            req.movie_name,
            user_id=req.user_id,
            top_n=req.top_n
        )
        return {
            "query": req.movie_name,
            "recommendations": results,
            "explanation": recommender.get_explanation(req.movie_name, req.user_id)
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/similar")
def similar_movies(req: SimilarRequest):
    try:
        results = recommender.get_similar(req.movie_name, top_n=req.top_n)
        return {"query": req.movie_name, "similar": results}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/feedback")
def feedback(req: FeedbackRequest):
    result = recommender.record_feedback(req.user_id, req.movie_name, req.action)
    return result

@app.get("/user/{user_id}/preferences")
def get_user_prefs(user_id: str):
    prefs = recommender.get_user_prefs(user_id)
    return prefs

@app.delete("/user/{user_id}/preferences")
def reset_user_prefs(user_id: str):
    recommender.reset_user_prefs(user_id)
    return {"status": "reset", "user_id": user_id}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
