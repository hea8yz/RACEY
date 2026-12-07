"""Общие константы игры RACEY."""

VERSION = "1.0"

WIDTH, HEIGHT = 480, 720
FPS = 60
DT = 1.0 / FPS
MAX_STEPS = 5

# Ограниченная пиксельная палитра
COL_BG = "#1a1c2c"
COL_PANEL = "#29366f"
COL_PANEL_D = "#20284f"
COL_TEXT = "#f4f4f4"
COL_ACCENT = "#ffcd75"
COL_DANGER = "#e43b44"
COL_GOOD = "#2ce8f5"
COL_DIM = "#8b93b0"
COL_SHADOW = "#12131f"

MODE_CLASSIC = "classic"
MODE_TIME = "time"
MODE_RACE = "race"
MODES = (MODE_CLASSIC, MODE_TIME, MODE_RACE)
MODE_NAMES = {MODE_CLASSIC: "КЛАССИКА", MODE_TIME: "НА ВРЕМЯ", MODE_RACE: "ГОНКА"}

TA_START_TIME = 30.0
TA_PICKUP_BONUS = 3.0
TA_LAP_BONUS = 8.0

HEALTH_MAX = 100.0
DAMAGE_TRAFFIC = 12.0
DAMAGE_OBSTACLE = 6.0
INVULN_TIME = 1.2

RACE_LAPS = 3
RACE_REWARDS = {1: 150, 2: 100, 3: 70, 4: 50, 5: 35, 6: 25}

ST_LOAD = "loading"
ST_MENU = "menu"
ST_GARAGE = "garage"
ST_TRACKS = "tracks"
ST_SETTINGS = "settings"
ST_GAME = "game"
ST_PAUSE = "pause"
ST_OVER = "over"

LOAD_TIME = 2.0

KEYMAP = {
    "left": "left", "right": "right", "up": "up", "down": "down",
    "a": "left", "d": "right", "w": "up", "s": "down",
}


def font(size, bold=True):
    return ("Courier", size, "bold" if bold else "normal")
