"""
Общие константы игры RACEY v2.0.
"""

VERSION = "2.0"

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
MODE_KEYS = {MODE_CLASSIC: "mode_classic", MODE_TIME: "mode_time", MODE_RACE: "mode_race"}

TA_START_TIME = 30.0
TA_PICKUP_BONUS = 2.0
TA_LAP_BONUS = 6.0

HEALTH_MAX = 100.0
DAMAGE_TRAFFIC = 12.0
DAMAGE_OBSTACLE = 6.0
INVULN_TIME = 1.2

RACE_LAPS = 3
RACE_REWARDS = {1: 250, 2: 170, 3: 120, 4: 90, 5: 65, 6: 45}

# --- Классы машин ---
CLASSES = ("hatch", "sedan", "sport", "muscle", "super", "offroad")
CLASS_KEYS = {"hatch": "cls_hatch", "sedan": "cls_sedan", "sport": "cls_sport",
              "muscle": "cls_muscle", "super": "cls_super", "offroad": "cls_offroad"}

# --- NOS (закись азота) ---
NOS_MAX = 100.0
NOS_DRAIN = 40.0          # расход в секунду при использовании
NOS_REGEN = 6.0           # пассивный набор за чистую езду по дороге
NOS_LAP = 25.0            # бонус за круг
NOS_CHECKPOINT = 10.0     # бонус за чекпоинт
NOS_PICKUP = 12.0         # бонус за монетку
NOS_SPEED = 1.28          # множитель целевой скорости
NOS_ACCEL = 1.5           # множитель разгона
NOS_MIN_FILL = 12.0       # минимальный запас для активации

# --- Поломки и пит-стоп ---
BREAK_SPEED_HIT = 240.0   # только удар на скорости выше порога может сломать машину
BREAK_CHANCE = 0.45
PIT_MIN = 2.0             # секунд на лёгкий ремонт
PIT_MAX = 5.0             # верхняя граница ремонта (тяжёлое повреждение)
PIT_ZONE = 110.0          # длина пит-зоны до стартовой линии

# --- Прокачка ---
TUNE_LEVELS = 3
TUNE_COST = {1: (400, 1), 2: (900, 2), 3: (1600, 3)}   # (монеты, шаблоны)
TUNE_BONUS = {"engine": 0.07, "accel": 0.07, "brake": 0.08,
              "grip": 0.05, "handling": 0.07}

ST_LOAD = "loading"
ST_MENU = "menu"
ST_GARAGE = "garage"
ST_TRACKS = "tracks"
ST_SETTINGS = "settings"
ST_KEYS = "keys"
ST_STORY = "story"
ST_CUT = "cut"
ST_DIALOG = "dialog"
ST_GAME = "game"
ST_PAUSE = "pause"
ST_TUNE = "tune"
ST_OVER = "over"

LOAD_TIME = 2.0


def font(size, bold=True):
    return ("Courier", size, "bold" if bold else "normal")
