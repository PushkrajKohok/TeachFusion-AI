#!/usr/bin/env bash

# Setup script for TeachFusion-AI

echo "==========================================="
echo "🧠 Setting up TeachFusion-AI"
echo "==========================================="

# Check Python requirement
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install backend dependencies
echo "📥 Installing backend dependencies..."
pip install -r backend/requirements.txt

echo "==========================================="
echo "✅ Setup Complete!"
echo "To run the Psyc_Implementer agent, use:"
echo "  source venv/bin/activate"
echo "  cd backend/agents && adk web ."
echo "==========================================="
