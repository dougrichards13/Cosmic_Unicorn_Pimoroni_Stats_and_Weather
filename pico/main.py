"""
Cosmic Command Center - Pico W Display Renderer
=================================================
Runs on the Cosmic Unicorn (32x32 RGB LED matrix).
Receives JSON commands from the Pi 500 over USB serial and renders
multi-mode graphical displays.

Modes:
  1. Dashboard - Clock + Weather + News Ticker
  2. Ambient  - Fire / Plasma / Rainbow / Matrix Rain
  3. System   - Pi 500 CPU/RAM/Temp bar graphs
  4. Tech     - CTO Briefing headline scroller
"""

from cosmic import CosmicUnicorn
from picographics import PicoGraphics, DISPLAY_COSMIC_UNICORN
import time
import math
import sys
import json
import random

# ─── Hardware Init ────────────────────────────────────────────────────────────

cu = CosmicUnicorn()
gfx = PicoGraphics(display=DISPLAY_COSMIC_UNICORN)

WIDTH = CosmicUnicorn.WIDTH   # 32
HEIGHT = CosmicUnicorn.HEIGHT  # 32

cu.set_brightness(0.5)

# ─── Color Palette ────────────────────────────────────────────────────────────

BLACK = gfx.create_pen(0, 0, 0)
WHITE = gfx.create_pen(255, 255, 255)
GREY = gfx.create_pen(80, 80, 80)
RED = gfx.create_pen(255, 30, 30)
GREEN = gfx.create_pen(0, 255, 80)
BLUE = gfx.create_pen(40, 100, 255)
CYAN = gfx.create_pen(0, 255, 255)
YELLOW = gfx.create_pen(255, 220, 0)
ORANGE = gfx.create_pen(255, 140, 0)
PURPLE = gfx.create_pen(180, 60, 255)
PINK = gfx.create_pen(255, 80, 180)
TEAL = gfx.create_pen(0, 200, 180)

TICKER_COLORS = [CYAN, GREEN, YELLOW, ORANGE, PINK, PURPLE, TEAL, BLUE]

# ─── State ────────────────────────────────────────────────────────────────────

# Latest data from Pi 500
data = {}

# Scrolling state
ticker_scroll = 0.0
ticker_text = ""
ticker_color_idx = 0
header_scroll = 0.0

# Ambient effect state
ambient_sub = 0       # 0=fire, 1=plasma, 2=rainbow, 3=matrix
ambient_timer = 0
AMBIENT_CYCLE = 60    # seconds between sub-mode switches
fire_grid = [[0.0] * WIDTH for _ in range(HEIGHT)]
matrix_drops = [random.randint(-HEIGHT, 0) for _ in range(WIDTH)]

# Tech scroll state
tech_scroll = 0.0
tech_text = ""


# ─── Pixel Art: Weather Icons (8x8) ──────────────────────────────────────────
# Each icon is an 8x8 grid: list of (row, col, r, g, b) tuples.

def draw_icon_sun(x, y):
    """Draw a sun icon at (x, y)."""
    sun_color = gfx.create_pen(255, 200, 0)
    ray_color = gfx.create_pen(255, 160, 0)
    gfx.set_pen(sun_color)
    # Center circle (3x3)
    for dy in range(2, 5):
        for dx in range(2, 5):
            gfx.pixel(x + dx, y + dy)
    # Extra center
    gfx.pixel(x + 3, y + 1)
    gfx.pixel(x + 3, y + 5)
    gfx.pixel(x + 1, y + 3)
    gfx.pixel(x + 5, y + 3)
    # Rays
    gfx.set_pen(ray_color)
    t = time.ticks_ms() // 500
    if t % 2 == 0:
        gfx.pixel(x + 0, y + 0)
        gfx.pixel(x + 6, y + 0)
        gfx.pixel(x + 0, y + 6)
        gfx.pixel(x + 6, y + 6)
    else:
        gfx.pixel(x + 3, y + 0)
        gfx.pixel(x + 0, y + 3)
        gfx.pixel(x + 6, y + 3)
        gfx.pixel(x + 3, y + 6)


def draw_icon_cloud(x, y):
    """Draw a cloud icon at (x, y)."""
    c = gfx.create_pen(200, 200, 220)
    gfx.set_pen(c)
    for dx in range(1, 6):
        gfx.pixel(x + dx, y + 4)
        gfx.pixel(x + dx, y + 3)
    for dx in range(2, 5):
        gfx.pixel(x + dx, y + 2)
    gfx.pixel(x + 3, y + 1)
    gfx.pixel(x + 2, y + 5)
    gfx.pixel(x + 3, y + 5)
    gfx.pixel(x + 4, y + 5)


def draw_icon_cloud_sun(x, y):
    """Draw a partly cloudy icon."""
    # Small sun peeking out
    s = gfx.create_pen(255, 200, 0)
    gfx.set_pen(s)
    gfx.pixel(x + 5, y + 1)
    gfx.pixel(x + 6, y + 1)
    gfx.pixel(x + 5, y + 2)
    gfx.pixel(x + 6, y + 2)
    # Cloud in front
    draw_icon_cloud(x, y)


def draw_icon_rain(x, y):
    """Draw a rain icon."""
    draw_icon_cloud(x, y)
    drop = gfx.create_pen(80, 150, 255)
    gfx.set_pen(drop)
    t = (time.ticks_ms() // 300) % 3
    gfx.pixel(x + 2, y + 5 + t)
    gfx.pixel(x + 4, y + 6 + (t + 1) % 3)


def draw_icon_snow(x, y):
    """Draw a snow icon."""
    draw_icon_cloud(x, y)
    s = gfx.create_pen(200, 220, 255)
    gfx.set_pen(s)
    t = (time.ticks_ms() // 400) % 2
    gfx.pixel(x + 2, y + 5 + t)
    gfx.pixel(x + 4, y + 6 + t)
    gfx.pixel(x + 3, y + 6 + (1 - t))


def draw_icon_storm(x, y):
    """Draw a thunderstorm icon."""
    draw_icon_cloud(x, y)
    bolt = gfx.create_pen(255, 255, 100)
    gfx.set_pen(bolt)
    gfx.pixel(x + 3, y + 5)
    gfx.pixel(x + 2, y + 6)
    gfx.pixel(x + 3, y + 6)
    gfx.pixel(x + 3, y + 7)


def draw_icon_fog(x, y):
    """Draw a fog icon."""
    c = gfx.create_pen(160, 160, 180)
    gfx.set_pen(c)
    for row in [2, 4, 6]:
        for dx in range(1, 6):
            gfx.pixel(x + dx, y + row)


ICON_FUNCS = {
    "sun": draw_icon_sun,
    "cloud": draw_icon_cloud,
    "cloud_sun": draw_icon_cloud_sun,
    "rain": draw_icon_rain,
    "snow": draw_icon_snow,
    "storm": draw_icon_storm,
    "fog": draw_icon_fog,
}


# ─── Drawing Helpers ──────────────────────────────────────────────────────────

def hsv_to_rgb(h, s, v):
    """Convert HSV (0-1 range) to RGB (0-255)."""
    if s == 0.0:
        r = g = b = int(v * 255)
        return r, g, b
    i = int(h * 6.0)
    f = (h * 6.0) - i
    p = int(v * (1.0 - s) * 255)
    q = int(v * (1.0 - s * f) * 255)
    t = int(v * (1.0 - s * (1.0 - f)) * 255)
    v = int(v * 255)
    i = i % 6
    if i == 0: return v, t, p
    if i == 1: return q, v, p
    if i == 2: return p, v, t
    if i == 3: return p, q, v
    if i == 4: return t, p, v
    return v, p, q


def color_bar(value, max_val=100):
    """Return green->yellow->red pen based on percentage."""
    ratio = min(value / max_val, 1.0)
    if ratio < 0.5:
        r = int(ratio * 2 * 255)
        g = 255
    else:
        r = 255
        g = int((1.0 - ratio) * 2 * 255)
    return gfx.create_pen(r, g, 0)


def draw_bar(x, y, w, h, value, max_val=100, label=""):
    """Draw a horizontal bar graph."""
    fill_w = int((min(value, max_val) / max_val) * w)
    # Background
    gfx.set_pen(gfx.create_pen(30, 30, 40))
    gfx.rectangle(x, y, w, h)
    # Fill
    pen = color_bar(value, max_val)
    gfx.set_pen(pen)
    if fill_w > 0:
        gfx.rectangle(x, y, fill_w, h)
    # Label
    if label:
        gfx.set_pen(WHITE)
        gfx.text(label, x, y - 7, -1, 0.4)


# ─── Mode 1: Dashboard ───────────────────────────────────────────────────────

def render_dashboard():
    """Render the Clock + Weather + Ticker dashboard."""
    global ticker_scroll, ticker_text, ticker_color_idx, header_scroll

    gfx.set_pen(BLACK)
    gfx.clear()

    header = data.get("header", "SMART FACTORY")
    time_str = data.get("time", "00:00")
    sec = data.get("sec", 0)
    date_str = data.get("date", "--- --- --")
    temp = data.get("temp", 0)
    condition = data.get("condition", "N/A")
    icon_name = data.get("icon", "cloud")
    wind = data.get("wind", 0)
    humidity = data.get("humidity", 0)
    ticker_items = data.get("ticker", [])

    # ── Row 0-1: Header bar ──
    hue = (time.ticks_ms() / 8000.0) % 1.0
    r, g, b = hsv_to_rgb(hue, 0.8, 0.6)
    header_pen = gfx.create_pen(r, g, b)
    gfx.set_pen(gfx.create_pen(r // 4, g // 4, b // 4))
    gfx.rectangle(0, 0, WIDTH, 8)
    gfx.set_pen(header_pen)
    header_w = gfx.measure_text(header, 0.4)
    # Slow scroll if text is wider than display
    if header_w > WIDTH:
        header_scroll += 0.3
        if header_scroll > header_w + WIDTH:
            header_scroll = 0
        gfx.text(header, round(WIDTH - header_scroll), 1, -1, 0.4)
    else:
        cx = (WIDTH - header_w) // 2
        gfx.text(header, cx, 1, -1, 0.4)

    # ── Row 8-17: Large clock ──
    # Time with color gradient
    hue2 = (time.ticks_ms() / 12000.0) % 1.0
    r2, g2, b2 = hsv_to_rgb(hue2, 0.7, 1.0)
    time_pen = gfx.create_pen(r2, g2, b2)
    gfx.set_pen(time_pen)

    # Blinking colon
    if sec % 2 == 0:
        display_time = time_str
    else:
        display_time = time_str.replace(":", " ")

    tw = gfx.measure_text(display_time, 1)
    tx = (WIDTH - tw) // 2
    gfx.text(display_time, tx, 8, -1, 1)

    # ── Row 18-19: Date ──
    gfx.set_pen(gfx.create_pen(120, 140, 180))
    dw = gfx.measure_text(date_str, 0.4)
    dx = (WIDTH - dw) // 2
    gfx.text(date_str, dx, 18, -1, 0.4)

    # ── Row 20-25: Weather ──
    # Icon
    icon_func = ICON_FUNCS.get(icon_name, draw_icon_cloud)
    icon_func(1, 20)

    # Temp
    temp_str = "{}F".format(temp)
    gfx.set_pen(YELLOW)
    gfx.text(temp_str, 10, 20, -1, 0.4)

    # Condition text
    gfx.set_pen(gfx.create_pen(150, 180, 200))
    gfx.text(condition[:10], 10, 26, -1, 0.35)

    # ── Row 26-31: News ticker ──
    if ticker_items:
        sep = "  ***  "
        ticker_text = sep.join(ticker_items) + sep
    elif not ticker_text:
        ticker_text = "Waiting for data...  ***  "

    gfx.set_pen(gfx.create_pen(15, 15, 25))
    gfx.rectangle(0, 27, WIDTH, 5)

    ticker_pen = TICKER_COLORS[ticker_color_idx % len(TICKER_COLORS)]
    gfx.set_pen(ticker_pen)
    tw = gfx.measure_text(ticker_text, 0.4)
    gfx.text(ticker_text, round(-ticker_scroll), 28, -1, 0.4)

    ticker_scroll += 0.5
    if ticker_scroll > tw:
        ticker_scroll = 0
        ticker_color_idx += 1


# ─── Mode 2: Ambient Effects ─────────────────────────────────────────────────

def render_ambient():
    """Render the current ambient sub-effect."""
    global ambient_sub, ambient_timer

    # Auto-cycle sub-modes
    now = time.ticks_ms() // 1000
    if now - ambient_timer > AMBIENT_CYCLE:
        ambient_sub = (ambient_sub + 1) % 4
        ambient_timer = now

    if ambient_sub == 0:
        render_fire()
    elif ambient_sub == 1:
        render_plasma()
    elif ambient_sub == 2:
        render_rainbow()
    elif ambient_sub == 3:
        render_matrix()


def render_fire():
    """Procedural fire effect."""
    global fire_grid

    # Seed bottom row with random heat
    for x in range(WIDTH):
        fire_grid[HEIGHT - 1][x] = random.uniform(0.5, 1.0)
        fire_grid[HEIGHT - 2][x] = random.uniform(0.3, 0.9)

    # Propagate heat upward with cooling
    for y in range(0, HEIGHT - 2):
        for x in range(WIDTH):
            left = fire_grid[y + 1][(x - 1) % WIDTH]
            center = fire_grid[y + 1][x]
            right = fire_grid[y + 1][(x + 1) % WIDTH]
            below = fire_grid[min(y + 2, HEIGHT - 1)][x]
            fire_grid[y][x] = (left + center + right + below) / 4.05

    # Render
    gfx.set_pen(BLACK)
    gfx.clear()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            v = fire_grid[y][x]
            if v > 0.7:
                r, g, b = 255, int(200 * v), int(50 * v)
            elif v > 0.4:
                r, g, b = int(255 * v * 1.3), int(100 * v), 0
            elif v > 0.15:
                r, g, b = int(180 * v), int(30 * v), 0
            else:
                r, g, b = int(60 * v), 0, 0
            gfx.set_pen(gfx.create_pen(min(r, 255), min(g, 255), min(b, 255)))
            gfx.pixel(x, y)


def render_plasma():
    """Sinusoidal plasma effect."""
    gfx.set_pen(BLACK)
    gfx.clear()
    t = time.ticks_ms() / 1000.0
    for y in range(HEIGHT):
        for x in range(WIDTH):
            v = math.sin(x / 4.0 + t)
            v += math.sin(y / 3.0 + t * 0.7)
            v += math.sin((x + y) / 5.0 + t * 0.5)
            v += math.sin(math.sqrt(x * x + y * y) / 4.0 + t * 1.3)
            v = (v + 4) / 8.0  # Normalize to 0-1
            r, g, b = hsv_to_rgb(v % 1.0, 0.9, 0.7)
            gfx.set_pen(gfx.create_pen(r, g, b))
            gfx.pixel(x, y)


def render_rainbow():
    """Diagonal rainbow sweep."""
    gfx.set_pen(BLACK)
    gfx.clear()
    t = time.ticks_ms() / 3000.0
    for y in range(HEIGHT):
        for x in range(WIDTH):
            hue = ((x + y) / (WIDTH + HEIGHT) + t) % 1.0
            r, g, b = hsv_to_rgb(hue, 0.9, 0.8)
            gfx.set_pen(gfx.create_pen(r, g, b))
            gfx.pixel(x, y)


def render_matrix():
    """Matrix-style falling green rain."""
    global matrix_drops
    gfx.set_pen(BLACK)
    gfx.clear()

    for x in range(WIDTH):
        drop_y = matrix_drops[x]
        # Draw trail
        for t in range(12):
            y = drop_y - t
            if 0 <= y < HEIGHT:
                brightness = max(0, 255 - t * 22)
                g = brightness
                r = brightness // 8
                gfx.set_pen(gfx.create_pen(r, g, 0))
                gfx.pixel(x, y)

        # Advance
        matrix_drops[x] += 1
        if matrix_drops[x] > HEIGHT + 12:
            matrix_drops[x] = random.randint(-10, -1)


# ─── Mode 3: System Monitor ──────────────────────────────────────────────────

def render_system():
    """Render Pi 500 system stats as bar graphs."""
    gfx.set_pen(BLACK)
    gfx.clear()

    cpu = data.get("cpu", 0)
    ram = data.get("ram", 0)
    temp = data.get("temp", 0)
    disk = data.get("disk", 0)
    history = data.get("history", [])

    # Title
    hue = (time.ticks_ms() / 10000.0) % 1.0
    r, g, b = hsv_to_rgb(hue, 0.6, 0.8)
    gfx.set_pen(gfx.create_pen(r, g, b))
    gfx.text("Pi 500", 2, 0, -1, 0.4)

    # CPU bar
    draw_bar(0, 12, WIDTH, 3, cpu, 100, "CPU")
    gfx.set_pen(WHITE)
    gfx.text("{}%".format(cpu), 20, 5, -1, 0.35)

    # RAM bar
    draw_bar(0, 21, WIDTH, 3, ram, 100, "RAM")
    gfx.set_pen(WHITE)
    gfx.text("{}%".format(ram), 20, 14, -1, 0.35)

    # Sparkline (bottom 8 rows)
    if history:
        gfx.set_pen(gfx.create_pen(20, 20, 30))
        gfx.rectangle(0, 25, WIDTH, 7)

        n = len(history)
        for i in range(min(n, WIDTH)):
            idx = n - WIDTH + i if n > WIDTH else i
            if idx < 0:
                continue
            val = history[idx]
            bar_h = max(1, int(val / 100.0 * 6))
            pen = color_bar(val)
            gfx.set_pen(pen)
            for dy in range(bar_h):
                gfx.pixel(i, 31 - dy)


# ─── Mode 4: CTO Tech Dashboard ──────────────────────────────────────────────

def render_tech():
    """Render scrolling tech/AI/cyber headlines."""
    global tech_scroll, tech_text

    gfx.set_pen(BLACK)
    gfx.clear()

    headlines = data.get("headlines", [])
    header = data.get("header", "CTO BRIEFING")

    # Header
    hue = (time.ticks_ms() / 6000.0) % 1.0
    r, g, b = hsv_to_rgb(hue, 0.9, 0.9)
    gfx.set_pen(gfx.create_pen(r // 3, g // 3, b // 3))
    gfx.rectangle(0, 0, WIDTH, 8)
    gfx.set_pen(gfx.create_pen(r, g, b))
    hw = gfx.measure_text(header, 0.4)
    hx = (WIDTH - hw) // 2
    gfx.text(header, hx, 1, -1, 0.4)

    # Scrolling headlines
    if headlines:
        sep = "  |  "
        parts = []
        for h in headlines:
            text = h.get("text", "") if isinstance(h, dict) else str(h)
            parts.append(text)
        tech_text = sep.join(parts) + sep
    elif not tech_text:
        tech_text = "Waiting for CTO briefing data...  |  "

    # Categorized color per line position
    gfx.set_pen(gfx.create_pen(10, 10, 20))
    gfx.rectangle(0, 9, WIDTH, 23)

    # Scroll the combined text vertically in rows
    color_cycle = [CYAN, GREEN, YELLOW, ORANGE, PINK, PURPLE]
    ci = (time.ticks_ms() // 3000) % len(color_cycle)
    gfx.set_pen(color_cycle[ci])

    tw = gfx.measure_text(tech_text, 0.4)
    # Horizontal scroll across the full height area
    # Line 1 (row 10)
    gfx.text(tech_text, round(-tech_scroll), 10, -1, 0.4)
    # Line 2 offset (row 18)
    gfx.set_pen(color_cycle[(ci + 2) % len(color_cycle)])
    gfx.text(tech_text, round(-tech_scroll + tw // 2), 18, -1, 0.4)
    # Line 3 offset (row 26)
    gfx.set_pen(color_cycle[(ci + 4) % len(color_cycle)])
    gfx.text(tech_text, round(-tech_scroll + tw // 3), 26, -1, 0.4)

    tech_scroll += 0.4
    if tech_scroll > tw:
        tech_scroll = 0


# ─── Serial Communication ────────────────────────────────────────────────────

def read_serial():
    """Read a JSON line from USB serial (non-blocking)."""
    global data
    try:
        if sys.stdin.buffer.any():
            line = sys.stdin.readline().strip()
            if line:
                data = json.loads(line)
                return True
    except Exception:
        pass
    return False


def send_button(button_name):
    """Send a button press event to the Pi 500."""
    try:
        msg = json.dumps({"button": button_name})
        sys.stdout.write(msg + "\n")
    except Exception:
        pass


# ─── Button Handling ──────────────────────────────────────────────────────────

last_press = {}

def check_buttons():
    """Check for button presses with debouncing."""
    global ambient_sub, ambient_timer
    now = time.ticks_ms()

    buttons = {
        "A": CosmicUnicorn.SWITCH_A,
        "B": CosmicUnicorn.SWITCH_B,
        "C": CosmicUnicorn.SWITCH_C,
        "D": CosmicUnicorn.SWITCH_D,
    }

    for name, pin in buttons.items():
        if cu.is_pressed(pin):
            if now - last_press.get(name, 0) > 300:  # 300ms debounce
                last_press[name] = now

                if name == "C" and data.get("cmd") == "ambient":
                    # In ambient mode, C cycles sub-effects
                    ambient_sub = (ambient_sub + 1) % 4
                    ambient_timer = time.ticks_ms() // 1000
                else:
                    send_button(name)

    # Brightness buttons (handled locally)
    if cu.is_pressed(CosmicUnicorn.SWITCH_BRIGHTNESS_UP):
        cu.adjust_brightness(0.02)
    if cu.is_pressed(CosmicUnicorn.SWITCH_BRIGHTNESS_DOWN):
        cu.adjust_brightness(-0.02)

    # Sleep toggle
    if cu.is_pressed(CosmicUnicorn.SWITCH_SLEEP):
        if now - last_press.get("SLEEP", 0) > 500:
            last_press["SLEEP"] = now
            # Toggle display off/on
            if cu.get_brightness() > 0.01:
                cu.set_brightness(0.0)
            else:
                cu.set_brightness(0.5)


# ─── Main Loop ────────────────────────────────────────────────────────────────

def main():
    """Main display loop."""
    print("Cosmic Command Center starting...")

    # Show startup animation
    for i in range(WIDTH):
        hue = i / WIDTH
        r, g, b = hsv_to_rgb(hue, 1.0, 0.8)
        gfx.set_pen(gfx.create_pen(r, g, b))
        gfx.line(i, 0, i, HEIGHT - 1)
        cu.update(gfx)
        time.sleep(0.02)

    # Show "READY" briefly
    gfx.set_pen(BLACK)
    gfx.clear()
    gfx.set_pen(GREEN)
    gfx.text("READY", 2, 12, -1, 0.6)
    cu.update(gfx)
    time.sleep(1)

    print("Entering main loop. Waiting for Pi 500 data...")

    while True:
        # Read incoming data
        read_serial()

        # Check buttons
        check_buttons()

        # Render based on current mode
        cmd = data.get("cmd", "")
        if cmd == "dashboard":
            render_dashboard()
        elif cmd == "ambient":
            render_ambient()
        elif cmd == "system":
            render_system()
        elif cmd == "tech":
            render_tech()
        elif cmd == "off":
            gfx.set_pen(BLACK)
            gfx.clear()
        else:
            # No data yet - show waiting animation
            render_ambient()

        # Push to display
        cu.update(gfx)

        # Frame rate control
        if cmd == "ambient":
            time.sleep(0.03)   # ~33fps for smooth effects
        else:
            time.sleep(0.02)   # 50fps for dashboard


# ─── Entry Point ──────────────────────────────────────────────────────────────

main()
