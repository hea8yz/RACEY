"""Каталог трасс: извилистые шоссе и круговые кольца с погодой."""

import math

from game.constants import WIDTH

# Синусоиды задают форму дороги; у круговых трасс частоты кратны 2*pi/lap_len,
# поэтому трасса замыкается и круги считаются по дистанции.


class Track:
    def __init__(self, tid, name, desc, stars, laps, lap_len, road_width,
                 a1, f1, a2, f2, w_amp, w_f, traffic_speed, gap_min, gap_max,
                 grip, base_speed, palette, weathers, deco, obstacles=False):
        self.id = tid
        self.name = name
        self.desc = desc
        self.stars = stars
        self.laps = laps                # None — открытая трасса
        self.lap_len = lap_len or 3600.0
        self.road_width = road_width
        self.a1, self.f1, self.a2, self.f2 = a1, f1, a2, f2
        self.w_amp, self.w_f = w_amp, w_f
        self.traffic_speed = traffic_speed
        self.gap_min, self.gap_max = gap_min, gap_max
        self.grip = grip
        self.base_speed = base_speed
        self.palette = palette
        self.weathers = weathers
        self.deco = deco
        self.obstacles = obstacles

    def center_x(self, d):
        return (WIDTH / 2 + self.a1 * math.sin(d * self.f1)
                + self.a2 * math.sin(d * self.f2 + 1.7))

    def slope_at(self, d):
        return (self.a1 * self.f1 * math.cos(d * self.f1)
                + self.a2 * self.f2 * math.cos(d * self.f2 + 1.7))

    def width_at(self, d):
        return self.road_width + self.w_amp * math.sin(d * self.w_f)


def _circuit_freq(lap_len, loops):
    return 2.0 * math.pi * loops / lap_len


TRACKS = [
    Track("highway", "ШОССЕ", "Широкая и быстрая", 1, None, 0, 250,
          40, 0.002, 20, 0.0057, 10, 0.003, 240, 340, 560, 1.0, 240,
          {"g_a": "#3e8948", "g_b": "#2d6e3a", "road": "#4f566b",
           "edge": "#f4f4f4", "mark": "#f4f4f4"},
          ["clear", "rain", "fog"], "tree"),
    Track("city", "ГОРОД", "Плотный трафик", 2, None, 0, 205,
          70, 0.004, 30, 0.011, 8, 0.005, 140, 190, 340, 0.95, 205,
          {"g_a": "#414059", "g_b": "#373650", "road": "#3a3a4a",
           "edge": "#ffcd75", "mark": "#ffcd75"},
          ["clear", "night", "rain"], "building", obstacles=True),
    Track("canyon", "КАНЬОН", "Узко и извилисто", 4, None, 0, 160,
          90, 0.006, 35, 0.013, 20, 0.004, 180, 260, 420, 1.0, 195,
          {"g_a": "#d9a066", "g_b": "#c48d5a", "road": "#6e6050",
           "edge": "#f4f4f4", "mark": "#f4f4f4"},
          ["clear", "fog"], "rock", obstacles=True),
    Track("night", "НОЧНОЙ СПЛИТ", "Неон и скорость", 3, None, 0, 195,
          80, 0.005, 35, 0.009, 10, 0.006, 260, 320, 500, 1.0, 230,
          {"g_a": "#14121f", "g_b": "#1a1730", "road": "#2a273f",
           "edge": "#2ce8f5", "mark": "#2ce8f5"},
          ["night"], "lamp"),
    Track("forest", "ЛЕСНАЯ ТРОПА", "Дождь и серпантин", 3, None, 0, 185,
          75, 0.0045, 30, 0.010, 12, 0.005, 170, 240, 400, 0.9, 200,
          {"g_a": "#2d6e3a", "g_b": "#255e31", "road": "#56606e",
           "edge": "#f4f4f4", "mark": "#f4f4f4"},
          ["rain", "fog", "clear"], "pine"),
    Track("desert", "ПУСТЫННОЕ ШОССЕ", "Жара и миражи", 2, None, 0, 230,
          50, 0.003, 25, 0.008, 14, 0.003, 220, 300, 480, 1.0, 225,
          {"g_a": "#e0b070", "g_b": "#d0a060", "road": "#7a6a56",
           "edge": "#f4f4f4", "mark": "#f4f4f4"},
          ["clear", "fog"], "cactus", obstacles=True),
    # ------- Круговые трассы (режим «Гонка») -------
    Track("stadium", "КОЛЬЦО «СТАДИОН»", "Быстрое и широкое", 2, 3, 3400, 240,
          50, _circuit_freq(3400, 1), 22, _circuit_freq(3400, 3), 8, 0.004,
          230, 380, 600, 1.0, 235,
          {"g_a": "#3e8948", "g_b": "#357a40", "road": "#4f566b",
           "edge": "#e43b44", "mark": "#f4f4f4"},
          ["clear", "rain"], "tree"),
    Track("cityring", "ГОРОДСКОЙ КОНТУР", "Ночь, неон, стены", 3, 3, 3200, 200,
          60, _circuit_freq(3200, 1), 28, _circuit_freq(3200, 4), 6, 0.005,
          180, 300, 460, 0.95, 215,
          {"g_a": "#14121f", "g_b": "#1a1730", "road": "#2a273f",
           "edge": "#2ce8f5", "mark": "#2ce8f5"},
          ["night"], "building", obstacles=True),
    Track("snowring", "ЗАСНЕЖЕННОЕ КОЛЬЦО", "Скользкий лёд", 4, 3, 3000, 190,
          55, _circuit_freq(3000, 1), 26, _circuit_freq(3000, 3), 14, 0.004,
          130, 320, 520, 0.85, 190,
          {"g_a": "#d7e5ec", "g_b": "#c4d6e0", "road": "#8b9bb4",
           "edge": "#e43b44", "mark": "#f4f4f4"},
          ["snow"], "snowman"),
    Track("rainring", "ДОЖДЬ-ЦИРКУИТ", "Аквапланирование", 3, 3, 3600, 210,
          65, _circuit_freq(3600, 1), 30, _circuit_freq(3600, 4), 10, 0.005,
          190, 340, 540, 0.9, 220,
          {"g_a": "#2d6e3a", "g_b": "#255e31", "road": "#4a5464",
           "edge": "#ffcd75", "mark": "#f4f4f4"},
          ["rain", "fog"], "pine"),
]

CIRCUITS = [t for t in TRACKS if t.laps]
