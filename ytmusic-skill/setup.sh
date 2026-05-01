#!/bin/bash

echo "================================"
echo "   YouTube Music Skill Setup"
echo "================================"
echo ""
echo "Requirements:"
echo "  - yt-dlp installed (brew install yt-dlp)"
echo "  - Chrome open with an active YouTube session"
echo "  - Python dependencies: pip3 install -r requirements.txt"
echo ""

# Check yt-dlp
if ! command -v yt-dlp &>/dev/null; then
    echo "ERROR: yt-dlp not found. Install with: brew install yt-dlp"
    exit 1
fi

# Install Python deps
echo "Installing Python dependencies..."
pip3 install -r requirements.txt --quiet

echo ""
echo "Building auth from Chrome cookies..."
python3 scripts/ytmusic.py refresh

if [ $? -eq 0 ]; then
    echo ""
    echo "Setup complete. Testing connection..."
    python3 scripts/ytmusic.py playlists
else
    echo ""
    echo "Auth failed. Make sure Chrome is open and you're logged into YouTube."
    echo "Then run: python3 scripts/ytmusic.py refresh"
fi

echo ""
echo "Try:"
echo "  python3 scripts/ytmusic.py liked"
echo "  python3 scripts/ytmusic.py playlists"
echo "  python3 scripts/ytmusic.py search 'no role modelz j cole'"
