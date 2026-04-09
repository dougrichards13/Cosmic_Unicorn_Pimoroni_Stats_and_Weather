#!/usr/bin/env python3
"""
Cosmic Command Center - Pi 500 Server
======================================
Collects weather, tech/AI/cyber news, system stats, and sends
JSON commands over USB serial to the Cosmic Unicorn display.

Based on the Galactic Unicorn Scroller architecture by Smart Factory.
"""

import time
import json
import serial
import random
import requests
import psutil
from datetime import datetime
from collections import deque
from config import (
    ZIP_CODE, COUNTRY, TIMEZONE, NEWS_API_KEY, HEADER_TEXT,
    SERIAL_PORT, SERIAL_BAUD, WEATHER_REFRESH, NEWS_REFRESH,
    SYSTEM_STATS_REFRESH, DISPLAY_UPDATE_RATE, AUTO_ROTATE_INTERVAL,
    CUSTOM_HEADLINES,
)


# ─── Zip Code to Coordinates Lookup ──────────────────────────────────────────

# Common US zip code prefixes mapped to approximate coordinates.
# The server uses the free Open-Meteo geocoding API for exact lookup.
def zip_to_coords(zip_code, country="US"):
    """Convert a zip/postal code to lat/lon using Open-Meteo geocoding."""
    try:
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {"name": zip_code, "count": 1, "language": "en", "format": "json"}
        resp = requests.get(url, params=params, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])
            if results:
                return results[0]["latitude"], results[0]["longitude"]
    except Exception as e:
        print(f"Geocoding error: {e}")

    # Fallback: use nominatim for zip code lookup
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "postalcode": zip_code,
            "country": country,
            "format": "json",
            "limit": 1,
        }
        headers = {"User-Agent": "CosmicCommandCenter/1.0"}
        resp = requests.get(url, params=params, headers=headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        print(f"Nominatim fallback error: {e}")

    # Last resort: Kansas City, MO
    print("Using default coordinates (Kansas City, MO)")
    return 39.2, -94.6


# ─── Data Collectors ─────────────────────────────────────────────────────────

class DataCollector:
    """Gathers all data feeds for the Cosmic Command Center."""

    WEATHER_CONDITIONS = {
        0: "Clear",
        1: "Mostly Clear", 2: "Partly Cloudy", 3: "Overcast",
        45: "Foggy", 48: "Fog",
        51: "Light Drizzle", 53: "Drizzle", 55: "Heavy Drizzle",
        61: "Light Rain", 63: "Rain", 65: "Heavy Rain",
        66: "Freezing Rain", 67: "Heavy Freezing Rain",
        71: "Light Snow", 73: "Snow", 75: "Heavy Snow",
        77: "Snow Grains",
        80: "Light Showers", 81: "Showers", 82: "Heavy Showers",
        85: "Light Snow Showers", 86: "Heavy Snow Showers",
        95: "Thunderstorm", 96: "Hail Thunderstorm", 99: "Heavy Hail",
    }

    # Map WMO codes to simple icon names for the Pico renderer
    WEATHER_ICONS = {
        0: "sun", 1: "sun", 2: "cloud_sun", 3: "cloud",
        45: "fog", 48: "fog",
        51: "rain", 53: "rain", 55: "rain",
        61: "rain", 63: "rain", 65: "rain",
        66: "rain", 67: "rain",
        71: "snow", 73: "snow", 75: "snow", 77: "snow",
        80: "rain", 81: "rain", 82: "rain",
        85: "snow", 86: "snow",
        95: "storm", 96: "storm", 99: "storm",
    }

    def __init__(self):
        self.lat, self.lon = zip_to_coords(ZIP_CODE, COUNTRY)
        print(f"Location: {ZIP_CODE} -> ({self.lat:.2f}, {self.lon:.2f})")

        # Cached data
        self.weather = {}
        self.tech_news = []
        self.cyber_news = []
        self.hacker_news = []
        self.cpu_history = deque(maxlen=32)

        # Timestamps for refresh gating
        self.last_weather = 0
        self.last_news = 0

    def get_weather(self):
        """Fetch current weather from Open-Meteo (free, no API key)."""
        now = time.time()
        if now - self.last_weather < WEATHER_REFRESH and self.weather:
            return self.weather

        try:
            url = "https://api.open-meteo.com/v1/forecast"
            params = {
                "latitude": self.lat,
                "longitude": self.lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code,"
                           "wind_speed_10m,apparent_temperature",
                "temperature_unit": "fahrenheit",
                "wind_speed_unit": "mph",
                "timezone": TIMEZONE,
            }
            resp = requests.get(url, params=params, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                current = data.get("current", {})
                code = current.get("weather_code", 0)
                self.weather = {
                    "temp": round(current.get("temperature_2m", 0)),
                    "feels": round(current.get("apparent_temperature", 0)),
                    "humidity": round(current.get("relative_humidity_2m", 0)),
                    "wind": round(current.get("wind_speed_10m", 0)),
                    "condition": self.WEATHER_CONDITIONS.get(code, "Unknown"),
                    "icon": self.WEATHER_ICONS.get(code, "cloud"),
                }
                self.last_weather = now
                print(f"Weather updated: {self.weather['temp']}°F, {self.weather['condition']}")
        except Exception as e:
            print(f"Weather error: {e}")

        return self.weather or {
            "temp": 0, "feels": 0, "humidity": 0, "wind": 0,
            "condition": "N/A", "icon": "cloud",
        }

    def get_tech_news(self):
        """Fetch AI/tech news from NewsAPI."""
        now = time.time()
        if now - self.last_news < NEWS_REFRESH and self.tech_news:
            return self.tech_news

        self._refresh_all_news()
        return self.tech_news

    def get_cyber_alerts(self):
        """Fetch cybersecurity news from NewsAPI."""
        now = time.time()
        if now - self.last_news < NEWS_REFRESH and self.cyber_news:
            return self.cyber_news

        self._refresh_all_news()
        return self.cyber_news

    def _refresh_all_news(self):
        """Batch-refresh all news feeds."""
        if NEWS_API_KEY == "your_newsapi_key_here":
            self.tech_news = [
                "AI: Large language models reshape enterprise workflows",
                "TECH: Cloud-native architectures dominate 2026 strategy",
                "AI: Autonomous agents enter production deployments",
                "TECH: Edge computing cuts latency by 80% in IoT trials",
                "AI: Multimodal AI models break new benchmarks",
            ]
            self.cyber_news = [
                "CYBER: Zero-trust adoption reaches 60% in enterprise",
                "CYBER: CISA warns of active exploitation in critical CVE",
                "CYBER: Ransomware attacks shift to supply chain targets",
                "CYBER: AI-powered threat detection reduces MTTR by 70%",
                "CYBER: Cloud security posture management goes mainstream",
            ]
            self.last_news = time.time()
            return

        # Fetch tech/AI news
        try:
            resp = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    "q": "artificial intelligence OR cloud computing OR tech startups",
                    "language": "en",
                    "sortBy": "publishedAt",
                    "pageSize": 8,
                    "apiKey": NEWS_API_KEY,
                },
                timeout=5,
            )
            if resp.status_code == 200:
                articles = resp.json().get("articles", [])
                self.tech_news = []
                for a in articles[:5]:
                    title = a["title"].split(" - ")[0][:70]
                    self.tech_news.append(f"AI: {title}")
                print(f"Tech news: {len(self.tech_news)} articles")
        except Exception as e:
            print(f"Tech news error: {e}")

        # Fetch cyber news
        try:
            resp = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    "q": "cybersecurity OR data breach OR ransomware OR zero day vulnerability",
                    "language": "en",
                    "sortBy": "publishedAt",
                    "pageSize": 8,
                    "apiKey": NEWS_API_KEY,
                },
                timeout=5,
            )
            if resp.status_code == 200:
                articles = resp.json().get("articles", [])
                self.cyber_news = []
                for a in articles[:5]:
                    title = a["title"].split(" - ")[0][:70]
                    self.cyber_news.append(f"CYBER: {title}")
                print(f"Cyber news: {len(self.cyber_news)} articles")
        except Exception as e:
            print(f"Cyber news error: {e}")

        self.last_news = time.time()

    def get_hacker_news(self):
        """Fetch top stories from Hacker News (free, no key needed)."""
        now = time.time()
        if now - self.last_news < NEWS_REFRESH and self.hacker_news:
            return self.hacker_news

        try:
            resp = requests.get(
                "https://hacker-news.firebaseio.com/v0/topstories.json",
                timeout=5,
            )
            if resp.status_code == 200:
                story_ids = resp.json()[:5]
                self.hacker_news = []
                for sid in story_ids:
                    sr = requests.get(
                        f"https://hacker-news.firebaseio.com/v0/item/{sid}.json",
                        timeout=3,
                    )
                    if sr.status_code == 200:
                        title = sr.json().get("title", "")[:70]
                        self.hacker_news.append(f"HN: {title}")
                print(f"Hacker News: {len(self.hacker_news)} stories")
        except Exception as e:
            print(f"Hacker News error: {e}")

        return self.hacker_news or ["HN: Loading top stories..."]

    def get_custom_headlines(self):
        """Return user-configured custom headlines."""
        return [f"SF: {h}" if not h.startswith("Smart Factory") else h
                for h in CUSTOM_HEADLINES if h]

    def get_system_stats(self):
        """Get Pi 500 system stats via psutil."""
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            # CPU temp (Linux-specific)
            temp = 0
            try:
                temps = psutil.sensors_temperatures()
                if "cpu_thermal" in temps:
                    temp = round(temps["cpu_thermal"][0].current)
                elif temps:
                    first_key = list(temps.keys())[0]
                    temp = round(temps[first_key][0].current)
            except (AttributeError, KeyError):
                pass

            disk = psutil.disk_usage("/").percent
            self.cpu_history.append(round(cpu))

            return {
                "cpu": round(cpu),
                "ram": round(ram),
                "temp": temp,
                "disk": round(disk),
                "history": list(self.cpu_history),
            }
        except Exception as e:
            print(f"System stats error: {e}")
            return {"cpu": 0, "ram": 0, "temp": 0, "disk": 0, "history": []}


# ─── Display Manager ─────────────────────────────────────────────────────────

class CosmicServer:
    """Manages modes and serial communication with the Cosmic Unicorn."""

    MODES = ["dashboard", "ambient", "system", "tech"]

    def __init__(self):
        self.data = DataCollector()
        self.serial = None
        self.mode_index = 0
        self.auto_rotate = AUTO_ROTATE_INTERVAL > 0
        self.last_rotate = time.time()
        self.running = True

        self._connect_serial()

    def _connect_serial(self):
        """Establish serial connection to the Cosmic Unicorn."""
        try:
            self.serial = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=0.1)
            time.sleep(2)  # Wait for Pico to reset after serial connect
            print(f"Connected to Cosmic Unicorn on {SERIAL_PORT}")
        except Exception as e:
            print(f"Serial connection error: {e}")
            print("Running in offline mode (data collection only)")
            self.serial = None

    def send(self, payload):
        """Send a JSON command to the Cosmic Unicorn."""
        if not self.serial:
            return
        try:
            msg = json.dumps(payload, separators=(",", ":")) + "\n"
            self.serial.write(msg.encode("utf-8"))
            self.serial.flush()
        except Exception as e:
            print(f"Serial send error: {e}")
            # Try to reconnect
            try:
                self.serial.close()
            except Exception:
                pass
            self._connect_serial()

    def read_button(self):
        """Check for button press messages from the Pico."""
        if not self.serial or not self.serial.in_waiting:
            return None
        try:
            line = self.serial.readline().decode("utf-8").strip()
            if line:
                return json.loads(line)
        except Exception:
            pass
        return None

    @property
    def current_mode(self):
        return self.MODES[self.mode_index]

    def next_mode(self):
        self.mode_index = (self.mode_index + 1) % len(self.MODES)
        self.last_rotate = time.time()
        print(f"Mode -> {self.current_mode}")

    def prev_mode(self):
        self.mode_index = (self.mode_index - 1) % len(self.MODES)
        self.last_rotate = time.time()
        print(f"Mode -> {self.current_mode}")

    def build_dashboard_payload(self):
        """Build Mode 1: Clock + Weather Dashboard."""
        now = datetime.now()
        weather = self.data.get_weather()

        # Build ticker items from all news sources
        ticker = []
        ticker.extend(self.data.get_custom_headlines())
        ticker.extend(self.data.get_tech_news()[:2])
        ticker.extend(self.data.get_cyber_alerts()[:1])
        ticker.extend(self.data.get_hacker_news()[:2])
        random.shuffle(ticker)

        return {
            "cmd": "dashboard",
            "header": HEADER_TEXT,
            "time": now.strftime("%H:%M"),
            "sec": now.second,
            "date": now.strftime("%a %b %d"),
            "temp": weather.get("temp", 0),
            "feels": weather.get("feels", 0),
            "humidity": weather.get("humidity", 0),
            "wind": weather.get("wind", 0),
            "condition": weather.get("condition", "N/A"),
            "icon": weather.get("icon", "cloud"),
            "ticker": ticker[:8],
        }

    def build_ambient_payload(self):
        """Build Mode 2: Ambient Effects (minimal - Pico runs effects locally)."""
        return {"cmd": "ambient"}

    def build_system_payload(self):
        """Build Mode 3: Pi 500 System Monitor."""
        stats = self.data.get_system_stats()
        return {
            "cmd": "system",
            "cpu": stats["cpu"],
            "ram": stats["ram"],
            "temp": stats["temp"],
            "disk": stats["disk"],
            "history": stats["history"],
        }

    def build_tech_payload(self):
        """Build Mode 4: CTO Tech Dashboard."""
        headlines = []
        for item in self.data.get_tech_news():
            headlines.append({"cat": "AI", "text": item})
        for item in self.data.get_cyber_alerts():
            headlines.append({"cat": "CYBER", "text": item})
        for item in self.data.get_hacker_news():
            headlines.append({"cat": "HN", "text": item})
        random.shuffle(headlines)

        return {
            "cmd": "tech",
            "header": "CTO BRIEFING",
            "headlines": headlines[:10],
        }

    def update(self):
        """Send one update cycle to the display."""
        # Check for button presses from Pico
        msg = self.read_button()
        if msg:
            btn = msg.get("button", "")
            if btn == "A":
                self.next_mode()
            elif btn == "B":
                self.prev_mode()
            elif btn == "C":
                # Force refresh
                self.data.last_weather = 0
                self.data.last_news = 0
                print("Force refresh triggered")
            elif btn == "D":
                self.auto_rotate = not self.auto_rotate
                print(f"Auto-rotate: {'ON' if self.auto_rotate else 'OFF'}")

        # Auto-rotate if enabled
        if self.auto_rotate and AUTO_ROTATE_INTERVAL > 0:
            if time.time() - self.last_rotate > AUTO_ROTATE_INTERVAL:
                self.next_mode()

        # Build and send payload for current mode
        if self.current_mode == "dashboard":
            payload = self.build_dashboard_payload()
        elif self.current_mode == "ambient":
            payload = self.build_ambient_payload()
        elif self.current_mode == "system":
            payload = self.build_system_payload()
        elif self.current_mode == "tech":
            payload = self.build_tech_payload()
        else:
            payload = self.build_dashboard_payload()

        self.send(payload)

    def run(self):
        """Main loop."""
        print("=" * 50)
        print("  Cosmic Command Center")
        print(f"  Header: {HEADER_TEXT}")
        print(f"  Location: {ZIP_CODE}")
        print(f"  Mode: {self.current_mode}")
        print("=" * 50)

        # Prime the data caches
        print("Priming data caches...")
        self.data.get_weather()
        self.data.get_tech_news()
        self.data.get_cyber_alerts()
        self.data.get_hacker_news()
        # Initialize CPU percent (first call returns 0)
        psutil.cpu_percent(interval=None)
        print("Ready. Entering main loop.\n")

        while self.running:
            try:
                self.update()
                time.sleep(DISPLAY_UPDATE_RATE)
            except KeyboardInterrupt:
                print("\nShutting down...")
                self.running = False
            except Exception as e:
                print(f"Main loop error: {e}")
                time.sleep(5)

        # Clean shutdown
        if self.serial:
            try:
                self.send({"cmd": "off"})
                self.serial.close()
            except Exception:
                pass
        print("Goodbye.")


# ─── Entry Point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    server = CosmicServer()
    server.run()
