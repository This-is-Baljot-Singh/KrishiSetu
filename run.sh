#!/bin/bash

# KrishiSetu FastAPI Server Startup Script
# Usage: ./run.sh [--reload] [--host 0.0.0.0] [--port 8000]

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}Starting KrishiSetu FastAPI Server...${NC}"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "Please edit .env with your GCP and Firebase credentials"
fi

# Default values
RELOAD="--reload"
HOST="0.0.0.0"
PORT="8000"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --no-reload)
            RELOAD=""
            shift
            ;;
        --host)
            HOST="$2"
            shift 2
            ;;
        --port)
            PORT="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--reload] [--host 0.0.0.0] [--port 8000]"
            exit 1
            ;;
    esac
done

echo -e "${GREEN}Server Configuration:${NC}"
echo "  Host: $HOST"
echo "  Port: $PORT"
echo "  Reload: ${RELOAD:-disabled}"
echo ""
echo -e "${GREEN}Starting server...${NC}"
echo "📚 API Documentation: http://$HOST:$PORT/docs"
echo "🏥 Health Check: http://$HOST:$PORT/health"
echo ""

# Start the server
python -m uvicorn app.main:app \
    --host "$HOST" \
    --port "$PORT" \
    $RELOAD
