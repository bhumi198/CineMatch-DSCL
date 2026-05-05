# 🎬 CineMatch — Setup Guide

## Project Structure
```
CineMatch/
├── backend/
│   ├── main.py           # FastAPI server
│   ├── recommender.py    # ML pipeline (retrieval + classifier)
│   ├── tmdb_api.py       # TMDB poster fetching
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api/api.js
    │   ├── context/UserContext.jsx
    │   ├── components/
    │   │   ├── MovieCard.jsx
    │   │   ├── Navbar.jsx
    │   │   └── MovieModal.jsx
    │   └── pages/
    │       ├── Home.jsx
    │       └── MyList.jsx
    ├── package.json
    └── vite.config.js
```

---

## Step 1 — Backend Setup

```bash
cd CineMatch/backend

# Copy your movies.csv here
cp /path/to/movies.csv .

# Install dependencies
pip install -r requirements.txt

# Download NLTK data (first time only)
python -c "import nltk; nltk.download('punkt')"

# Start the server
python main.py
```

Backend runs at: http://localhost:8000
API docs at:     http://localhost:8000/docs

> On first run the recommender will train the ML model and build the
> similarity matrix (~30 seconds). Subsequent runs load from disk instantly.

---

## Step 2 — Frontend Setup

```bash
cd CineMatch/frontend

npm install
npm run dev
```

Frontend runs at: http://localhost:5173

---

## Step 3 — TMDB Posters (Optional but recommended)

Get a free API key at https://www.themoviedb.org/settings/api

Then create `CineMatch/frontend/.env`:
```
VITE_TMDB_API_KEY=your_key_here
```

---

## How It Works

### Recommendation Pipeline
```
User clicks / searches a movie
        ↓
Stage 1 — Cosine Similarity on TF-IDF tags
          → Top 50 content-similar candidates
        ↓
Stage 2 — Random Forest Classifier
          → Score each candidate P(liked)
        ↓
Re-rank by Like Probability
          + Boost for liked movies (+20%)
          + Penalty for disliked movies (−15%)
          + Exclude watched movies
        ↓
Return Top 10
```

### Self-Updating
- Every Like / Dislike is stored in `user_prefs.json`
- Recommendations adjust dynamically on next query
- Model can be retrained by calling `recommender.retrain()`

### API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET    | /movies/trending | Top popular movies (cold start) |
| POST   | /recommend | Top 10 "More Like This" |
| POST   | /similar   | 6 similar movies for modal |
| POST   | /feedback  | Record like/dislike/watched |
| POST   | /search    | Movie autocomplete search |
| GET    | /user/{id}/preferences | Get user prefs |
