#!/bin/bash

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_ROOT/.venv"
BACKEND_DIR="$PROJECT_ROOT/CineMatch/backend"
FRONTEND_DIR="$PROJECT_ROOT/CineMatch/frontend"
REQ_HASH_FILE="$VENV_DIR/.requirements.sha256"

# Logging functions
log_info() {
    echo -e "${GREEN}✓${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

log_error() {
    echo -e "${RED}✗${NC} $1"
}

# Cleanup function for graceful shutdown.
# Each server was started with `&` from an interactive job-control shell, so
# it is the leader of its own process group; signalling the negative PID
# (the group) also reaches child processes it spawns (e.g. the RandomForest
# classifier's joblib/loky worker processes) that a plain `kill $PID` would
# leave orphaned.
cleanup() {
    log_info "Shutting down..."
    for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
        [ -z "$pid" ] && continue
        kill -TERM "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
    done

    waited=0
    while [ "$waited" -lt 10 ]; do
        alive=0
        for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
            [ -z "$pid" ] && continue
            kill -0 "$pid" 2>/dev/null && alive=1
        done
        [ "$alive" -eq 0 ] && break
        sleep 1
        waited=$((waited + 1))
    done

    for pid in "$FRONTEND_PID" "$BACKEND_PID"; do
        [ -z "$pid" ] && continue
        kill -0 "$pid" 2>/dev/null && { kill -KILL "-$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true; }
    done
    exit 0
}

trap cleanup SIGINT SIGTERM

# Wait for a URL to respond, or fail with a clear error
wait_for_url() {
    local url="$1" label="$2" timeout="${3:-30}" waited=0
    while ! curl -sf -o /dev/null "$url"; do
        sleep 1
        waited=$((waited + 1))
        if [ "$waited" -ge "$timeout" ]; then
            return 1
        fi
    done
    return 0
}

# ── Python version detection ──────────────────────────────────
# This project's ML stack (scikit-learn models pickled to disk, NLTK,
# SciPy/NumPy) is validated against Python 3.11/3.12. A bare `python3`
# can resolve to whatever is newest on PATH (e.g. a just-released 3.14
# on Homebrew), which has thin/immature wheel coverage for this stack
# and is untested against the committed .pkl model files. So look for
# a known-good interpreter explicitly instead of trusting `python3`.
PYTHON_BIN=""
for candidate in python3.12 python3.11; do
    if command -v "$candidate" &> /dev/null; then
        PYTHON_BIN="$candidate"
        break
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    if command -v python3 &> /dev/null; then
        DEFAULT_VERSION=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
        case "$DEFAULT_VERSION" in
            3.11|3.12)
                PYTHON_BIN="python3"
                ;;
            *)
                log_error "No compatible Python found. This project requires Python 3.11 or 3.12."
                log_error "Found only python3 -> $DEFAULT_VERSION on PATH, and no python3.11/python3.12 binary."
                log_info "Install one with: brew install python@3.12"
                exit 1
                ;;
        esac
    else
        log_error "Python 3 is not installed or not in PATH"
        exit 1
    fi
fi

PYTHON_VERSION=$("$PYTHON_BIN" --version | awk '{print $2}')
log_info "Using $PYTHON_BIN (Python $PYTHON_VERSION)"

# Warn about a stray legacy venv/ directory so it doesn't cause confusion
if [ -d "$PROJECT_ROOT/venv" ]; then
    log_warn "Found an unused legacy venv/ directory at $PROJECT_ROOT/venv (this project uses .venv/)."
    log_warn "It is safe to delete: rm -rf '$PROJECT_ROOT/venv'"
fi

# Set up .env files from examples if missing (sensible local defaults)
if [ ! -f "$BACKEND_DIR/.env" ] && [ -f "$BACKEND_DIR/.env.example" ]; then
    cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
    log_info "Created $BACKEND_DIR/.env from .env.example"
fi
if [ ! -f "$FRONTEND_DIR/.env" ] && [ -f "$FRONTEND_DIR/.env.example" ]; then
    cp "$FRONTEND_DIR/.env.example" "$FRONTEND_DIR/.env"
    log_info "Created $FRONTEND_DIR/.env from .env.example"
fi

# Create virtual environment if it doesn't exist
if [ ! -d "$VENV_DIR" ]; then
    log_info "Creating Python virtual environment at .venv (Python $PYTHON_VERSION)..."
    "$PYTHON_BIN" -m venv "$VENV_DIR"
else
    VENV_PYVERSION=$("$VENV_DIR/bin/python3" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "unknown")
    case "$VENV_PYVERSION" in
        3.11|3.12)
            ;;
        *)
            log_error ".venv was created with Python $VENV_PYVERSION, but this project requires 3.11 or 3.12."
            log_info "Recreate it with: rm -rf '$VENV_DIR' && ./run.sh"
            exit 1
            ;;
    esac
fi

# Activate virtual environment
log_info "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

# Install backend dependencies only when requirements.txt actually changed,
# so re-running ./run.sh doesn't reinstall everything every time.
if [ ! -f "$BACKEND_DIR/requirements.txt" ]; then
    log_error "Backend requirements.txt not found at $BACKEND_DIR/requirements.txt"
    exit 1
fi

NEW_REQ_HASH=$(shasum -a 256 "$BACKEND_DIR/requirements.txt" | awk '{print $1}')
OLD_REQ_HASH=""
[ -f "$REQ_HASH_FILE" ] && OLD_REQ_HASH=$(cat "$REQ_HASH_FILE")

if [ "$NEW_REQ_HASH" != "$OLD_REQ_HASH" ]; then
    log_info "Upgrading pip..."
    pip install --quiet --upgrade pip
    log_info "Installing backend dependencies..."
    pip install --quiet -r "$BACKEND_DIR/requirements.txt"
    echo "$NEW_REQ_HASH" > "$REQ_HASH_FILE"
else
    log_info "Backend dependencies already up to date, skipping install."
fi

# NLTK note: the backend only uses nltk.stem.porter.PorterStemmer, which is
# a pure algorithm and needs no downloaded corpora (no punkt, no stopwords —
# TfidfVectorizer's stop_words="english" uses scikit-learn's own built-in
# list, not NLTK's). So there is nothing to download here. The only real
# cost is that `import nltk` eagerly imports its whole package tree
# (nltk/__init__.py pulls in nltk.translate, nltk.cluster, etc., which in
# turn import scipy.stats/spatial/linalg), and the FIRST time that happens
# in a fresh virtualenv, Python has to compile all of those modules to
# bytecode, which can take 15-30+ seconds with no console output — this is
# what previously looked like an indefinite hang. It's a one-time cost:
# the compiled .pyc cache is reused on every run after this one.
log_info "Verifying NLTK/SciPy import (one-time bytecode compile on a fresh install, ~15-30s; instant afterwards)..."
python3 -c "from nltk.stem.porter import PorterStemmer; PorterStemmer().stem('running')"
log_info "NLTK import OK."

# Check if movies.csv exists
if [ ! -f "$BACKEND_DIR/movies.csv" ]; then
    log_error "movies.csv not found in $BACKEND_DIR"
    log_info "Please ensure movies.csv is present in the backend directory"
    exit 1
fi

# Read the configured port (defaults to 8000) so the health check hits the right place
BACKEND_PORT=$(grep -E '^BACKEND_PORT=' "$BACKEND_DIR/.env" 2>/dev/null | cut -d= -f2)
BACKEND_PORT="${BACKEND_PORT:-8000}"

if lsof -i ":$BACKEND_PORT" -sTCP:LISTEN &>/dev/null; then
    log_error "Port $BACKEND_PORT is already in use. Stop whatever is running there and try again."
    log_info "Find it with: lsof -i :$BACKEND_PORT"
    log_info "(If the backend was killed abruptly rather than stopped with Ctrl+C, a leftover"
    log_info " RandomForest worker process can hold the port open — check for orphaned python3"
    log_info " 'multiprocessing' processes too, not just main.py.)"
    exit 1
fi

log_info "Backend setup complete. Starting backend on localhost:$BACKEND_PORT..."

# Start backend
cd "$BACKEND_DIR"
python3 main.py > /tmp/cinematch_backend.log 2>&1 &
BACKEND_PID=$!

log_info "Waiting for backend to become healthy..."
if ! wait_for_url "http://localhost:$BACKEND_PORT/" "backend" 60; then
    log_error "Backend failed to start within 60s. Checking logs..."
    cat /tmp/cinematch_backend.log
    kill "$BACKEND_PID" 2>/dev/null || true
    exit 1
fi

log_info "Backend is running (PID: $BACKEND_PID)"

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    log_warn "Node.js is not installed. Skipping frontend."
    log_info "To run frontend separately:"
    log_info "  cd $FRONTEND_DIR"
    log_info "  npm install"
    log_info "  npm run dev"
    wait "$BACKEND_PID"
    exit 0
fi

NODE_VERSION=$(node --version)
log_info "Found Node.js $NODE_VERSION"

# Install frontend dependencies
cd "$FRONTEND_DIR"
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    log_info "Installing frontend dependencies..."
    npm install --quiet
else
    log_info "node_modules already present, skipping npm install."
fi

log_info "Starting frontend on localhost:5173..."

# Start frontend
npm run dev > /tmp/cinematch_frontend.log 2>&1 &
FRONTEND_PID=$!

log_info "Waiting for frontend to become healthy..."
if ! wait_for_url "http://localhost:5173/" "frontend" 30; then
    log_warn "Frontend failed to start. Checking logs..."
    cat /tmp/cinematch_frontend.log || true
    log_info "Backend is still running at http://localhost:$BACKEND_PORT"
    wait "$BACKEND_PID"
    exit 1
fi

log_info "Frontend is running (PID: $FRONTEND_PID)"

# Print startup information
echo ""
echo "=========================================="
echo "  CineMatch is running!"
echo "=========================================="
echo ""
echo "Frontend:  http://localhost:5173"
echo "Backend:   http://localhost:$BACKEND_PORT"
echo "API Docs:  http://localhost:$BACKEND_PORT/docs"
echo ""
echo "Logs:"
echo "  Backend:  /tmp/cinematch_backend.log"
echo "  Frontend: /tmp/cinematch_frontend.log"
echo ""
echo "Press Ctrl+C to stop"
echo "=========================================="
echo ""

# Wait for both processes
wait "$BACKEND_PID" "$FRONTEND_PID"
