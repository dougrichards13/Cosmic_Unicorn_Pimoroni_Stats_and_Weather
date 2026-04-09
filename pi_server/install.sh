#!/bin/bash
#
# Cosmic Command Center - Installation Script
# Installs the Pi 500 server as a systemd service.
#

set -e

echo "======================================"
echo " Cosmic Command Center Installation"
echo " Smart Factory Desk Display"
echo "======================================"
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "❌ Please run as regular user (not root)"
    echo "   The script will use sudo when needed"
    exit 1
fi

REAL_USER=$(whoami)
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "📁 Installation directory: $INSTALL_DIR"
echo "👤 User: $REAL_USER"
echo ""

# Check if we're in the right directory
if [ ! -f "$INSTALL_DIR/cosmic_server.py" ]; then
    echo "❌ Error: cosmic_server.py not found in $INSTALL_DIR"
    exit 1
fi

echo "📦 Installing Python dependencies..."
pip3 install --break-system-packages requests pyserial psutil 2>&1 | grep -v "Requirement already satisfied" || true

echo ""
echo "🔧 Creating systemd service..."

sudo tee /etc/systemd/system/cosmic-display.service > /dev/null << EOF
[Unit]
Description=Cosmic Command Center - Smart Factory Desk Display
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$REAL_USER
WorkingDirectory=$INSTALL_DIR
ExecStart=/usr/bin/python3 $INSTALL_DIR/cosmic_server.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Give time for display to connect
StartLimitInterval=200
StartLimitBurst=5

[Install]
WantedBy=multi-user.target
EOF

echo "✅ Service file created"
echo ""

echo "🔄 Reloading systemd..."
sudo systemctl daemon-reload

echo "✅ Enabling Cosmic Command Center service..."
sudo systemctl enable cosmic-display.service

echo ""
echo "======================================"
echo " Installation Complete!"
echo "======================================"
echo ""
echo "📝 BEFORE STARTING:"
echo "   1. Edit config.py with your settings:"
echo "      nano $INSTALL_DIR/config.py"
echo "   2. Set your ZIP_CODE and NEWS_API_KEY"
echo "   3. Flash the Pico (see pico/deploy.sh)"
echo ""
echo "📋 Service Commands:"
echo "   Start:   sudo systemctl start cosmic-display"
echo "   Stop:    sudo systemctl stop cosmic-display"
echo "   Restart: sudo systemctl restart cosmic-display"
echo "   Status:  sudo systemctl status cosmic-display"
echo "   Logs:    sudo journalctl -u cosmic-display -f"
echo ""
echo "🚀 Starting Cosmic Command Center now..."
sudo systemctl start cosmic-display

sleep 2
echo ""
sudo systemctl status cosmic-display --no-pager | head -15

echo ""
echo "✅ Cosmic Command Center is running!"
echo "   The display will start automatically on boot."
echo ""
