# CineMatch

CineMatch is a full-stack movie recommendation app: tell it one movie you love and it returns ten more you'll likely enjoy. Under the hood it's a two-stage recommender — a TF-IDF/cosine-similarity retrieval step narrows ~4,800 movies down to the 50 most content-similar candidates, then a Random Forest classifier re-ranks those candidates by predicted "like probability," blended with your own like/dislike/watched history. The repository also includes the Jupyter notebooks used to build and evaluate that model, so the full path from raw data to a working product is visible.

- **Frontend:** React 18 + Vite + Tailwind CSS
- **Backend:** FastAPI serving a scikit-learn recommendation pipeline
- **ML:** TF-IDF retrieval, TruncatedSVD feature compression, Random Forest classification (trained in the included notebooks)

## Features

- **"More Like This" search** — enter any movie title, get 10 similar recommendations re-ranked by a trained classifier
- **Trending / cold-start feed** — popular movies shown before you've searched for anything
- **Like / Dislike / Watched / My List** — feedback persists per user and immediately adjusts future recommendation scores (liked movies boost similar titles, disliked movies suppress them, watched movies are excluded)
- **Autocomplete search** with debounced suggestions
- **Movie detail modal** with 6 similar titles and a match-score breakdown
- **Poster art** fetched from TMDB when an API key is configured, with a generated placeholder fallback so the app works with zero configuration

## Architecture

```mermaid
flowchart LR
    User --> Frontend["React / Vite (localhost:5173)"]
    Frontend -->|REST / JSON| Backend["FastAPI (localhost:8000)"]
    Backend --> Retrieval["TF-IDF + Cosine Similarity\n(candidate retrieval)"]
    Backend --> Classifier["Random Forest\n(like-probability re-ranking)"]
    Backend --> Prefs[("user_prefs.json")]
    Frontend -->|optional, direct| TMDB["TMDB API (posters)"]

    Notebooks["Jupyter notebooks\n(preprocessing + modeling)"] -.produces.-> Artifacts[("movies.csv, model_rf.pkl,\nsimilarity.pkl, tfidf_retrieval.pkl")]
    Artifacts -.loaded by.-> Backend
```

The backend has no database: movies live in a CSV, trained model/similarity artifacts are pickled to disk (and rebuilt automatically in a couple of seconds if missing), and user feedback is stored in a flat JSON file. This keeps the app trivially easy to run locally while still demonstrating a real two-stage ML pipeline.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, React Router, Vite, Tailwind CSS, Axios |
| Backend | FastAPI, Uvicorn, Pydantic |
| ML / Data | pandas, NumPy, scikit-learn (TF-IDF, TruncatedSVD, RandomForestClassifier), NLTK (stemming) |
| External API | TMDB (movie posters, optional) |
| Dev tooling | `run.sh` orchestration script, Python venv, npm |

## Project Structure

```text
CineMatch-DSCL-anjali/
├── run.sh                              # one-command launcher for the whole app
├── requirements.txt                    # env for the data-science notebooks below
├── movie_recommendation_preprocessing.ipynb   # data cleaning / feature notebook
├── CineMatch_MoreLikeThis.ipynb        # model training / evaluation notebook
├── movies_preprocessed.csv             # notebook output (preprocessing stage)
├── movies_processed.csv                # notebook output (modeling stage)
└── CineMatch/                          # the web application
    ├── backend/
    │   ├── main.py                     # FastAPI app & routes
    │   ├── recommender.py              # retrieval + classifier pipeline
    │   ├── tmdb_api.py                 # server-side TMDB helper (currently unused, see below)
    │   ├── movies.csv                  # dataset the API serves from
    │   ├── requirements.txt
    │   └── .env.example
    └── frontend/
        ├── src/
        │   ├── api/api.js              # backend + TMDB client
        │   ├── context/UserContext.jsx # like/dislike/watched/list state
        │   ├── components/             # MovieCard, MovieModal, Navbar
        │   └── pages/                  # Home, MyList
        ├── package.json
        └── .env.example
```

## Prerequisites

- macOS or Linux with `bash`
- Python 3.10+ (tested on 3.14; see [Troubleshooting](#troubleshooting) for a real compatibility issue found and fixed on newer Python/pandas/numpy combos)
- Node.js 18+ and npm
- A [TMDB API key](https://www.themoviedb.org/settings/api) (optional — the app works without one, using placeholder posters)

## Installation

```bash
git clone <this-repository-url>
cd CineMatch-DSCL-anjali
./run.sh
```

`run.sh` creates a Python virtual environment, installs backend dependencies, installs frontend dependencies, and starts both servers. See [Running the Project](#running-the-project) for manual steps.

## Environment Variables

Two `.env.example` files document configuration; `run.sh` copies them to `.env` automatically on first run if they don't already exist.

**`CineMatch/backend/.env`**
| Variable | Default | Purpose |
|---|---|---|
| `BACKEND_HOST` | `0.0.0.0` | Host the FastAPI server binds to |
| `BACKEND_PORT` | `8000` | Port the FastAPI server listens on |
| `RELOAD` | `true` | Enable uvicorn auto-reload (dev only) |

**`CineMatch/frontend/.env`**
| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | Backend base URL the frontend calls |
| `VITE_TMDB_API_KEY` | *(empty)* | Optional TMDB key for real poster art |

## Running the Project

**Primary method:**
```bash
./run.sh
```

**Manual startup**, if you'd rather run each side yourself:

```bash
# Backend
cd CineMatch/backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python3 main.py                 # http://localhost:8000

# Frontend (separate terminal)
cd CineMatch/frontend
npm install
npm run dev                     # http://localhost:5173
```

On first run, the backend has no cached model/similarity artifacts, so it builds them (TF-IDF fit, TruncatedSVD, Random Forest training) — this took ~3 seconds on the dataset included here. Subsequent runs load the cached `.pkl` files instantly.

## API

All endpoints are served from the FastAPI backend at `http://localhost:8000`.

| Method | Endpoint | Purpose | Request | Response |
|---|---|---|---|---|
| GET | `/` | Health check | – | `{status, movies_loaded}` |
| GET | `/movies/trending` | Top 20 movies by popularity (cold start) | – | `{movies: [...]}` |
| GET | `/movies/all` | All movie titles (for client-side use) | – | `{titles: [...]}` |
| POST | `/search` | Autocomplete search | `{query, limit?}` | `{results: [...]}` |
| POST | `/recommend` | Top-N "More Like This" recommendations | `{movie_name, user_id?, top_n?}` | `{query, recommendations, explanation}` |
| POST | `/similar` | Similar movies for the detail modal | `{movie_name, top_n?}` | `{query, similar: [...]}` |
| POST | `/feedback` | Record like / dislike / watched / add_list / remove_list | `{user_id, movie_name, action}` | `{status, action, movie, prefs}` |
| GET | `/user/{user_id}/preferences` | Get a user's stored preferences | – | preference object |
| DELETE | `/user/{user_id}/preferences` | Reset a user's preferences | – | `{status, user_id}` |

Interactive Swagger docs are available at `http://localhost:8000/docs` while the backend is running.

## Testing

There is no automated test suite in this repository. Validation performed during this audit:

```text
Backend dependency install     PASS   (pip install -r CineMatch/backend/requirements.txt)
Backend startup / health check PASS   (GET / returns movies_loaded: 4800)
All API endpoints (manual)     PASS   (/search, /recommend, /similar, /feedback, /user/.../preferences)
Frontend dependency install    PASS   (npm install, 0 build-blocking issues)
Frontend production build      PASS   (npm run build)
Frontend dev server            PASS   (npm run dev, HTTP 200)
Browser-driven E2E flow        PASS   (home → trending → search → recommend → modal → like → My List,
                                        zero console errors — see screenshots below)
./run.sh full startup          PASS   (idempotent on repeat runs, clean shutdown on Ctrl+C)
```

To run these checks yourself:
```bash
cd CineMatch/backend && pip install -r requirements.txt && python3 main.py
cd CineMatch/frontend && npm install && npm run build && npm run dev
```

## Screenshots

Captured live from the running app during this audit:

**Home / trending feed**
![Home page](CineMatch/docs/screenshots/home.png)

**Recommendations after searching "Avatar"**
![Recommendations](CineMatch/docs/screenshots/recommendations.png)

**Movie detail modal with similar titles**
![Movie modal](CineMatch/docs/screenshots/movie-modal.png)

## Key Technical Decisions

- **Two-stage recommend pipeline (retrieval + re-rank).** A dense cosine-similarity matrix over TF-IDF tags is cheap to compute once and gives broad candidate coverage; a Random Forest then re-ranks the top 50 candidates using popularity, vote, and topic features. This is a standard, efficient pattern for small-to-medium catalogs and avoids running the classifier over all 4,800 movies on every request.
- **No database.** User preferences are stored in a single `user_prefs.json` file and movies come from a CSV. For a single/demo-user portfolio project this avoids infrastructure overhead; swapping in a real database (e.g. SQLite/Postgres) would be the natural next step for multi-user use (see Future Improvements).
- **Cached, auto-rebuilding ML artifacts.** `model_rf.pkl`, `similarity.pkl`, and `tfidf_retrieval.pkl` are gitignored and rebuilt automatically on first run if missing, so a fresh clone always works without needing to commit large binary files.
- **Client-side TMDB calls with graceful fallback.** The frontend calls TMDB directly when a key is configured and falls back to a generated placeholder image otherwise, so the app is fully functional with zero external configuration. (A server-side helper, `tmdb_api.py`, exists in the backend but is currently unused — see Future Improvements.)
- **Pinned `pandas<3.0,>=2.2.3`.** During this audit the backend segfaulted on startup inside `pd.to_datetime(...).dt` — pandas 2.2.2 (the previously unpinned minimum) has a known ABI incompatibility with NumPy 2.x on newer Python versions. Upgrading to pandas 2.2.3+ (while staying below the pandas 3.0 major version, whose breaking changes weren't part of this audit's scope) fixed it. See Troubleshooting.

## Troubleshooting

- **Backend segfaults on startup / crashes with no error message.** This was hit and fixed during this audit: pandas 2.2.2 + NumPy 2.x can segfault inside `.dt` datetime accessors. Fixed by pinning `pandas>=2.2.3,<3.0` in `CineMatch/backend/requirements.txt`. If you see a silent crash (exit code 139) on `python3 main.py`, check your installed pandas/numpy versions first.
- **`Cannot find module @rollup/rollup-darwin-arm64`** (or another platform-specific rollup binary) when running `npm run build`. This is a known npm optional-dependency bug. Fix: `rm -rf node_modules package-lock.json && npm install`.
- **Port already in use.** `run.sh` checks port 8000 before starting and exits with a clear error if something else is already listening there. Stop the other process or change `BACKEND_PORT` in `CineMatch/backend/.env`.
- **Movies show placeholder art instead of real posters.** Expected behavior with no `VITE_TMDB_API_KEY` set — add one to `CineMatch/frontend/.env` to enable real poster art.
- **`ModuleNotFoundError` for `nltk` data (punkt/stopwords).** `run.sh` downloads these automatically; if running manually, run `python3 -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"` inside the backend virtual environment.

## Future Improvements

- Add an automated test suite (pytest for the recommender/API, a component test suite for the frontend) — none currently exists
- Move user preferences from a flat JSON file into a real database to support concurrent multi-user access
- Route TMDB poster requests through the backend's existing (currently unused) `tmdb_api.py` instead of calling TMDB directly from the browser, so the TMDB key isn't shipped in client-side bundles
- Resolve the remaining `npm audit` findings that require major-version upgrades (`react-router-dom` v6→v7, Vite v5→v8) — deferred during this audit to avoid untested breaking changes
- Retrain/version the model artifacts formally instead of rebuilding on first run of each fresh environment

## Author

Anjali — original project author. This repository was audited, debugged, and documented as part of a production-readiness pass (dependency fixes, `run.sh` hardening, frontend/backend integration verification, and this README).
