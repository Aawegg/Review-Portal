#!/bin/bash

# Script to set up Google Drive authentication for restricted files
# This is needed if your Drive files are not publicly shared

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   Google Drive Authentication Setup for TB Review Portal     ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
echo "This script will help you authenticate with Google Drive"
echo "so you can download restricted/private files."
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if gdown is installed
if ! command -v gdown &> /dev/null; then
    echo "❌ gdown not found. Installing..."
    pip install gdown
fi

echo "📝 Please paste a Google Drive link to test authentication:"
echo "   (You can use any Drive file you have access to)"
echo ""
read -p "Drive URL: " drive_url

echo ""
echo "📥 Testing download with authentication..."
echo ""

# Try to download with gdown (will trigger auth if needed)
gdown --fuzzy "$drive_url" -O /tmp/test_drive_auth.tmp

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Authentication successful!"
    echo ""
    echo "Your credentials are saved. The portal can now download restricted files."
    rm -f /tmp/test_drive_auth.tmp
else
    echo ""
    echo "❌ Authentication failed."
    echo ""
    echo "Troubleshooting:"
    echo "  1. Make sure you're logged into your Google account in the browser"
    echo "  2. Accept any permissions requested"
    echo "  3. Try running this script again"
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "You can now start the portal: ./start_portal.sh"
echo ""

