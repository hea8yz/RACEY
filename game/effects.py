"""Частицы, следы шин и вспомогательные эффекты.

Частицы — простые словари, чтобы не плодить объекты: {"x","y","vx","vy",
"life","max","color","size","grav"}. Списки ограничены по длине — это узкое
место производительности tkinter-канваса.
"""

import math
import random

from game.constants import HEIGHT

MAX_PARTICLES = 140
MAX_SKIDS = 60


def _spawn(g, x, y, vx, vy, life, color, size, grav=0.0):
    if len(g.particles) >= MAX_PARTICLES:
        g.particles.pop(0)
    g.particles.append({"x": x, "y": y, "vx": vx, "vy": vy,
                        "life": life, "max": life, "color": color,
                        "size": size, "grav": grav})


def spawn_dust(g, x, y, color="#b9a06b"):
    _spawn(g, x + random.uniform(-8, 8), y,
           random.uniform(-40, 40), random.uniform(30, 90),
           random.uniform(0.3, 0.6), color, random.randint(2, 4))


def spawn_sparks(g, x, y, n=14, color="#ffcd75"):
    for _ in range(n):
        ang = random.uniform(0, 6.28)
        sp = random.uniform(60, 220)
        _spawn(g, x, y, math.cos(ang) * sp, math.sin(ang) * sp - 60,
               random.uniform(0.25, 0.55), color if random.random() < 0.7 else "#f4f4f4",
               random.randint(1, 3), grav=340)


def spawn_sparkle(g, x, y, color="#ffe9a8"):
    _spawn(g, x + random.uniform(-30, 30), y + random.uniform(-40, 40),
           random.uniform(-20, 20), random.uniform(-50, -10),
           random.uniform(0.4, 0.8), color, random.randint(2, 3))


def spawn_smoke(g, x, y, color="#9a9aa8"):
    """Дым из-под капота при поломке: медленные клубы вверх."""
    _spawn(g, x + random.uniform(-6, 6), y + random.uniform(-4, 4),
           random.uniform(-18, 18), random.uniform(-70, -30),
           random.uniform(0.5, 1.0), color, random.randint(3, 5))


def spawn_flame(g, x, y):
    """Пламя из выхлопа при включённом NOS."""
    col = "#ffcd75" if random.random() < 0.6 else "#ff2e63"
    _spawn(g, x + random.uniform(-4, 4), y,
           random.uniform(-25, 25), random.uniform(120, 220),
           random.uniform(0.15, 0.3), col, random.randint(2, 4))


def spawn_coin_fly(g, x, y, tx, ty, n=8):
    for _ in range(n):
        _spawn(g, x + random.uniform(-16, 16), y + random.uniform(-16, 16),
               (tx - x) * random.uniform(0.8, 1.4),
               (ty - y) * random.uniform(0.8, 1.4),
               random.uniform(0.4, 0.7), "#ffcd75", 4)


def update_particles(g, dt):
    alive = []
    for p in g.particles:
        p["life"] -= dt
        if p["life"] <= 0:
            continue
        p["vy"] += p["grav"] * dt
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt
        alive.append(p)
    g.particles = alive


def draw_particles(g, sy_sh=0, sx=0):
    cv = g.canvas
    for p in g.particles:
        step = p["life"] / p["max"]
        size = max(1, int(p["size"] * (0.5 + 0.5 * step)))
        x, y = int(p["x"]) + sx, int(p["y"]) + sy_sh
        cv.create_rectangle(x, y, x + size, y + size, fill=p["color"], outline="")


def add_skid(g, x, dist):
    if len(g.skids) >= MAX_SKIDS:
        g.skids.pop(0)
    g.skids.append({"dist": dist, "x": x, "life": 1.4, "max": 1.4})


def update_skids(g, dt):
    alive = []
    for s in g.skids:
        s["life"] -= dt
        if s["life"] > 0:
            alive.append(s)
    g.skids = alive


def draw_skids(g):
    cv = g.canvas
    for s in g.skids:
        y = HEIGHT - (s["dist"] - g.dist)
        if -20 < y < HEIGHT + 20:
            x = int(s["x"])
            cv.create_rectangle(x - 12, int(y), x - 8, int(y) + 5,
                                fill="#20223a", outline="")
            cv.create_rectangle(x + 8, int(y), x + 12, int(y) + 5,
                                fill="#20223a", outline="")
