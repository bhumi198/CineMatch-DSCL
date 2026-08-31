#!/bin/bash

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_ROOT/venv"
BACKEND_DIR="$PROJECT_ROOT/CineMatch/backend"
FRONTEND_DIR="$PROJECT_ROOT/CineMatch/frontend"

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

# Cleanup function for graceful shutdown
cleanup() {
    log_info "Shutting down..."
    if [ -n "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
    fi
    if [ -n "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
    fi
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

# Check Python availability
if ! command -v python3 &> /dev/null; then
    log_error "Python 3 is not installed or not in PATH"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | awk '{print $2}')
log_info "Found Python $PYTHON_VERSION"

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
    log_info "Creating Python virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

# Activate virtual environment
log_info "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

# Upgrade pip
log_info "Upgrading pip..."
pip install --quiet --upgrade pip

# Install backend dependencies
log_info "Installing backend dependencies..."
if [ -f "$BACKEND_DIR/requirements.txt" ]; then
    pip install --quiet -r "$BACKEND_DIR/requirements.txt"
else
    log_error "Backend requirements.txt not found at $BACKEND_DIR/requirements.txt"
    exit 1
fi

# Download NLTK data
log_info "Setting up NLTK resources..."
python3 << 'NLTK_SETUP'
import nltk
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)
NLTK_SETUP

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
    kill $BACKEND_PID 2>/dev/null || true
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
    wait $BACKEND_PID
    exit 0
fi

NODE_VERSION=$(node --version)
log_info "Found Node.js $NODE_VERSION"

# Install frontend dependencies
log_info "Installing frontend dependencies..."
cd "$FRONTEND_DIR"
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    npm install --quiet
else
    log_warn "node_modules already exists, skipping npm install"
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
    wait $BACKEND_PID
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
wait $BACKEND_PID $FRONTEND_PID
