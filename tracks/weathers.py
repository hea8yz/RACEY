"""Погодные условия: влияние на физику и визуальные эффекты."""

import math
import random

from game.localize import t
from game.utils import shade, lighten


# id: (множитель сцепления)
WEATHERS = {
    "clear": ("w_clear", 1.00),
    "rain": ("w_rain", 0.70),
    "snow": ("w_snow", 0.45),
    "night": ("w_night", 0.95),
    "fog": ("w_fog", 0.85),
}


def weather_name(wid):
    return t(WEATHERS.get(wid, WEATHERS["clear"])[0])


def weather_grip(wid):
    return WEATHERS.get(wid, WEATHERS["clear"])[1]


def adjust_palette(pal, wid):
    """Палитра трассы, скорректированная под погоду."""
    if wid == "night":
        return {k: shade(v, 0.45) for k, v in pal.items()}
    if wid == "rain":
        return {k: shade(v, 0.85) for k, v in pal.items()}
    if wid == "snow":
        out = dict(pal)
        out["g_a"] = lighten(pal["g_a"], 1.25)
        out["g_b"] = lighten(pal["g_b"], 1.25)
        return out
    if wid == "fog":
        return {k: shade(v, 0.92) for k, v in pal.items()}
    return pal


class WeatherFX:
    """Частицы и оверлеи погоды. Обновляется фиксированным шагом, рисуется поверх мира."""

    def __init__(self, wid):
        self.wid = wid
        self.t = 0.0
        self.drops = []  # [x, y, vx, vy]
        if wid == "rain":
            for _ in range(90):
                self.drops.append([random.uniform(0, 480), random.uniform(0, 720),
                                   -60, random.uniform(520, 640)])
        elif wid == "snow":
            for _ in range(60):
                self.drops.append([random.uniform(0, 480), random.uniform(0, 720),
                                   0, random.uniform(40, 90)])

    def update(self, dt):
        self.t += dt
        if not self.drops:
            return
        for d in self.drops:
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            if self.wid == "snow":
                d[0] += math.sin(self.t * 2.0 + d[1] * 0.05) * 18 * dt
            if d[1] > 730:
                d[1] = -10
                d[0] = random.uniform(0, 480)
            if d[0] < -10:
                d[0] = 490
            elif d[0] > 490:
                d[0] = -10

    def draw_under(self, cv, player_x, player_y):
        """Нижний слой погоды: тонирующие оверлеи и свет фар. Рисуется ДО
        машин, затемнение не глушит спрайты игрока и трафика."""
        w = self.wid
        if w == "rain":
            cv.create_rectangle(0, 0, 480, 720, fill="#0d1a2e", outline="", stipple="gray12")
        elif w == "snow":
            cv.create_rectangle(0, 0, 480, 720, fill="#e8f2f8", outline="", stipple="gray12")
        elif w == "fog":
            cv.create_rectangle(0, 0, 480, 720, fill="#c8d4e0", outline="", stipple="gray12")
        elif w == "night":
            cv.create_rectangle(0, 0, 480, 720, fill="#0d0e1a", outline="", stipple="gray75")
            # Конус фар игрока — под машинами, свет лежит на дороге
            px, py = int(player_x), int(player_y)
            cv.create_polygon(px - 26, py - 10, px + 26, py - 10,
                              px + 150, py - 400, px - 150, py - 400,
                              fill="#ffe9a8", outline="", stipple="gray50")

    def draw(self, cv, player_x, player_y):
        """Передний слой погоды: капли, снежинки, полосы тумана."""
        w = self.wid
        if w == "rain":
            for d in self.drops:
                x, y = int(d[0]), int(d[1])
                cv.create_rectangle(x, y, x + 1, y + 9, fill="#7da9d8", outline="")
        elif w == "snow":
            for d in self.drops:
                x, y = int(d[0]), int(d[1])
                cv.create_rectangle(x, y, x + 2, y + 2, fill="#f4f4f4", outline="")
        elif w == "fog":
            for i in range(5):
                y = int((self.t * 12 + i * 160) % 860) - 80
                cv.create_rectangle(0, y, 480, y + 56, fill="#c8d4e0",
                                    outline="", stipple="gray25")
