#!/usr/bin/env bash
# Render Build Script — Personal AI Assistant
# Builds React frontend, then installs Python backend dependencies.
set -e

echo "========================================"
echo " Step 1: Build React Frontend"
echo "========================================"
cd frontend
npm install
npm run build
echo "✅ Frontend built → frontend/dist/"

echo ""
echo "========================================"
echo " Step 2: Install Python Backend Deps"
echo "========================================"
cd ../backend
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Python dependencies installed"

echo ""
echo "========================================"
echo " Step 3: Create data directories"
echo "========================================"
mkdir -p data/uploads
mkdir -p data/chroma_db
echo "✅ Data directories ready"

echo ""
echo "🚀 Build complete! Starting with Render start command."
