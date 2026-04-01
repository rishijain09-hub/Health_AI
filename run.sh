#!/bin/bash
echo "=========================================="
echo "  HealthAI - Starting Setup"
echo "=========================================="

echo "[1/3] Installing Python packages..."
pip install -r requirements.txt || { echo "ERROR: pip install failed"; exit 1; }

echo "[2/3] Checking .env file..."
if [ ! -f .env ]; then
    echo "ERROR: .env file not found!"
    echo "Please edit .env and set your MySQL password."
    exit 1
fi

echo "[3/3] Starting Flask server..."
echo ""
echo " App running at: http://localhost:5000"
echo " Press CTRL+C to stop"
echo ""
python app.py
