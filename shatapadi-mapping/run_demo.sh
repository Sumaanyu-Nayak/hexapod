#!/usr/bin/env bash
# Quick start script for Shatapadi Mapping Application

echo "=========================================="
echo "Shatapadi LiDAR Mapping - Quick Start"
echo "=========================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
    echo ""
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Run application in simulated mode
echo "Starting application in SIMULATION mode..."
echo "(No LCM required - synthetic data will be generated)"
echo ""
echo "Press Ctrl+C to quit"
echo ""
python src/main.py --simulate

# Deactivate on exit
deactivate
