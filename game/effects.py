"""
Частицы, следы шин и вспомогательные эффекты.

Патч производительности v2.0: частицы и следы живут в пул-объектах фиксированной
ёмкости (кольцевой буфер + счётчик активных). Словари частиц создаются один раз
при прогреве пула и переиспользуются бесконечно — за время долгого заезда не
создаётся ни одного нового объекта, мусорщик не нагружается, память стабильна.
"""

import math
import random

from game.constants import HEIGHT

MAX_PARTICLES = 140
MAX_SKIDS = 60


def reset(g):
    """Инициализация/сброс пулов (вызывается при старте каждого заезда)."""
    if getattr(g, "particles", None) is None or len(g.particles) != MAX_PARTICLES:
        g.particles = [{} for _ in range(MAX_PARTICLES)]
    else:
        for p in g.particles:
            p.clear()
    if getattr(g, "skids", None) is None or len(g.skids) != MAX_SKIDS:
        g.skids = [{} for _ in range(MAX_SKIDS)]
    else:
        for s in g.skids:
            s.clear()
    g.particle_n = 0
    g.skid_n = 0


def _spawn(g, x, y, vx, vy, life, color, size, grav=0.0):
    """Пишет частицу в пул: свободная ячейка или перезапись самой старой."""
    n = g.particle_n
    if n < MAX_PARTICLES:
        idx = n
        g.particle_n = n + 1
    else:
        idx = 0
    p = g.particles[idx]
    p["x"] = x
    p["y"] = y
    p["vx"] = vx
    p["vy"] = vy
    p["life"] = life
    p["max"] = life
    p["color"] = color
    p["size"] = size
    p["grav"] = grav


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
    """Обновление in-place со swap-удалением: мёртвые словари остаются в пуле
    (зона за g.particle_n) и переиспользуются следующими _spawn()."""
    buf = g.particles
    i = 0
    n = g.particle_n
    while i < n:
        p = buf[i]
        life = p["life"] - dt
        if life <= 0.0:
            n -= 1
            buf[i] = buf[n]
            buf[n] = p
            continue
        p["life"] = life
        p["vy"] = p["vy"] + p["grav"] * dt
        p["x"] = p["x"] + p["vx"] * dt
        p["y"] = p["y"] + p["vy"] * dt
        i += 1
    g.particle_n = n


def draw_particles(g, sy_sh=0, sx=0):
    cv = g.canvas
    buf = g.particles
    for i in range(g.particle_n):
        p = buf[i]
        step = p["life"] / p["max"]
        size = max(1, int(p["size"] * (0.5 + 0.5 * step)))
        x, y = int(p["x"]) + sx, int(p["y"]) + sy_sh
        cv.create_rectangle(x, y, x + size, y + size, fill=p["color"], outline="")


def add_skid(g, x, dist):
    n = g.skid_n
    if n < MAX_SKIDS:
        idx = n
        g.skid_n = n + 1
    else:
        idx = 0
    s = g.skids[idx]
    s["dist"] = dist
    s["x"] = x
    s["life"] = 1.4
    s["max"] = 1.4


def update_skids(g, dt):
    buf = g.skids
    i = 0
    n = g.skid_n
    while i < n:
        s = buf[i]
        life = s["life"] - dt
        if life <= 0.0:
            n -= 1
            buf[i] = buf[n]
            buf[n] = s
            continue
        s["life"] = life
        i += 1
    g.skid_n = n


def draw_skids(g):
    cv = g.canvas
    buf = g.skids
    for i in range(g.skid_n):
        s = buf[i]
        y = HEIGHT - (s["dist"] - g.dist)
        if -20 < y < HEIGHT + 20:
            x = int(s["x"])
            cv.create_rectangle(x - 12, int(y), x - 8, int(y) + 5,
                                fill="#20223a", outline="")
            cv.create_rectangle(x + 8, int(y), x + 12, int(y) + 5,
                                fill="#20223a", outline="")
