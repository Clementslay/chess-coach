#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "========================================="
echo "   Chess Coach & Stockfish Evaluator     "
echo "========================================="

# Start backend
echo "Starting FastAPI backend on port 8000..."
./backend/.venv/bin/python backend/run.py &
BACKEND_PID=$!

# Wait for backend
sleep 2

# Start frontend
echo "Starting Vite frontend on port 5173..."
npm run dev --prefix frontend &
FRONTEND_PID=$!

echo ""
echo "🚀 Application ready at http://localhost:5173"
echo "📖 Swagger API Docs at http://localhost:8000/docs"
echo "Press Ctrl+C to terminate both servers."
echo ""

cleanup() {
    echo "Stopping servers..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
}

trap cleanup EXIT INT TERM
wait
