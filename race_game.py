# -*- coding: utf-8 -*-
"""
RACEY — минималистичная пиксельная аркадная гонка.

Только стандартная библиотека Python 3 (tkinter, random, json, time, os, math).
Запуск: python race_game.py

Управление:
    Стрелки / WASD — руление и газ/тормоз
    Пробел         — ускорение (турбо)
    Esc / P        — пауза / назад
"""

import json
import math
import os
import random
import time
import tkinter as tk

# ------------------------- Константы -------------------------

WIDTH, HEIGHT = 480, 720
FPS = 60
DT = 1.0 / FPS
MAX_STEPS = 5

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "racey_save.json")

COL_BG = "#1a1c2c"      # тёмный фон
COL_PANEL = "#29366f"   # панели/кнопки
COL_TEXT = "#f4f4f4"    # основной текст
COL_ACCENT = "#ffcd75"  # жёлтый акцент
COL_DANGER = "#e43b44"  # красный
COL_GOOD = "#2ce8f5"    # голубой акцент
COL_DIM = "#8b93b0"     # приглушённый текст

MODE_CLASSIC = "classic"
MODE_TIME = "time"
TA_START_TIME = 25.0
TA_PICKUP_BONUS = 3.0
CRASH_TIME_PENALTY = 5.0

ST_LOAD = "loading"
ST_MENU = "menu"
ST_GARAGE = "garage"
ST_TRACKS = "tracks"
ST_SETTINGS = "settings"
ST_GAME = "game"
ST_PAUSE = "pause"
ST_OVER = "over"

KEYMAP = {
    "left": "left", "right": "right", "up": "up", "down": "down",
    "a": "left", "d": "right", "w": "up", "s": "down",
}


# ------------------------- Утилиты -------------------------

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def shade(color, factor):
    """Затемнить hex-цвет (factor < 1) для пиксельных теней."""
    color = color.lstrip("#")
    r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
    return "#%02x%02x%02x" % (int(r * factor), int(g * factor), int(b * factor))


def rects_overlap(ax, ay, aw, ah, bx, by, bw, bh):
    return abs(ax - bx) * 2 < (aw + bw) and abs(ay - by) * 2 < (ah + bh)


# ------------------------- Спрайты машин -------------------------
# Пиксельные силуэты вид сверху, машина «смотрит» вверх.
# Каждый спрайт: (ширина, высота, [(x, y, w, h, ключ), ...]).
# Ключи: B — цвет кузова, D — тень кузова, T — колёса, W — стекло,
#        L — фары/свет, R — задние огни.

SPRITES = {
    "sedan": (12, 18, [
        (3, 1, 6, 16, "B"), (5, 1, 2, 2, "L"), (4, 5, 4, 5, "W"),
        (1, 3, 2, 3, "T"), (9, 3, 2, 3, "T"), (1, 12, 2, 3, "T"), (9, 12, 2, 3, "T"),
        (3, 0, 2, 1, "L"), (7, 0, 2, 1, "L"), (3, 17, 2, 1, "R"), (7, 17, 2, 1, "R"),
    ]),
    "compact": (10, 14, [
        (2, 1, 6, 12, "B"), (3, 4, 4, 4, "W"),
        (0, 3, 2, 3, "T"), (8, 3, 2, 3, "T"), (0, 9, 2, 3, "T"), (8, 9, 2, 3, "T"),
        (2, 0, 2, 1, "L"), (6, 0, 2, 1, "L"), (2, 13, 2, 1, "R"), (6, 13, 2, 1, "R"),
    ]),
    "muscle": (13, 20, [
        (2, 2, 9, 16, "B"), (6, 2, 1, 16, "L"), (4, 6, 5, 4, "W"), (4, 2, 5, 1, "D"),
        (0, 4, 2, 4, "T"), (11, 4, 2, 4, "T"), (0, 13, 2, 4, "T"), (11, 13, 2, 4, "T"),
        (3, 19, 2, 1, "R"), (8, 19, 2, 1, "R"),
    ]),
    "sport": (12, 18, [
        (2, 1, 8, 16, "B"), (4, 5, 4, 6, "W"), (1, 16, 10, 2, "D"), (3, 0, 6, 1, "D"),
        (0, 3, 2, 3, "T"), (10, 3, 2, 3, "T"), (0, 12, 2, 3, "T"), (10, 12, 2, 3, "T"),
        (3, 1, 2, 1, "L"), (7, 1, 2, 1, "L"),
    ]),
    "f1": (14, 20, [
        (6, 1, 2, 18, "B"), (3, 0, 8, 2, "B"), (4, 17, 6, 3, "D"), (5, 6, 4, 4, "W"),
        (2, 3, 3, 4, "T"), (9, 3, 3, 4, "T"), (2, 13, 3, 4, "T"), (9, 13, 3, 4, "T"),
        (6, 2, 2, 1, "L"),
    ]),
    "pickup": (13, 20, [
        (2, 2, 9, 16, "B"), (4, 3, 5, 4, "W"), (3, 9, 7, 7, "D"),
        (0, 4, 2, 4, "T"), (11, 4, 2, 4, "T"), (0, 13, 2, 4, "T"), (11, 13, 2, 4, "T"),
        (2, 2, 2, 1, "L"), (9, 2, 2, 1, "L"),
    ]),
    "van": (13, 18, [
        (1, 1, 11, 16, "B"), (3, 3, 7, 4, "W"), (1, 9, 11, 2, "L"),
        (0, 4, 2, 3, "T"), (11, 4, 2, 3, "T"), (0, 12, 2, 3, "T"), (11, 12, 2, 3, "T"),
        (1, 1, 2, 1, "L"), (10, 1, 2, 1, "L"),
    ]),
    "buggy": (12, 16, [
        (2, 2, 8, 12, "B"), (3, 4, 6, 1, "D"), (4, 6, 4, 3, "D"), (4, 1, 4, 1, "L"),
        (0, 3, 2, 4, "T"), (10, 3, 2, 4, "T"), (0, 11, 2, 4, "T"), (10, 11, 2, 4, "T"),
        (3, 14, 2, 1, "R"), (7, 14, 2, 1, "R"),
    ]),
}


# ------------------------- Машины -------------------------

class Car:
    def __init__(self, cid, name, price, max_speed, accel, handling, color, sprite, scale=3, desc=""):
        self.id = cid
        self.name = name
        self.price = price
        self.max_speed = max_speed
        self.accel = accel
        self.handling = handling
        self.color = color
        self.sprite = sprite
        self.scale = scale
        self.desc = desc

    @property
    def w(self):
        return self.sprite[0] * self.scale

    @property
    def h(self):
        return self.sprite[1] * self.scale


CARS = [
    Car("sedan", "СЕДАН", 0, 320, 115, 210, "#e43b44", SPRITES["sedan"], 3, "Надёжная классика"),
    Car("compact", "КОМПАКТ", 300, 285, 135, 265, "#63c74d", SPRITES["compact"], 3, "Юркий, но тихий"),
    Car("van", "РАФИК", 450, 265, 95, 155, "#b86f50", SPRITES["van"], 3, "Медленный танк"),
    Car("pickup", "ПИКАП", 600, 305, 105, 165, "#5b6ee1", SPRITES["pickup"], 3, "Тяжёлый разгон"),
    Car("muscle", "МУСКЛ", 800, 380, 140, 185, "#feae34", SPRITES["muscle"], 3, "Мощь без тормозов"),
    Car("buggy", "БАГГИ", 1000, 345, 155, 285, "#2ba05a", SPRITES["buggy"], 3, "Цепкий и лёгкий"),
    Car("sport", "СПОРТ", 1200, 420, 170, 240, "#2ce8f5", SPRITES["sport"], 3, "Скорость и контроль"),
    Car("f1", "ФОРМУЛА", 2500, 460, 205, 300, "#f4f4f4", SPRITES["f1"], 3, "Абсолютный болид"),
]
CAR_IDS = [c.id for c in CARS]
CAR_BY_ID = {c.id: c for c in CARS}
TRAFFIC_IDS = ["sedan", "compact", "van", "pickup", "muscle"]
TRAFFIC_COLORS = ["#7d8aa0", "#9a4f5f", "#4e6e8e", "#7a6a56", "#5b6e5b"]


def get_car(cid):
    return CAR_BY_ID.get(cid, CARS[0])


# ------------------------- Трассы -------------------------

class Track:
    def __init__(self, tid, name, desc, stars, road_width, a1, f1, a2, f2,
                 w_amp, w_f, traffic_speed, gap_min, gap_max, grip,
                 base_speed, palette):
        self.id = tid
        self.name = name
        self.desc = desc
        self.stars = stars
        self.road_width = road_width
        self.a1, self.f1, self.a2, self.f2 = a1, f1, a2, f2
        self.w_amp, self.w_f = w_amp, w_f
        self.traffic_speed = traffic_speed
        self.gap_min, self.gap_max = gap_min, gap_max
        self.grip = grip
        self.base_speed = base_speed
        self.palette = palette
        self.cp_dist = 1500
        self.cp_bonus = 6.0

    def center_x(self, d):
        return WIDTH / 2 + self.a1 * math.sin(d * self.f1) + self.a2 * math.sin(d * self.f2 + 1.7)

    def slope_at(self, d):
        return (self.a1 * self.f1 * math.cos(d * self.f1)
                + self.a2 * self.f2 * math.cos(d * self.f2 + 1.7))

    def width_at(self, d):
        return self.road_width + self.w_amp * math.sin(d * self.w_f)


TRACKS = [
    Track("highway", "ШОССЕ", "Широкая и быстрая", 1, 250, 40, 0.002, 20, 0.0057, 10, 0.003,
          240, 320, 520, 1.0, 240, {"g_a": "#3e8948", "g_b": "#2d6e3a", "road": "#4f566b",
                                    "edge": "#f4f4f4", "mark": "#f4f4f4"}),
    Track("city", "ГОРОД", "Плотный трафик", 2, 205, 70, 0.004, 30, 0.011, 8, 0.005,
          140, 180, 320, 0.95, 205, {"g_a": "#414059", "g_b": "#373650", "road": "#3a3a4a",
                                     "edge": "#ffcd75", "mark": "#ffcd75"}),
    Track("canyon", "КАНЬОН", "Узко и извилисто", 4, 160, 90, 0.006, 35, 0.013, 20, 0.004,
          180, 240, 400, 1.0, 195, {"g_a": "#d9a066", "g_b": "#c48d5a", "road": "#6e6050",
                                    "edge": "#f4f4f4", "mark": "#f4f4f4"}),
    Track("night", "НОЧНОЙ СПЛИТ", "Неон и скорость", 3, 195, 80, 0.005, 35, 0.009, 10, 0.006,
          260, 300, 480, 1.0, 230, {"g_a": "#14121f", "g_b": "#1a1730", "road": "#2a273f",
                                    "edge": "#2ce8f5", "mark": "#2ce8f5"}),
    Track("winter", "ЗИМА", "Скользко и медленно", 3, 185, 60, 0.0035, 45, 0.008, 15, 0.004,
          120, 260, 420, 0.5, 180, {"g_a": "#eef5f7", "g_b": "#d7e5ec", "road": "#8b9bb4",
                                    "edge": "#e43b44", "mark": "#f4f4f4"}),
]


# ------------------------- Сохранения -------------------------

class SaveManager:
    """JSON-сохранение, устойчивое к отсутствию или порче файла."""

    def __init__(self, path, n_tracks):
        self.path = path
        self.n_tracks = n_tracks
        self.data = self._load()

    def _default(self):
        return {
            "coins": 0,
            "owned": ["sedan"],
            "selected_car": "sedan",
            "selected_track": 0,
            "selected_mode": MODE_CLASSIC,
            "sensitivity": 1.0,
            "scores": {},
        }

    def _load(self):
        data = self._default()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            return data
        if not isinstance(raw, dict):
            return data
        coins = raw.get("coins", 0)
        data["coins"] = coins if isinstance(coins, int) and coins >= 0 else 0
        owned = raw.get("owned", [])
        if isinstance(owned, list):
            owned = [c for c in owned if isinstance(c, str) and c in CAR_IDS]
        data["owned"] = owned or ["sedan"]
        sel = raw.get("selected_car")
        data["selected_car"] = sel if sel in data["owned"] else data["owned"][0]
        st = raw.get("selected_track", 0)
        data["selected_track"] = st if isinstance(st, int) and 0 <= st < self.n_tracks else 0
        mode = raw.get("selected_mode")
        data["selected_mode"] = mode if mode in (MODE_CLASSIC, MODE_TIME) else MODE_CLASSIC
        sens = raw.get("sensitivity", 1.0)
        try:
            data["sensitivity"] = clamp(float(sens), 0.5, 2.0)
        except (TypeError, ValueError):
            data["sensitivity"] = 1.0
        scores = raw.get("scores", {})
        clean = {}
        if isinstance(scores, dict):
            for key, lst in scores.items():
                if isinstance(key, str) and isinstance(lst, list):
                    rows = [r for r in lst if isinstance(r, dict)
                            and isinstance(r.get("score"), int)]
                    rows.sort(key=lambda r: -r["score"])
                    clean[key] = rows[:5]
        data["scores"] = clean
        return data

    def save(self):
        """Атомарная запись через временный файл; ошибка не ломает игру."""
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    def best(self, key):
        rows = self.data["scores"].get(key)
        return rows[0]["score"] if rows else 0


# ------------------------- Объекты на дороге -------------------------

class TrafficCar:
    """Машина трафика: позиция задаётся мировой дистанцией и полосой."""

    def __init__(self, dist, lane, speed, car_id, color):
        self.car = get_car(car_id)
        self.dist = dist
        self.lane = lane
        self.speed = speed
        self.color = color
        self.x = WIDTH / 2

    @property
    def w(self):
        return self.car.w

    @property
    def h(self):
        return self.car.h


class Pickup:
    """Бонус на дороге: монета или дополнительное время."""

    def __init__(self, kind, dist, x):
        self.kind = kind  # "coin" | "time"
        self.dist = dist
        self.x = x


# ------------------------- Игра -------------------------

class Game:
    """Приложение: состояния, цикл, ввод, вся логика и отрисовка."""

    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=COL_BG,
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.save = SaveManager(SAVE_PATH, len(TRACKS))
        self._now = time.time
        self.state = ST_LOAD
        self.last_time = self._now()
        self.acc = 0.0
        self.load_t = 0.0

        self.keys = set()
        self.buttons = []
        self.shop_index = CAR_IDS.index(self.save.data["selected_car"])
        self.results = None

        # Поля текущего заезда
        self.car = get_car(self.save.data["selected_car"])
        self.track = TRACKS[self.save.data["selected_track"]]
        self.mode = self.save.data["selected_mode"]
        self.px = WIDTH / 2
        self.pvx = 0.0
        self.speed = 0.0
        self.dist = 0.0
        self.base_speed = 200.0
        self.score = 0.0
        self.mult = 1.0
        self.run_coins = 0
        self.time_left = 0.0
        self.next_cp = 0.0
        self.traffic = []
        self.pickups = []
        self.next_traffic_d = 0.0
        self.next_pickup_d = 0.0
        self.invuln = 0.0
        self.shake = 0.0
        self.banner = None
        self.countdown = 0.0

        self.canvas.bind("<Button-1>", self.on_click)
        root.bind("<KeyPress>", self.on_key_press)
        root.bind("<KeyRelease>", self.on_key_release)
        root.bind("<FocusOut>", lambda e: self.keys.clear())

        self._loop()

    def run(self):
        self.root.mainloop()

    # ------------------- Главный цикл -------------------

    def _loop(self):
        now = self._now()
        frame_dt = min(max(now - self.last_time, 0.0), 0.25)
        self.last_time = now

        if self.state == ST_GAME:
            # Фиксированный шаг физики ~60 раз/с, защита от «спирали смерти»
            self.acc += frame_dt
            steps = 0
            while self.acc >= DT and steps < MAX_STEPS:
                self.update_game(DT)
                self.acc -= DT
                steps += 1
            if steps == MAX_STEPS:
                self.acc = 0.0
        elif self.state == ST_LOAD:
            self.load_t += frame_dt
            if self.load_t >= 1.6:
                self.state = ST_MENU

        self.draw()
        self.root.after(int(1000 / FPS), self._loop)

    # ------------------- Ввод -------------------

    def on_key_press(self, event):
        k = event.keysym
        low = k.lower()
        if low in KEYMAP:
            self.keys.add(KEYMAP[low])
            return
        if k == "space":
            self.keys.add("space")
            return
        if k in ("Escape", "p", "P"):
            if self.state == ST_GAME:
                self.state = ST_PAUSE
            elif self.state == ST_PAUSE:
                self.state = ST_GAME
                self.last_time = self._now()
            elif self.state in (ST_GARAGE, ST_TRACKS, ST_SETTINGS, ST_OVER):
                self.state = ST_MENU
            return
        if k == "Return" and self.state == ST_MENU:
            self.start_race()

    def on_key_release(self, event):
        k = event.keysym.lower()
        if k in KEYMAP:
            self.keys.discard(KEYMAP[k])
        if k == "space":
            self.keys.discard("space")

    def on_click(self, event):
        for x, y, w, h, cb in reversed(self.buttons):
            if x <= event.x <= x + w and y <= event.y <= y + h:
                cb()
                return

    def go_menu(self):
        self.state = ST_MENU

    def quit_app(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    # ------------------- Экран загрузки -------------------

    def draw_loading(self):
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
        prog = clamp(self.load_t / 1.6, 0.0, 1.0)
        self.txt(WIDTH / 2, 220, "RACEY", 44, COL_ACCENT)
        self.txt(WIDTH / 2, 270, "ПИКСЕЛЬНЫЕ ГОНКИ", 14, COL_DIM)
        bx, bw = 90, 300
        c.create_rectangle(bx, 380, bx + bw, 400, fill=COL_PANEL, outline=COL_TEXT, width=2)
        c.create_rectangle(bx + 3, 383, bx + 3 + int((bw - 6) * prog), 397,
                           fill=COL_ACCENT, outline="")
        steps = ["ИНИЦИАЛИЗАЦИЯ ДВИЖКА", "РИСОВАНИЕ СПРАЙТОВ", "ГЕНЕРАЦИЯ ТРАСС", "ГОТОВО"]
        idx = min(int(prog * len(steps)), len(steps) - 1)
        self.txt(WIDTH / 2, 430, steps[idx], 12, COL_TEXT)
        car = get_car(self.save.data["selected_car"])
        bob = int(self.load_t * 6) % 2
        self.draw_sprite(WIDTH / 2, 560 + bob * 3, car.sprite, car.scale, car.color)
        self.txt(WIDTH / 2, 640, "ЗАГРУЗКА %d%%" % int(prog * 100), 14, COL_TEXT)

    # ------------------- Главное меню -------------------

    def draw_menu(self):
        self.buttons = []
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
        for i in range(6):
            y = (i * 40 + int(self.last_time * 30)) % (HEIGHT + 40) - 20
            c.create_rectangle(30, y, 38, y + 14, fill=COL_PANEL, outline="")
            c.create_rectangle(WIDTH - 38, y + 20, WIDTH - 30, y + 34, fill=COL_PANEL, outline="")
        self.txt(WIDTH / 2, 100, "RACEY", 44, COL_ACCENT)
        self.txt(WIDTH / 2, 140, "ПИКСЕЛЬНЫЕ ГОНКИ", 13, COL_DIM)
        self.txt(24, 28, "МОНЕТЫ: %d" % self.save.data["coins"], 14, COL_ACCENT, anchor="w")

        car = get_car(self.save.data["selected_car"])
        self.draw_sprite(WIDTH / 2, 250, car.sprite, car.scale, car.color)
        self.txt(WIDTH / 2, 275, car.name, 13, COL_TEXT)

        bx, bw, bh = 130, 220, 44
        self.draw_button(bx, 320, bw, bh, "ИГРАТЬ", self.start_race, accent=True)
        self.draw_button(bx, 372, bw, bh, "ГАРАЖ / МАГАЗИН", self.go_garage)
        self.draw_button(bx, 424, bw, bh, "ВЫБОР ТРАССЫ", self.go_tracks)
        self.draw_button(bx, 476, bw, bh, "НАСТРОЙКИ", self.go_settings)
        self.draw_button(bx, 528, bw, bh, "ВЫХОД", self.quit_app)
        self.txt(WIDTH / 2, 620, "СТРЕЛКИ/WASD — РУЛЬ  ПРОБЕЛ — ТУРБО", 10, COL_DIM)
        self.txt(WIDTH / 2, 640, "ESC/P — ПАУЗА", 10, COL_DIM)
        self.txt(WIDTH / 2, 665,
                 "ТРАССА: %s  РЕЖИМ: %s" % (self.track.name.upper(),
                                            "НА ВРЕМЯ" if self.mode == MODE_TIME else "КЛАССИКА"),
                 10, COL_GOOD)

    def go_garage(self):
        self.shop_index = CAR_IDS.index(self.save.data["selected_car"])
        self.state = ST_GARAGE

    def go_tracks(self):
        self.state = ST_TRACKS

    def go_settings(self):
        self.state = ST_SETTINGS

    # ------------------- Гараж / магазин -------------------

    def draw_garage(self):
        self.buttons = []
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
        self.txt(WIDTH / 2, 30, "ГАРАЖ", 22, COL_ACCENT)
        self.txt(24, 62, "МОНЕТЫ: %d" % self.save.data["coins"], 14, COL_ACCENT, anchor="w")

        owned = self.save.data["owned"]
        cw, ch = 205, 108
        for i, car in enumerate(CARS):
            col = i % 2
            row = i // 2
            x = 20 + col * 225
            y = 82 + row * 116
            selected = (i == self.shop_index)
            has = car.id in owned
            border = COL_ACCENT if selected else (COL_DIM if has else COL_PANEL)
            c.create_rectangle(x, y, x + cw, y + ch, fill=COL_PANEL, outline=border, width=2)
            self.draw_sprite(x + 34, y + 88, car.sprite, 2, car.color)
            self.txt(x + 80, y + 16, car.name, 13,
                     COL_TEXT if has else COL_DIM, anchor="w")
            if has:
                self.txt(x + 80, y + 34, "КУПЛЕНО", 10, COL_GOOD, anchor="w")
            else:
                self.txt(x + 80, y + 34, "%d МОНЕТ" % car.price, 10,
                         COL_ACCENT if self.save.data["coins"] >= car.price else COL_DANGER,
                         anchor="w")
            stats = [("СК", car.max_speed, 500), ("РЗ", car.accel, 220), ("РУ", car.handling, 320)]
            for s, (label, val, cap) in enumerate(stats):
                by = y + 52 + s * 16
                self.txt(x + 8, by + 5, label, 9, COL_DIM, anchor="w")
                c.create_rectangle(x + 38, by, x + 190, by + 9, fill=COL_BG, outline="")
                fill_w = int(152 * clamp(val / cap, 0.05, 1.0))
                c.create_rectangle(x + 38, by, x + 38 + fill_w, by + 9,
                                   fill=car.color, outline="")
            self.buttons.append((x, y, cw, ch, lambda idx=i: self.select_shop_card(idx)))

        car = CARS[self.shop_index]
        if car.id in owned:
            label = "ВЫБРАНО" if self.save.data["selected_car"] == car.id else "ВЫБРАТЬ ЭТУ"
            enabled = self.save.data["selected_car"] != car.id
        else:
            label = "КУПИТЬ ЗА %d" % car.price
            enabled = self.save.data["coins"] >= car.price
        self.draw_button(70, 570, 340, 46, label,
                         self.garage_action if enabled else lambda: None, accent=enabled)
        self.txt(WIDTH / 2, 640, car.desc, 10, COL_DIM)
        self.draw_button(140, 668, 200, 38, "НАЗАД (ESC)", self.go_menu)

    def select_shop_card(self, idx):
        self.shop_index = idx

    def garage_action(self):
        car = CARS[self.shop_index]
        owned = self.save.data["owned"]
        if car.id in owned:
            self.save.data["selected_car"] = car.id
            self.save.save()
        elif self.save.data["coins"] >= car.price:
            self.save.data["coins"] -= car.price
            owned.append(car.id)
            self.save.data["selected_car"] = car.id
            self.save.save()

    # ------------------- Выбор трассы -------------------

    def draw_tracks(self):
        self.buttons = []
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
        self.txt(WIDTH / 2, 30, "ВЫБОР ТРАССЫ", 22, COL_ACCENT)

        mw = 110
        self.draw_button(WIDTH / 2 - mw - 10, 56, mw, 36, "КЛАССИКА",
                         lambda: self.set_mode(MODE_CLASSIC),
                         accent=(self.mode == MODE_CLASSIC))
        self.draw_button(WIDTH / 2 + 10, 56, mw, 36, "НА ВРЕМЯ",
                         lambda: self.set_mode(MODE_TIME),
                         accent=(self.mode == MODE_TIME))
        hint = ("КЛАССИКА: СТОЛКНОВЕНИЕ — КОНЕЦ ЗАЕЗДА" if self.mode == MODE_CLASSIC
                else "СОБИРАЙ ВРЕМЯ И ЧЕКПОИНТЫ, ПОКА ТАЙМЕР НЕ ИСТЁК")
        self.txt(WIDTH / 2, 110, hint, 10, COL_DIM)

        for i, tr in enumerate(TRACKS):
            y = 130 + i * 92
            selected = (i == self.save.data["selected_track"])
            border = COL_ACCENT if selected else COL_PANEL
            c.create_rectangle(20, y, WIDTH - 20, y + 82, fill=COL_PANEL,
                               outline=border, width=2)
            pal = tr.palette
            c.create_rectangle(30, y + 10, 120, y + 72, fill=pal["g_a"], outline="")
            c.create_rectangle(56, y + 10, 94, y + 72, fill=pal["road"], outline="")
            c.create_rectangle(73, y + 10, 77, y + 72, fill=pal["mark"], outline="")
            self.txt(136, y + 18, tr.name.upper(), 15, COL_TEXT, anchor="w")
            self.txt(136, y + 38, tr.desc, 10, COL_DIM, anchor="w")
            stars = "*" * tr.stars + "." * (5 - tr.stars)
            self.txt(136, y + 56, "СЛОЖНОСТЬ %s  ТРАФИК %d" % (stars, tr.traffic_speed),
                     10, COL_DIM, anchor="w")
            best = self.save.best(self.records_key(tr.id))
            self.txt(WIDTH - 32, y + 38, "РЕКОРД: %d" % best, 12,
                     COL_ACCENT if best else COL_DIM, anchor="e")
            self.buttons.append((20, y, WIDTH - 40, 82, lambda idx=i: self.select_track(idx)))

        self.draw_button(90, 606, 300, 46, "ПОЕХАЛИ!", self.start_race, accent=True)
        self.draw_button(140, 668, 200, 38, "НАЗАД (ESC)", self.go_menu)

    def set_mode(self, mode):
        self.mode = mode
        self.save.data["selected_mode"] = mode
        self.save.save()

    def select_track(self, idx):
        self.save.data["selected_track"] = idx
        self.track = TRACKS[idx]
        self.save.save()

    # ------------------- Настройки -------------------

    def draw_settings(self):
        self.buttons = []
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
        self.txt(WIDTH / 2, 120, "НАСТРОЙКИ", 26, COL_ACCENT)
        self.txt(WIDTH / 2, 220, "ЧУВСТВИТЕЛЬНОСТЬ РУЛЯ", 14, COL_TEXT)
        sens = self.save.data["sensitivity"]
        self.txt(WIDTH / 2, 290, "%.2f" % sens, 34, COL_ACCENT)
        self.draw_button(WIDTH / 2 - 180, 340, 120, 50, "МЕНЬШЕ", lambda: self.change_sens(-0.25))
        self.draw_button(WIDTH / 2 + 60, 340, 120, 50, "БОЛЬШЕ", lambda: self.change_sens(0.25))
        c.create_rectangle(WIDTH / 2 - 150, 410,
                           WIDTH / 2 - 150 + int(300 * (sens - 0.5) / 1.5),
                           420, fill=COL_ACCENT, outline="")
        c.create_rectangle(WIDTH / 2 - 150, 410, WIDTH / 2 + 150, 420,
                           outline=COL_DIM, width=2)
        self.txt(WIDTH / 2, 460, "0.5 — ПЛАВНО  /  2.0 — ОСТРО", 10, COL_DIM)
        self.txt(WIDTH / 2, 520, "УПРАВЛЕНИЕ: СТРЕЛКИ/WASD, ПРОБЕЛ — ТУРБО", 10, COL_DIM)
        self.txt(WIDTH / 2, 540, "ПАУЗА: ESC ИЛИ P", 10, COL_DIM)
        self.draw_button(140, 620, 200, 44, "НАЗАД (ESC)", self.go_menu)

    def change_sens(self, delta):
        self.save.data["sensitivity"] = round(
            clamp(self.save.data["sensitivity"] + delta, 0.5, 2.0), 2)
        self.save.save()

    # ------------------- Старт заезда -------------------

    def start_race(self):
        self.car = get_car(self.save.data["selected_car"])
        self.track = TRACKS[self.save.data["selected_track"]]
        self.mode = self.save.data["selected_mode"]
        self.px = WIDTH / 2
        self.pvx = 0.0
        self.speed = self.track.base_speed * 0.5
        self.dist = 0.0
        self.base_speed = self.track.base_speed
        self.score = 0.0
        self.mult = 1.0
        self.run_coins = 0
        self.time_left = TA_START_TIME if self.mode == MODE_TIME else 0.0
        self.next_cp = self.track.cp_dist
        self.traffic = []
        self.pickups = []
        self.next_traffic_d = 320.0
        self.next_pickup_d = 220.0
        self.invuln = 0.0
        self.shake = 0.0
        self.banner = None
        self.countdown = 3.0
        self.acc = 0.0
        self.last_time = self._now()
        self.state = ST_GAME

    # ------------------- Логика заезда -------------------

    def records_key(self, track_id=None):
        return "%s:%s" % (track_id or self.track.id, self.mode)

    def ramp_bonus(self):
        # Постепенный рост сложности в «Классике», мягче в «На время»
        if self.mode == MODE_CLASSIC:
            return min(self.dist * 0.012, 180.0)
        return min(self.dist * 0.008, 120.0)

    def update_game(self, dt):
        if self.countdown > 0:
            self.countdown = max(0.0, self.countdown - dt)
            return

        car, track = self.car, self.track
        now = self._now()
        if self.invuln > 0:
            self.invuln -= dt
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 3.0)
        if self.banner and now > self.banner[1]:
            self.banner = None

        self.base_speed = track.base_speed + self.ramp_bonus()

        # --- Продольная физика: газ/тормоз/выбег, турбо на пробеле ---
        boost = "space" in self.keys
        if "up" in self.keys:
            self.speed += car.accel * (1.5 if boost else 1.0) * dt
        elif "down" in self.keys:
            self.speed -= 340 * dt
        else:
            self.speed += (self.base_speed * 0.85 - self.speed) * 1.2 * dt
        top = car.max_speed * (1.2 if boost else 1.0)
        self.speed = clamp(self.speed, 0.0, top)
        self.dist += self.speed * dt

        # --- Боковая физика: руль (с учётом чувствительности) + снос в поворотах ---
        steer = (1 if "right" in self.keys else 0) - (1 if "left" in self.keys else 0)
        sr = self.speed / max(car.max_speed, 1)
        target_vx = (steer * car.handling * self.save.data["sensitivity"]
                     * (0.45 + 0.55 * min(sr, 1.2)))
        self.pvx += (target_vx - self.pvx) * min(1.0, track.grip * 6.0 * dt)
        slope = track.slope_at(self.dist)
        self.px += self.pvx * dt + slope * self.speed * dt * 0.55
        self.px = clamp(self.px, car.w / 2, WIDTH - car.w / 2)

        # --- Дорога и обочина ---
        center = track.center_x(self.dist)
        half_road = track.width_at(self.dist) / 2
        offroad = abs(self.px - center) > half_road - car.w * 0.3
        if offroad:
            self.speed = max(0.0, min(self.speed, self.base_speed * 0.55) - 120 * dt)
            self.mult = 1.0
            self.shake = max(self.shake, 0.35)
        else:
            self.mult = min(5.0, self.mult + 0.25 * dt)

        # --- Спавн трафика и бонусов ahead of player ---
        ts_scale = 1.0 + self.ramp_bonus() / 300.0
        while self.next_traffic_d < self.dist + HEIGHT + 80:
            self.spawn_traffic(self.next_traffic_d)
            self.next_traffic_d += random.uniform(track.gap_min, track.gap_max)
        while self.next_pickup_d < self.dist + HEIGHT + 80:
            self.spawn_pickup(self.next_pickup_d)
            self.next_pickup_d += random.uniform(160, 420)

        # --- Движение трафика ---
        alive = []
        for t in self.traffic:
            t.dist += t.speed * ts_scale * dt
            target = (track.center_x(t.dist)
                      + t.lane * max(20.0, track.width_at(t.dist) / 2 - t.w / 2 - 8))
            t.x += clamp(target - t.x, -70 * dt, 70 * dt)
            cy = HEIGHT - (t.dist - self.dist)
            if -140 < cy < HEIGHT + 90:
                alive.append(t)
        self.traffic = alive

        # --- Сбор бонусов ---
        car_cy = HEIGHT - 130
        left = []
        for p in self.pickups:
            py = HEIGHT - (p.dist - self.dist)
            if py > HEIGHT + 60:
                continue
            if abs(p.x - self.px) < car.w / 2 + 10 and abs(py - car_cy) < car.h / 2 + 10:
                if p.kind == "coin":
                    self.run_coins += 1
                    self.score += 25
                    self.banner = ("+1 МОНЕТА", now + 0.8)
                else:
                    self.time_left = min(99.0, self.time_left + TA_PICKUP_BONUS)
                    self.banner = ("+%d СЕК" % int(TA_PICKUP_BONUS), now + 0.8)
            else:
                left.append(p)
        self.pickups = left

        # --- Столкновения с трафиком ---
        if self.invuln <= 0:
            for t in list(self.traffic):
                cy = HEIGHT - (t.dist - self.dist)
                if rects_overlap(self.px, car_cy, car.w * 0.8, car.h * 0.8,
                                 t.x, cy, t.w * 0.8, t.h * 0.8):
                    if self.mode == MODE_CLASSIC:
                        self.finish("crash")
                        return
                    # В «На время» авария не завершает заезд, а отнимает время
                    self.time_left -= CRASH_TIME_PENALTY
                    self.score = max(0.0, self.score - 100)
                    self.invuln = 2.0
                    self.shake = 1.0
                    self.banner = ("-%d СЕК!" % int(CRASH_TIME_PENALTY), now + 1.0)
                    self.traffic.remove(t)
                    break

        # --- Счёт растёт от скорости и множителя за чистую езду ---
        self.score += self.speed * dt * 0.05 * self.mult

        # --- Режим «на время»: таймер и чекпоинты ---
        if self.mode == MODE_TIME:
            self.time_left -= dt
            if self.dist >= self.next_cp:
                self.time_left = min(99.0, self.time_left + track.cp_bonus)
                self.next_cp += track.cp_dist
                self.banner = ("ЧЕКПОИНТ +%d СЕК" % int(track.cp_bonus), now + 1.2)
            if self.time_left <= 0:
                self.time_left = 0.0
                self.finish("time")
                return

    def spawn_traffic(self, d):
        track = self.track
        lane = random.uniform(-0.75, 0.75)
        for _ in range(4):
            conflict = any(abs(t.dist - d) < 150 and abs(t.lane - lane) < 0.35
                           for t in self.traffic)
            if not conflict:
                break
            lane = random.uniform(-0.75, 0.75)
        speed = track.traffic_speed * random.uniform(0.85, 1.2)
        car_id = random.choice(TRAFFIC_IDS)
        color = random.choice(TRAFFIC_COLORS)
        t = TrafficCar(d, lane, speed, car_id, color)
        t.x = track.center_x(d) + lane * (track.width_at(d) / 2 - t.w / 2 - 8)
        self.traffic.append(t)

    def spawn_pickup(self, d):
        track = self.track
        kind = "time" if (self.mode == MODE_TIME and random.random() < 0.45) else "coin"
        x = track.center_x(d) + random.uniform(-0.8, 0.8) * (track.width_at(d) / 2 - 30)
        self.pickups.append(Pickup(kind, d, x))

    def finish(self, reason):
        """Итоги заезда: монеты, рекорды, сохранение, экран Game Over."""
        dist_m = int(self.dist / 10)
        score = int(self.score)
        earned = self.run_coins + score // 40 + dist_m // 10
        key = self.records_key()
        rows = self.save.data["scores"].setdefault(key, [])
        prev_best = rows[0]["score"] if rows else 0
        new_record = score > prev_best
        rows.append({"score": score, "dist": dist_m, "car": self.car.id, "mode": self.mode})
        rows.sort(key=lambda r: -r["score"])
        del rows[5:]
        self.save.data["coins"] += earned
        self.save.save()
        self.results = {
            "reason": reason,
            "score": score,
            "dist_m": dist_m,
            "run_coins": self.run_coins,
            "score_coins": score // 40,
            "dist_coins": dist_m // 10,
            "earned": earned,
            "new_record": new_record,
            "best": rows[0]["score"],
        }
        self.state = ST_OVER

    # ------------------- Рендер заезда -------------------

    def draw_game(self):
        c = self.canvas
        c.delete("all")
        track = self.track
        sx = sy_sh = 0
        if self.shake > 0:
            sx = random.randint(-3, 3)
            sy_sh = random.randint(-3, 3)
        pal = track.palette
        c.create_rectangle(0, 0, WIDTH, HEIGHT, fill=pal["g_a"], outline="")

        # Дорога рисуется полосами по экрану: мир «прокручивается» под игроком
        band = 16
        for by in range(-band, HEIGHT + band, band):
            y = by + sy_sh
            d = self.dist + (HEIGHT - y)
            stripe = int(d // 32) % 2 == 0
            c.create_rectangle(0, y, WIDTH, y + band,
                               fill=pal["g_a"] if stripe else pal["g_b"], outline="")
            cx = track.center_x(d)
            w = track.width_at(d)
            c.create_rectangle(int(cx - w / 2), y, int(cx + w / 2), y + band,
                               fill=pal["road"], outline="")
            c.create_rectangle(int(cx - w / 2), y, int(cx - w / 2) + 4, y + band,
                               fill=pal["edge"], outline="")
            c.create_rectangle(int(cx + w / 2) - 4, y, int(cx + w / 2), y + band,
                               fill=pal["edge"], outline="")
            if int(d // 48) % 2 == 0:
                c.create_rectangle(int(cx) - 3, y, int(cx) + 3, y + band,
                                   fill=pal["mark"], outline="")
                if w > 220:
                    for off in (-w / 4, w / 4):
                        c.create_rectangle(int(cx + off) - 2, y, int(cx + off) + 2, y + band,
                                           fill=pal["mark"], outline="")

        # Линия чекпоинта в режиме «на время»
        if self.mode == MODE_TIME:
            gy = HEIGHT - (self.next_cp - self.dist)
            if -10 < gy < HEIGHT + 10:
                cxg = track.center_x(self.next_cp)
                wg = track.width_at(self.next_cp)
                c.create_rectangle(int(cxg - wg / 2), int(gy) - 3,
                                   int(cxg + wg / 2), int(gy) + 3,
                                   fill=COL_GOOD, outline="")

        for p in self.pickups:
            py = HEIGHT - (p.dist - self.dist) + sy_sh
            if -30 < py < HEIGHT + 30:
                if p.kind == "coin":
                    c.create_rectangle(int(p.x) - 8, int(py) - 8, int(p.x) + 8, int(py) + 8,
                                       fill=COL_ACCENT, outline="#a8752a", width=2)
                    c.create_rectangle(int(p.x) - 3, int(py) - 3, int(p.x) + 3, int(py) + 3,
                                       fill="#fff3c4", outline="")
                else:
                    c.create_rectangle(int(p.x) - 9, int(py) - 9, int(p.x) + 9, int(py) + 9,
                                       fill=COL_GOOD, outline=COL_TEXT, width=2)
                    c.create_rectangle(int(p.x) - 2, int(py) - 6, int(p.x) + 2, int(py) + 6,
                                       fill=COL_TEXT, outline="")
                    c.create_rectangle(int(p.x) - 6, int(py) - 2, int(p.x) + 6, int(py) + 2,
                                       fill=COL_TEXT, outline="")

        for t in self.traffic:
            cy = HEIGHT - (t.dist - self.dist) + sy_sh
            if -80 < cy < HEIGHT + 80:
                self.draw_sprite(t.x + sx, cy + t.h / 2, t.car.sprite, t.car.scale, t.color)

        car_cy = HEIGHT - 130 + sy_sh
        blink = self.invuln > 0 and int(self._now() * 10) % 2 == 0
        if not blink:
            self.draw_sprite(self.px + sx, car_cy + self.car.h / 2,
                             self.car.sprite, self.car.scale, self.car.color)

        self.draw_hud()

        if self.countdown > 0:
            self.dim("gray50")
            n = min(3, int(self.countdown) + 1)
            self.txt(WIDTH / 2, HEIGHT / 2 - 40, str(n), 60, COL_ACCENT)
            self.txt(WIDTH / 2, HEIGHT / 2 + 40, "ПРИГОТОВЬТЕСЬ!", 16, COL_TEXT)

        if self.banner:
            self.txt(WIDTH / 2, 170, self.banner[0], 18, COL_ACCENT)

        if self.state == ST_PAUSE:
            self.draw_pause()
        elif self.state == ST_OVER:
            self.draw_over()

    def draw_hud(self):
        c = self.canvas
        c.create_rectangle(0, 0, WIDTH, 66, fill="#12131f", outline="", stipple="gray50")
        self.txt(12, 18, "ОЧКИ %d" % int(self.score), 16, COL_TEXT, anchor="w")
        self.txt(12, 40, "x%.1f  МОНЕТЫ +%d" % (self.mult, self.run_coins), 11,
                 COL_ACCENT, anchor="w")
        self.txt(WIDTH - 12, 18, "%d КМ/Ч" % int(self.speed * 0.36), 16, COL_TEXT, anchor="e")
        best = self.save.best(self.records_key())
        self.txt(WIDTH - 12, 40, "РЕКОРД %d" % best, 11, COL_DIM, anchor="e")
        if self.mode == MODE_TIME:
            danger = self.time_left < 10
            self.txt(WIDTH / 2, 24, "%.1f" % max(self.time_left, 0.0), 24,
                     COL_DANGER if danger else COL_GOOD)
            cp_left = max(0, int(self.next_cp - self.dist))
            self.txt(WIDTH / 2, 50, "ЧЕКПОИНТ ЧЕРЕЗ %d М" % (cp_left // 10), 10,
                     COL_DANGER if danger else COL_DIM)
        else:
            self.txt(WIDTH / 2, 24, "%d М" % int(self.dist / 10), 20, COL_TEXT)
            self.txt(WIDTH / 2, 50, "ТРАССА: %s" % self.track.name.upper(), 10, COL_DIM)
        self.txt(WIDTH / 2, HEIGHT - 16, "ESC/P — ПАУЗА", 9, COL_DIM)

    def draw_pause(self):
        self.buttons = []
        self.dim("gray75")
        self.txt(WIDTH / 2, 250, "ПАУЗА", 34, COL_ACCENT)
        self.draw_button(140, 320, 200, 46, "ПРОДОЛЖИТЬ", self.resume_game, accent=True)
        self.draw_button(140, 380, 200, 46, "В МЕНЮ", self.go_menu)

    def resume_game(self):
        self.state = ST_GAME
        self.last_time = self._now()
        self.acc = 0.0

    def draw_over(self):
        self.buttons = []
        r = self.results
        self.dim("gray75")
        title = "ВРЕМЯ ВЫШЛО" if r["reason"] == "time" else "АВАРИЯ!"
        self.txt(WIDTH / 2, 130, title, 34, COL_DANGER)
        if r["new_record"]:
            self.txt(WIDTH / 2, 175, "НОВЫЙ РЕКОРД!", 18, COL_ACCENT)
        self.txt(WIDTH / 2, 225, "ОЧКИ: %d" % r["score"], 22, COL_TEXT)
        self.txt(WIDTH / 2, 260, "ДИСТАНЦИЯ: %d М" % r["dist_m"], 16, COL_TEXT)
        self.txt(WIDTH / 2, 300,
                 "МОНЕТЫ: %d (БОНУСЫ %d + ОЧКИ %d + ПУТЬ %d)"
                 % (r["earned"], r["run_coins"], r["score_coins"], r["dist_coins"]),
                 12, COL_ACCENT)
        self.txt(WIDTH / 2, 330, "РЕКОРД ТРАССЫ: %d" % r["best"], 13, COL_DIM)
        top = self.save.data["scores"].get(self.records_key(), [])[:5]
        self.txt(WIDTH / 2, 368, "ЛУЧШИЕ ЗАЕЗДЫ:", 12, COL_TEXT)
        for i, row in enumerate(top):
            self.txt(WIDTH / 2, 392 + i * 20,
                     "%d. %d  %d М  %s" % (i + 1, row["score"], row.get("dist", 0),
                                           get_car(row.get("car", "sedan")).name),
                     11, COL_DIM)
        self.draw_button(90, 540, 300, 48, "ЕЩЁ РАЗ", self.start_race, accent=True)
        self.draw_button(90, 604, 300, 48, "В МЕНЮ", self.go_menu)

    # ------------------- Общие элементы UI -------------------

    def draw(self):
        if self.state in (ST_GAME, ST_PAUSE, ST_OVER):
            self.draw_game()
        elif self.state == ST_LOAD:
            self.draw_loading()
        elif self.state == ST_MENU:
            self.draw_menu()
        elif self.state == ST_GARAGE:
            self.draw_garage()
        elif self.state == ST_TRACKS:
            self.draw_tracks()
        elif self.state == ST_SETTINGS:
            self.draw_settings()

    def draw_button(self, x, y, w, h, label, cb, accent=False):
        self.buttons.append((x, y, w, h, cb))
        c = self.canvas
        fill = COL_ACCENT if accent else COL_PANEL
        fg = COL_BG if accent else COL_ACCENT
        c.create_rectangle(x + 3, y + 3, x + w + 3, y + h + 3, fill="#12131f", outline="")
        c.create_rectangle(x, y, x + w, y + h, fill=fill, outline=fg, width=2)
        self.txt(x + w / 2, y + h / 2, label, 15, fg)

    def draw_sprite(self, cx, bottom_y, sprite, scale, body):
        """Пиксельный силуэт машины из прямоугольников, без картинок."""
        w_units, h_units, rects = sprite
        px = cx - w_units * scale / 2
        py = bottom_y - h_units * scale
        colors = {"B": body, "D": shade(body, 0.6), "T": "#20223a",
                  "W": COL_BG, "L": "#f7f7ff", "R": COL_DANGER}
        for (x, y, rw, rh, key) in rects:
            self.canvas.create_rectangle(int(px + x * scale), int(py + y * scale),
                                         int(px + (x + rw) * scale),
                                         int(py + (y + rh) * scale),
                                         fill=colors[key], outline="")

    def dim(self, stipple):
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#0d0e1a",
                                     outline="", stipple=stipple)

    def txt(self, x, y, s, size=14, color=COL_TEXT, bold=True, anchor="center"):
        self.canvas.create_text(x, y, text=s, fill=color, anchor=anchor,
                                font=("Courier", size, "bold" if bold else "normal"))


# ------------------------- Точка входа -------------------------

def main():
    root = tk.Tk()
    root.title("RACEY")
    root.geometry("%dx%d" % (WIDTH, HEIGHT))
    root.resizable(False, False)
    app = Game(root)
    app.run()


if __name__ == "__main__":
    main()
