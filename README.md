# Cosmic Command Center

A multi-mode animated desk display for the **Pimoroni Cosmic Unicorn** (32×32 RGB LED matrix), powered by a **Raspberry Pi 500** over USB serial.

Built by **Smart Factory** — making tech intelligence visible.

![License](https://img.shields.io/badge/license-GPL--3.0-blue)

## Features

- **Clock + Weather Dashboard** — Large animated clock, live weather with pixel-art icons, scrolling news ticker
- **Ambient Effects** — Fire, plasma, rainbow sweep, and Matrix rain — gorgeous desk light
- **Pi 500 System Monitor** — Live CPU, RAM, and temperature with animated bar graphs and sparkline history
- **CTO Tech Dashboard** — AI/tech news, cybersecurity alerts, and Hacker News top stories
- **Button Controls** — Cycle modes, force refresh, toggle auto-rotate, adjust brightness
- **Easy Customization** — Just edit `config.py` with your zip code and API key

## Hardware Requirements

- **Pimoroni Cosmic Unicorn** (32×32 RGB LED matrix with Pico W aboard)
- **Raspberry Pi 500** (or any Pi with USB)
- **USB micro-B cable** (connects Pi to Cosmic Unicorn for power + data)
- Internet connection (for weather and news feeds)

## Architecture

```
Pi 500 (cosmic_server.py)         USB Serial         Cosmic Unicorn (main.py)
┌──────────────────────────┐    ──────────────>    ┌────────────────────────┐
│ Weather API (Open-Meteo)  │    JSON commands      │ MicroPython renderer   │
│ Tech/AI News (NewsAPI)    │                       │ 4 display modes        │
│ Cyber Alerts (NewsAPI)    │                       │ Procedural effects     │
│ Hacker News (free API)    │                       │ Button handling        │
│ Pi 500 system stats       │                       │ Auto-brightness        │
│ Custom headlines          │                       │                        │
└──────────────────────────┘                        └────────────────────────┘
```

## Quick Start

### 1. Flash the Cosmic Unicorn

Make sure your Cosmic Unicorn has the latest [Pimoroni MicroPython firmware](https://github.com/pimoroni/unicorn/releases/latest) installed.

Then deploy the display code:

```bash
cd pico
chmod +x deploy.sh
./deploy.sh
```

The display should show a rainbow animation followed by "READY".

### 2. Configure the Pi 500

Edit the configuration file with your settings:

```bash
cd pi_server
nano config.py
```

At minimum, set:
- `ZIP_CODE` — your zip/postal code (default: `"64153"` for Kansas City, MO)
- `NEWS_API_KEY` — get a free key at [newsapi.org](https://newsapi.org/register)

### 3. Install and Run

```bash
cd pi_server
chmod +x install.sh
./install.sh
```

This installs Python dependencies, creates a systemd service, and starts the display.

## Display Modes

### Mode 1: Clock + Weather Dashboard
The primary "desk at a glance" mode:
- **Header**: "SMART FACTORY" (configurable) with color-cycling animation
- **Clock**: Large HH:MM digits with smooth gradient colors and blinking colon
- **Date**: Centered date line
- **Weather**: Animated pixel-art icon + temperature + conditions
- **Ticker**: Scrolling news headlines in vibrant colors

### Mode 2: Ambient Effects
Full-screen procedural effects, auto-cycling every 60 seconds:
- **Fire** — Realistic flame simulation rising from the bottom
- **Plasma** — Smooth sinusoidal color waves
- **Rainbow** — Diagonal rainbow sweep
- **Matrix Rain** — Green falling characters (Matrix-style)

### Mode 3: Pi 500 System Monitor
Live hardware stats with animated bar graphs:
- CPU usage (green → yellow → red gradient)
- RAM usage
- CPU history sparkline (bottom 8 rows)

### Mode 4: CTO Tech Dashboard
Scrolling intelligence briefing:
- AI and tech news headlines
- Cybersecurity alerts
- Hacker News top stories
- Color-coded by category

## Button Controls

| Button | Action |
|--------|--------|
| **A** | Next mode |
| **B** | Previous mode |
| **C** | Force data refresh (or cycle ambient sub-effect) |
| **D** | Toggle auto-rotate on/off |
| **Brightness +** | Increase display brightness |
| **Brightness -** | Decrease display brightness |
| **Sleep** | Toggle display on/off |

## Configuration

All customization is in `pi_server/config.py`:

```python
# Location — change to your zip code
ZIP_CODE = "64153"          # Kansas City, MO
COUNTRY = "US"
TIMEZONE = "America/Chicago"

# API Keys
NEWS_API_KEY = "your_key"   # Free from newsapi.org

# Display
HEADER_TEXT = "SMART FACTORY"

# Custom Headlines — add your own messages
CUSTOM_HEADLINES = [
    "Smart Factory: Team standup at 9AM",
    "Smart Factory: Deploy v2.4 scheduled Friday",
]
```

## Project Structure

```
├── pi_server/
│   ├── cosmic_server.py    # Pi 500 data collector + serial sender
│   ├── config.py           # User-editable configuration
│   ├── install.sh          # systemd service installer
│   └── requirements.txt    # Python dependencies
├── pico/
│   ├── main.py             # MicroPython display renderer
│   ├── WIFI_CONFIG.py      # WiFi credentials (for NTP backup)
│   └── deploy.sh           # Flash script for Pico
└── README.md
```

## Service Management

```bash
# Start
sudo systemctl start cosmic-display

# Stop
sudo systemctl stop cosmic-display

# Restart (after editing config)
sudo systemctl restart cosmic-display

# Status
sudo systemctl status cosmic-display

# View live logs
sudo journalctl -u cosmic-display -f
```

## Data Sources

| Feed | API | Key Required? |
|------|-----|---------------|
| Weather | [Open-Meteo](https://open-meteo.com/) | No (free) |
| Tech/AI News | [NewsAPI](https://newsapi.org/) | Yes (free tier) |
| Cyber Alerts | [NewsAPI](https://newsapi.org/) | Yes (same key) |
| Hacker News | [HN Firebase API](https://github.com/HackerNews/API) | No (free) |
| System Stats | `psutil` (local) | No |

## Troubleshooting

### Display not showing anything
```bash
# Check service status
sudo systemctl status cosmic-display

# Check if display is connected
ls /dev/ttyACM*

# Check logs
sudo journalctl -u cosmic-display -n 50
```

### No news appearing
- Verify your `NEWS_API_KEY` in `config.py`
- Check internet connection
- The server includes fallback demo headlines if the key isn't set

### Weather shows wrong location
- Update `ZIP_CODE` in `config.py`
- The server auto-converts zip to coordinates via geocoding API

## Deploying to Another Pi

```bash
# Copy the project
scp -r ~/Cosmic_Unicorn_Pimoroni_Visualizer pi@[new-pi-ip]:~/

# On the new Pi
cd ~/Cosmic_Unicorn_Pimoroni_Visualizer/pi_server
nano config.py  # Set your zip code + API key
./install.sh
```

## Credits

- Based on the [Galactic Unicorn Scroller](https://github.com/dougrichards13/Galactic_Unicorn_Scroller) project
- [Pimoroni Cosmic Unicorn](https://shop.pimoroni.com/products/cosmic-unicorn) hardware
- [Pimoroni MicroPython libraries](https://github.com/pimoroni/unicorn)

## License

GPL-3.0 — See [LICENSE](LICENSE) for details.

---

**Built by Smart Factory** 🚀
