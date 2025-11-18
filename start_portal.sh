#!/bin/bash

# Start Review Portal with LLM Review Support

cd "$(dirname "$0")"

echo "🚀 Starting TB Review Portal..."
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Start Streamlit
streamlit run review_portal_v2_llm.py
