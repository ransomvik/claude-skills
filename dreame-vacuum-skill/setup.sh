#!/bin/bash

echo "================================"
echo "   Dreame Vacuum Skill Setup"
echo "================================"
echo ""
echo "Enter your Dreame Home account credentials."
echo "These are the same as the Dreame Home mobile app."
echo ""

read -p "Dreame Home email: " DREAME_EMAIL
read -s -p "Dreame Home password: " DREAME_PASSWORD
echo ""

cat > .env << EOF
DREAME_EMAIL=$DREAME_EMAIL
DREAME_PASSWORD=$DREAME_PASSWORD
EOF

echo ""
echo "Created .env file."
echo ""
echo "Testing connection..."
echo ""

if python3 scripts/vacuum.py devices 2>/dev/null | grep -q "online\|offline"; then
    echo "Connection successful!"
    echo ""
    python3 scripts/vacuum.py devices
else
    echo "Connection test failed. Check your credentials and try again."
    echo "Run: python3 scripts/vacuum.py devices"
fi

echo ""
echo "Setup complete. Try:"
echo "  python3 scripts/vacuum.py status"
echo "  python3 scripts/vacuum.py history"
