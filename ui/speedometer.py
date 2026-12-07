"""Пиксельный спидометр: шкала, плавная стрелка, цифры км/ч."""

import math

from game.constants import COL_ACCENT, COL_DANGER, COL_DIM, COL_PANEL, COL_TEXT, COL_SHADOW
from game.localize import t
from ui.widgets import txt

DIAL_CX, DIAL_CY, DIAL_R = 396, 622, 54


def _point(cx, cy, r, angle_deg):
    a = math.radians(angle_deg)
    return cx + math.cos(a) * r, cy + math.sin(a) * r


def draw_speedometer(g):
    cv = g.canvas
    cx, cy, r = DIAL_CX, DIAL_CY, DIAL_R
    cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=COL_PANEL,
                   outline=COL_SHADOW, width=3)
    cv.create_oval(cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3,
                   fill=COL_SHADOW, outline="")
    # Шкала от 210° до -30° (240 градусов)
    for i in range(11):
        ang = 210 - 24 * i
        x1, y1 = _point(cx, cy, r - 4, ang)
        x2, y2 = _point(cx, cy, r - (12 if i % 5 == 0 else 8), ang)
        col = COL_DANGER if i >= 8 else COL_TEXT
        cv.create_line(int(x1), int(y1), int(x2), int(y2), fill=col, width=2)
    ratio = max(0.0, min(1.0, g.needle))
    ang = 210 - 240 * ratio
    nx, ny = _point(cx, cy, r - 14, ang)
    cv.create_line(cx, cy, int(nx), int(ny), fill=COL_ACCENT, width=3)
    cv.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=COL_ACCENT, outline="")
    kmh = int(g.speed * 0.36)
    txt(cv, cx, cy + 20, str(kmh), 14, COL_TEXT)
    txt(cv, cx, cy + 34, t("kmh"), 8, COL_DIM)
