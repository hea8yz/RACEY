"""
Катсцены, диалоги и пиксельные портреты персонажей кампании.

Состояние хранит движок (engine): g.cut_lines/g.cut_i/g.cut_t — катсцена,
g.dlg_seq/g.dlg_i/g.dlg_t — диалог. Модуль только рисует.
"""

import math

from game.constants import (COL_ACCENT, COL_DIM, COL_GOOD, COL_PANEL_D,
                            COL_SHADOW, COL_TEXT, HEIGHT, WIDTH)
from game.localize import t
from ui.widgets import add_button, panel, txt

HERO_PORTRAIT = {"skin": "#e8b08a", "hair": "#2a2a35",
                 "shirt": "#2f5fd0", "acc": "#f4f4f4"}

SKY_NIGHT = ["#0d0e1a", "#141a33", "#1a2244", "#202b55"]


def draw_portrait(cv, x, y, spec, scale=5):
    """Пиксельный портрет: голова, причёска, глаза, рубашка, деталь-акцент."""
    skin = spec["skin"]
    hair = spec["hair"]
    shirt = spec["shirt"]
    acc = spec["acc"]

    def rect(px, py, w, h, col):
        cv.create_rectangle(x + px * scale, y + py * scale,
                            x + (px + w) * scale, y + (py + h) * scale,
                            fill=col, outline="")

    rect(1, 6, 10, 10, shirt)          # плечи
    rect(3, 0, 6, 8, skin)             # голова
    rect(3, 0, 6, 2, hair)             # волосы
    rect(2, 1, 1, 3, hair)             # виски
    rect(9, 1, 1, 3, hair)
    rect(4, 4, 1, 1, "#20223a")        # глаза
    rect(7, 4, 1, 1, "#20223a")
    rect(5, 6, 2, 1, shade(skin))      # рот
    rect(4, 8, 4, 4, shirt)            # ворот
    rect(0, 9, 12, 2, shirt)           # руки-плечи
    # Акцент: очки/кепка/корона/шрам — полоса поверх
    rect(3, 1, 6, 1, acc)


def shade(color):
    color = color.lstrip("#")
    r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
    return "#%02x%02x%02x" % (int(r * 0.6), int(g * 0.6), int(b * 0.6))


def _night_city(g, horizon):
    """Анимированный пиксельный ночной город с неоном."""
    cv = g.canvas
    for i, col in enumerate(SKY_NIGHT):
        cv.create_rectangle(0, i * 60, WIDTH, (i + 1) * 60, fill=col, outline="")
    for layer, speed, base_col, off in ((0, 0.15, "#151630", 0), (1, 0.3, "#1d1f3f", 57)):
        for i in range(10):
            bx = ((i * 97 + off) % (WIDTH + 120)) - 60
            h = 90 + (i * 53 + layer * 29) % 120
            bx -= int((g.ui_time * 40 * speed) % (WIDTH + 120))
            for bx2 in (bx, bx + WIDTH + 120):
                cv.create_rectangle(bx2, horizon - h, bx2 + 70 + (i * 17) % 40,
                                    horizon, fill=base_col, outline="")
                for wy in range(horizon - h + 10, horizon - 8, 16):
                    for wx in range(8, 62, 18):
                        if (wx + wy + i) % 3 == 0:
                            cv.create_rectangle(bx2 + wx, wy, bx2 + wx + 6, wy + 6,
                                                fill=COL_ACCENT if (wx + i) % 2 else COL_DIM,
                                                outline="")
    cv.create_rectangle(0, horizon, WIDTH, HEIGHT, fill="#10122a", outline="")
    for y in range(horizon, HEIGHT, 24):
        cv.create_rectangle(0, y, WIDTH, y + 2, fill="#1a1c3a", outline="")


def _typewriter(full, prog):
    n = int(prog * 40)
    if n >= len(full):
        return full
    return full[:n] + "▌"


def cut_lines_left(g):
    return g.cut_i < len(g.cut_lines)


def dlg_lines_left(g):
    return g.dlg_i < len(g.dlg_seq)


def draw_cutscene(g):
    """Катсцена: ночной город, машинка, печатная машинка текста."""
    cv = g.canvas
    _night_city(g, 420)
    # Силуэт машины едет
    x = int((g.ui_time * 90) % (WIDTH + 200)) - 100
    cv.create_rectangle(x - 30, 500, x + 30, 520, fill=COL_SHADOW, outline="")
    cv.create_rectangle(x - 18, 490, x + 18, 502, fill=COL_SHADOW, outline="")
    cv.create_rectangle(x - 22, 518, x - 12, 524, fill="#20223a", outline="")
    cv.create_rectangle(x + 12, 518, x + 22, 524, fill="#20223a", outline="")
    cv.create_rectangle(x - 20, 494, x - 14, 498, fill=COL_ACCENT, outline="")
    cv.create_rectangle(x + 14, 494, x + 20, 498, fill=COL_ACCENT, outline="")
    # Текст
    panel(cv, 30, 560, 420, 110)
    if g.cut_i < len(g.cut_lines):
        full = t(g.cut_lines[g.cut_i])
        txt(cv, 240, 615, _typewriter(full, g.cut_t), 12, COL_TEXT,
            width=400, justify="center")
    add_button(g, 330, 676, 120, 32, t("skip"), g.cut_advance, accent=True)


def draw_dialog(g):
    """Диалог: портрет, имя, реплика с эффектом печатной машинки."""
    cv = g.canvas
    dim_bg(g)
    if g.dlg_i >= len(g.dlg_seq):
        return
    who, key = g.dlg_seq[g.dlg_i]
    is_rival = who == "r"
    spec = g.dlg_rival_spec if is_rival else HERO_PORTRAIT
    name = g.dlg_rival_name if is_rival else t("hero")
    px, py = 60, 430
    cv.create_rectangle(px - 10, py - 10, px + 70, py + 100, fill=COL_PANEL_D,
                        outline=COL_ACCENT, width=2)
    draw_portrait(cv, px, py, spec, 5)
    panel(cv, 150, 430, 300, 150)
    txt(cv, 165, 452, name, 13, COL_ACCENT if is_rival else COL_GOOD, anchor="w")
    full = t(key)
    txt(cv, 165, 490, _typewriter(full, g.dlg_t), 11, COL_TEXT, anchor="w",
        width=268)
    add_button(g, 320, 596, 130, 32, t("skip"), g.dlg_advance, accent=True)


def dim_bg(g):
    cv = g.canvas
    for i, col in enumerate(SKY_NIGHT):
        cv.create_rectangle(0, i * 60, WIDTH, (i + 1) * 60, fill=col, outline="")
    _night_city(g, 380)
    vign = int(20 + 6 * math.sin(g.ui_time * 2.0))
    cv.create_rectangle(0, 0, WIDTH, vign, fill="#000000", outline="")
