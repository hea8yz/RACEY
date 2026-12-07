"""Переиспользуемые UI-элементы: текст, панели, кнопки, полосы, затемнение, fade."""

from game.constants import (COL_ACCENT, COL_BG, COL_DANGER, COL_DIM,
                            COL_PANEL, COL_PANEL_D, COL_SHADOW, COL_TEXT,
                            font)
from game.utils import lighten

FADE_STEPS = ((0.8, "gray75"), (0.55, "gray50"), (0.3, "gray25"), (0.001, "gray12"))


def txt(cv, x, y, s, size=14, color=COL_TEXT, bold=True, anchor="center"):
    cv.create_text(x, y, text=s, fill=color, anchor=anchor, font=font(size, bold))


def panel(cv, x, y, w, h, border=COL_ACCENT, fill=COL_PANEL, width=2):
    cv.create_rectangle(x + 2, y + 2, x + w + 2, y + h + 2, fill=COL_SHADOW, outline="")
    cv.create_rectangle(x, y, x + w, y + h, fill=fill, outline=border, width=width)


def bar(cv, x, y, w, h, ratio, color, back=COL_SHADOW):
    cv.create_rectangle(x, y, x + w, y + h, fill=back, outline="")
    fill_w = int(w * max(0.0, min(1.0, ratio)))
    if fill_w > 0:
        cv.create_rectangle(x, y, x + fill_w, y + h, fill=color, outline="")


def add_button(g, x, y, w, h, label, cb, accent=False, pulse=False, size=15,
               enabled=True):
    """Рисует пиксельную кнопку (с подсветкой при наведении) и регистрирует её."""
    g.buttons.append((x, y, w, h, cb))
    cv = g.canvas
    mx, my = getattr(g, "mouse", (-1.0, -1.0))
    hover = x <= mx <= x + w and y <= my <= y + h
    if accent:
        fill, fg = COL_ACCENT, COL_BG
    else:
        fill, fg = COL_PANEL, COL_ACCENT
    border = fg
    if not enabled:
        fill, fg, border = COL_PANEL_D, COL_DIM, COL_DIM
    elif hover:
        fill = lighten(fill, 1.2)
        border = COL_TEXT
    if pulse and enabled:
        border = COL_TEXT if int(g.ui_time * 3) % 2 else COL_ACCENT
    cv.create_rectangle(x + 3, y + 3, x + w + 3, y + h + 3, fill=COL_SHADOW, outline="")
    cv.create_rectangle(x, y, x + w, y + h, fill=fill, outline=border, width=2)
    txt(cv, x + w / 2, y + h / 2, label, size, fg)


def dim(cv, stipple):
    cv.create_rectangle(0, 0, 480, 720, fill="#0d0e1a", outline="", stipple=stipple)


def fade_overlay(cv, fade):
    """Плавный fade между экранами: чем больше fade, тем темнее."""
    if fade <= 0.001:
        return
    for level, stipple in FADE_STEPS:
        if fade > level:
            dim(cv, stipple)
            return
    dim(cv, "gray12")


def draw_sprite(cv, cx, bottom_y, sprite, scale, body, scale_x=1.0, stripe=False):
    """Пиксельный силуэт машины из прямоугольников. scale_x < 1 — псевдо-3D поворот."""
    from game.utils import shade
    w_units, h_units, rects = sprite
    px = cx - w_units * scale * scale_x / 2
    py = bottom_y - h_units * scale
    colors = {"B": body, "D": shade(body, 0.6), "T": "#20223a",
              "W": COL_BG, "L": "#f7f7ff", "R": COL_DANGER,
              "S": shade(body, 0.75)}
    for (x, y, rw, rh, key) in rects:
        x0 = int(px + x * scale * scale_x)
        x1 = int(px + (x + rw) * scale * scale_x)
        cv.create_rectangle(x0, int(py + y * scale), x1, int(py + (y + rh) * scale),
                            fill=colors[key], outline="")
    if stripe and "S" not in {k[4] for k in rects}:
        cxu = w_units / 2
        cv.create_rectangle(int(px + (cxu - 0.5) * scale * scale_x), int(py),
                            int(px + (cxu + 0.5) * scale * scale_x),
                            int(py + h_units * scale),
                            fill=colors["S"], outline="")


def draw_deco(cv, cx, bottom_y, sprite, scale):
    """Декорация обочины: спрайт с собственными цветами прямоугольников."""
    w_units, h_units, rects = sprite
    px = cx - w_units * scale / 2
    py = bottom_y - h_units * scale
    for (x, y, rw, rh, col) in rects:
        cv.create_rectangle(int(px + x * scale), int(py + y * scale),
                            int(px + (x + rw) * scale), int(py + (y + rh) * scale),
                            fill=col, outline="")
