#!/bin/bash

# Twitter Computer Use Agent - Quick Start Script

echo "=========================================="
echo "Twitter Computer Use Agent"
echo "=========================================="
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo ""
    echo "Please create a .env file with the following variables:"
    echo ""
    echo "ANTHROPIC_API_KEY=your_api_key_here"
    echo "USER_FOCUS=your topic of interest"
    echo "RUN_DURATION_MINUTES=30"
    echo "CHROME_PROFILE_PATH=/path/to/chrome/profile"
    echo ""
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
    echo ""
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install/upgrade dependencies
echo "📥 Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Run the agent
echo "🚀 Starting Twitter agent..."
echo "   Press Ctrl+C to stop at any time"
echo ""
python twitter_agent.py

# Deactivate virtual environment
deactivate

echo ""
echo "=========================================="
echo "Agent stopped"
echo "=========================================="

