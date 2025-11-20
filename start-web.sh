#!/bin/bash
# Start both backend and frontend servers for AirMedSim web visualization

echo "🚀 Starting AirMedSim Web Visualization..."
echo ""

# Start backend in background
echo "Starting FastAPI backend on port 8000..."
cd "$(dirname "$0")"
poetry run python web/backend/api.py &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 3

# Start frontend
echo "Starting React frontend on port 5173..."
cd web/frontend
npm run dev

# Cleanup on exit
trap "kill $BACKEND_PID" EXIT
