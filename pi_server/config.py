"""
Cosmic Command Center - Configuration
======================================
Edit these values to customize your display.
Any developer can clone this project and just update this file.
"""

# ── Location ──────────────────────────────────────────────
# Your zip code and country. Used for weather data.
# The server will auto-convert zip to lat/lon coordinates.
ZIP_CODE = "64153"          # Kansas City, MO
COUNTRY = "US"
TIMEZONE = "America/Chicago"

# ── API Keys ──────────────────────────────────────────────
# NewsAPI - free tier at https://newsapi.org/register
NEWS_API_KEY = "your_newsapi_key_here"

# ── Display ───────────────────────────────────────────────
HEADER_TEXT = "SMART FACTORY"

# ── Serial Connection ─────────────────────────────────────
# The USB serial port where the Cosmic Unicorn is connected.
# On Raspberry Pi / Linux this is typically /dev/ttyACM0
# On Mac it may be /dev/tty.usbmodem* or /dev/cu.usbmodem*
SERIAL_PORT = "/dev/ttyACM0"
SERIAL_BAUD = 115200

# ── Data Refresh Intervals (seconds) ─────────────────────
WEATHER_REFRESH = 300       # 5 minutes
NEWS_REFRESH = 300          # 5 minutes
SYSTEM_STATS_REFRESH = 2    # 2 seconds (for live monitoring)
DISPLAY_UPDATE_RATE = 1     # How often to push data to display

# ── Auto-Rotate ──────────────────────────────────────────
AUTO_ROTATE_INTERVAL = 120  # Seconds between mode switches (0 = disabled)

# ── Custom Headlines ──────────────────────────────────────
# Add your own messages here. They'll appear in the news ticker.
CUSTOM_HEADLINES = [
    # "Smart Factory: Team standup at 9AM",
    # "Smart Factory: Deploy v2.4 scheduled Friday",
    # "Smart Factory: Quarterly review next week",
]
