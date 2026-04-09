#!/bin/bash
#
# Deploy MicroPython code to the Cosmic Unicorn Pico W
# Requires: mpremote (pip3 install mpremote)
#

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SERIAL_PORT="${1:-/dev/ttyACM0}"

echo "======================================"
echo " Cosmic Unicorn - Pico Deployment"
echo "======================================"
echo ""
echo "📡 Serial port: $SERIAL_PORT"
echo ""

# Check for mpremote
if ! command -v mpremote &> /dev/null; then
    echo "📦 Installing mpremote..."
    pip3 install --break-system-packages mpremote
fi

echo "🗑️  Clearing existing files on Pico..."
mpremote connect $SERIAL_PORT exec "import os; [os.remove(f) for f in os.listdir() if f.endswith('.py')]" 2>/dev/null || true

echo "📤 Deploying main.py..."
mpremote connect $SERIAL_PORT cp "$SCRIPT_DIR/main.py" :main.py

echo "📤 Deploying WIFI_CONFIG.py..."
mpremote connect $SERIAL_PORT cp "$SCRIPT_DIR/WIFI_CONFIG.py" :WIFI_CONFIG.py

echo "🔄 Resetting Pico..."
mpremote connect $SERIAL_PORT reset

echo ""
echo "✅ Deployment complete!"
echo "   The Cosmic Unicorn should show a rainbow startup animation."
echo "   Then it will wait for data from the Pi 500 server."
echo ""
echo "📋 Next steps:"
echo "   1. Edit pi_server/config.py with your settings"
echo "   2. Run: cd ../pi_server && ./install.sh"
echo ""
