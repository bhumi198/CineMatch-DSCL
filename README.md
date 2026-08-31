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

## Models & Datasets

**Loaded by the running app** (all inside `CineMatch/backend/`, all gitignored — rebuilt on first run if missing):

| File | What it is | Verified |
|---|---|---|
| `movies.csv` | The dataset the API serves from (~4,800 movies) | Loads and serves correctly |
| `model_rf.pkl` | Trained `RandomForestClassifier` (like-probability re-ranking) | Loads cleanly under scikit-learn 1.9.0, no version warnings |
| `tfidf_retrieval.pkl` | Fitted `TfidfVectorizer` for the retrieval stage | Loads cleanly, no version warnings |
| `similarity.pkl` | Precomputed movie×movie cosine-similarity matrix | Loads cleanly, no version warnings |

**Not loaded by the app** — the repo root also has notebook-training artifacts (`scaler.pkl`, `feature_cols.pkl`, `svd.pkl`, `metrics.pkl`, `tfidf.pkl`, `tfidf_clf.pkl`, `tfidf_vectorizer.pkl`, `vectorizer.pkl`, `model_gb.pkl`, `model_lr.pkl`, `movies.pkl`, `movies_preprocessed.csv`, `movies_processed.csv`) produced by the two Jupyter notebooks. Nothing in `CineMatch/backend/` imports or reads any of them — confirmed by grepping the backend source for every `.pkl` filename. They were left as-is (not regenerated, not deleted) since the task didn't require it and they don't affect the running app, but two things are worth flagging if you go back to the notebooks:
- Most of them were pickled with **scikit-learn 1.6.1**; loading them under the pinned 1.9.0 prints `InconsistentVersionWarning` (they still load, "at your own risk" per scikit-learn's own message).
- `model_gb.pkl` (a `GradientBoostingClassifier`) **fails to load** under scikit-learn 1.9.0 with `ModuleNotFoundError: No module named '_loss'` — an internal sklearn module that moved between versions. It's dead/orphaned regardless (unused by the app either way), so this doesn't block anything, but it would need to be retrained if the notebooks are revisited.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, React Router, Vite, Tailwind CSS, Axios |
| Backend | FastAPI, Uvicorn, Pydantic |
| ML / Data | pandas, NumPy, scikit-learn (TF-IDF, TruncatedSVD, RandomForestClassifier), NLTK (stemming) |
| External API | TMDB (movie posters, optional) |
| Dev tooling | `run.sh` orchestration script, Python `.venv` (3.11/3.12), npm |

## Project Structure

```text
CineMatch-DSCL-anjali/
├── run.sh                              # one-command launcher for the whole app
├── requirements.txt                    # env for the data-science notebooks below
├── movie_recommendation_preprocessing.ipynb   # data cleaning / feature notebook
├── CineMatch_MoreLikeThis.ipynb        # model training / evaluation notebook
├── movies_preprocessed.csv             # notebook output (preprocessing stage)
├── movies_processed.csv                # notebook output (modeling stage)
├── *.pkl                               # notebook-trained artifacts — NOT used by the app,
│                                        #   see "Models & Datasets"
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
- **Python 3.11 or 3.12.** This is a hard requirement, not a suggestion — see [Troubleshooting](#troubleshooting) for why a newer `python3` (e.g. a freshly-installed 3.14) causes `./run.sh` to appear to hang. `run.sh` looks for `python3.12`/`python3.11` on `PATH` specifically and refuses to proceed on any other version, so it won't silently reuse an incompatible interpreter.
- Node.js 18+ and npm (tested with Node 24)
- A [TMDB API key](https://www.themoviedb.org/settings/api) (optional — the app works without one, using placeholder posters)

## Installation

```bash
git clone <this-repository-url>
cd CineMatch-DSCL-anjali
./run.sh
```

`run.sh` creates a Python virtual environment at `.venv/` (the project's one canonical environment — see [Troubleshooting](#troubleshooting) if you have a stray `venv/` directory from an older checkout), installs backend dependencies, installs frontend dependencies, and starts both servers. See [Running the Project](#running-the-project) for manual steps.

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
# Backend — from the repo root, using the project's one venv at .venv/
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r CineMatch/backend/requirements.txt
cd CineMatch/backend
python3 main.py                 # http://localhost:8000

# Frontend (separate terminal)
cd CineMatch/frontend
npm install
npm run dev                     # http://localhost:5173
```

On first run, the backend has no cached model/similarity artifacts, so it builds them (TF-IDF fit, TruncatedSVD, Random Forest training) — this took ~3 seconds on the dataset included here. Subsequent runs load the cached `.pkl` files instantly. Separately, the very first time `nltk` is imported in a fresh `.venv`, expect a one-time ~15-30s pause with no output (see [Troubleshooting](#troubleshooting)) — this is not related to model building.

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

There is no automated test suite in this repository. Validation actually executed during the Python 3.14 hang investigation and fix (all via CLI — `curl`, `pip`, `npm`; no browser was driven in this pass, so the screenshots below are from the earlier audit, not this one):

```text
python3 --version (.venv)              PASS   Python 3.12.14
pip check                              PASS   No broken requirements found
Backend dependency install             PASS   pip install -r CineMatch/backend/requirements.txt
Import sanity (fastapi/pandas/numpy/
  sklearn/nltk/pydantic)               PASS
Backend-used .pkl files load cleanly   PASS   model_rf.pkl, tfidf_retrieval.pkl, similarity.pkl —
                                               no sklearn version warnings under scikit-learn 1.9.0
./run.sh from a clean state            PASS   fresh .venv, full dependency install, backend + frontend
                                               both reach healthy within their timeouts
./run.sh a second time                 PASS   confirms dependency-hash caching skips reinstall and
                                               NLTK/SciPy's bytecode cache makes the import instant
GET  /                                 PASS   {"status":"CineMatch API running","movies_loaded":4800}
GET  /movies/trending                  PASS   20 movies returned
POST /search                           PASS   {"query":"avatar"} → Avatar (2009)
POST /recommend                        PASS   returns ranked recommendations with like_probability
POST /similar                          PASS   returns similar titles with similarity scores
POST /feedback (like)                  PASS   persists to user_prefs.json
GET  /user/{id}/preferences            PASS
DELETE /user/{id}/preferences          PASS
Frontend dev server (GET /)            PASS   HTTP 200, serves React shell + /src/main.jsx
Frontend production build              PASS   npm run build → dist/ (96 modules, 495ms)
```

Not verified in this pass (call these out if you rely on them): live browser interaction/console-error check, and a real terminal Ctrl+C — process shutdown was validated by sending signals directly to backgrounded PIDs instead, which is not equivalent to a TTY-delivered SIGINT; the `trap ... SIGINT SIGTERM` in `run.sh` follows the standard bash idiom but wasn't observed firing end-to-end.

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
- **Pinned `pandas<3.0,>=2.2.3`.** During an earlier audit the backend segfaulted on startup inside `pd.to_datetime(...).dt` — pandas 2.2.2 (the previously unpinned minimum) has a known ABI incompatibility with NumPy 2.x on newer Python versions. Upgrading to pandas 2.2.3+ (while staying below the pandas 3.0 major version, whose breaking changes weren't part of this audit's scope) fixed it. See Troubleshooting.
- **Python pinned to 3.11/3.12, not "whatever `python3` is."** `run.sh` explicitly looks for `python3.12` or `python3.11` rather than trusting a bare `python3`. This project's ML stack (and the committed `.pkl` model files) is validated against that range; a newer interpreter picked up incidentally from `PATH` isn't. See Troubleshooting for the hang this caused.
- **Only two `nltk` resources were ever candidates for download (`punkt`, `stopwords`), and the app needs neither.** The backend's one NLTK usage, `PorterStemmer`, is a pure algorithm with no data dependency. `run.sh` no longer calls `nltk.download(...)` at all — see Troubleshooting for what that import actually costs on a fresh install and why it isn't a hang.

## Troubleshooting

- **`./run.sh` appears to hang forever at "Setting up NLTK resources" / while importing `nltk`/`scipy`.** This was the main issue fixed in this pass. Two things were compounding:
  1. **Wrong Python version.** A bare `python3` can resolve to whatever is newest on `PATH` — on a typical Homebrew install that's often the most recently released version (e.g. 3.14), which is far newer than this project's pinned ML stack (NumPy/SciPy/scikit-learn, and the committed `.pkl` model files) was built and tested against. `run.sh` now looks for `python3.12`/`python3.11` explicitly and refuses to start on anything else, so this can no longer happen silently.
  2. **A genuinely slow, silent first import — not an infinite hang.** The backend's only use of NLTK is `nltk.stem.porter.PorterStemmer`, a pure algorithm that needs **no downloaded corpora** (not `punkt`, not `stopwords` — `TfidfVectorizer(stop_words="english")` uses scikit-learn's own built-in stopword list, not NLTK's). But `import nltk` — for *any* symbol — always runs `nltk/__init__.py`, which eagerly imports nearly the entire package (`nltk.translate`, `nltk.cluster`, etc.), which transitively imports `scipy.stats`, `scipy.spatial`, `scipy.linalg`, `scipy.optimize`, `scipy.io.matlab`, and more. The **first** time that happens in a fresh virtualenv, Python has to compile all of those modules to bytecode, which took 15-30+ seconds in testing on this repo's stack — with zero console output in between, which is exactly what "hanging" looks like. It's a one-time cost: the compiled `__pycache__` is reused on every run after the first, dropping the same import to well under a second. `run.sh` no longer downloads any NLTK data (there was never anything to download) and instead prints an explicit message before this step so a slow first run doesn't look broken.
- **Stray `venv/` directory alongside `.venv/`.** Older instructions/checkouts used `venv/`; the project now standardizes on `.venv/` (also what `run.sh` creates and what's `.gitignore`'d). `run.sh` warns if it finds a leftover `venv/` — it's unused and safe to `rm -rf`.
- **Backend segfaults on startup / crashes with no error message.** pandas 2.2.2 + NumPy 2.x can segfault inside `.dt` datetime accessors. Fixed by pinning `pandas>=2.2.3,<3.0` in `CineMatch/backend/requirements.txt`. If you see a silent crash (exit code 139) on `python3 main.py`, check your installed pandas/numpy versions first.
- **`Cannot find module @rollup/rollup-darwin-arm64`** (or another platform-specific rollup binary) when running `npm run build`. This is a known npm optional-dependency bug. Fix: `rm -rf node_modules package-lock.json && npm install`.
- **Port already in use / "Port 8000 already in use" right after you just killed the backend.** `run.sh` checks the port before starting. If nothing you started intentionally is on it, note that `RandomForestClassifier(n_jobs=-1)` uses joblib's `loky` backend, which forks worker processes *after* the backend's socket is already listening — those workers inherit that socket's file descriptor. If the backend is ever killed non-gracefully (`kill -9`, a crash, an OOM) instead of a clean shutdown, an orphaned worker can keep the port occupied even though the server itself is dead. Find and stop it with `lsof -i :8000`, then look for an orphaned `python3 ... multiprocessing` process (not `main.py` itself) among the results.
- **Movies show placeholder art instead of real posters.** Expected behavior with no `VITE_TMDB_API_KEY` set — add one to `CineMatch/frontend/.env` to enable real poster art.

## Future Improvements

- Add an automated test suite (pytest for the recommender/API, a component test suite for the frontend) — none currently exists
- Move user preferences from a flat JSON file into a real database to support concurrent multi-user access
- Route TMDB poster requests through the backend's existing (currently unused) `tmdb_api.py` instead of calling TMDB directly from the browser, so the TMDB key isn't shipped in client-side bundles
- Resolve the remaining `npm audit` findings that require major-version upgrades (`react-router-dom` v6→v7, Vite v5→v8) — deferred during this audit to avoid untested breaking changes
- Retrain/version the model artifacts formally instead of rebuilding on first run of each fresh environment

## Author

Anjali — original project author. This repository was audited, debugged, and documented across two production-readiness passes: an initial dependency/integration audit, and this pass, which diagnosed and fixed a Python-3.14-triggered startup hang (`run.sh` Python-version pinning, `.venv` consolidation, removal of unnecessary NLTK downloads), hardened process cleanup in `run.sh`, and verified the ML model artifacts load correctly under the pinned dependency versions.
