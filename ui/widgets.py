"""
Переиспользуемые UI-элементы: текст, панели, кнопки, полосы, затемнение, fade.

Патч производительности v2.0: пиксельные спрайты машин и декора рендерятся
в tk.PhotoImage ОДИН раз и кэшируются (LRU с ограничением размера) — вместо
десятков create_rectangle на каждую машину в каждом кадре теперь один
create_image с готовым изображением. Псевдо-3D поворот в гараже (scale_x < 1)
рисуется по-старому прямоугольниками — он нужен только на экране гаража.
"""

from collections import OrderedDict

import tkinter as tk

from game.constants import (COL_ACCENT, COL_BG, COL_DANGER, COL_DIM,
                            COL_PANEL, COL_PANEL_D, COL_SHADOW, COL_TEXT,
                            font)
from game.utils import lighten

FADE_STEPS = ((0.8, "gray75"), (0.55, "gray50"), (0.3, "gray25"), (0.001, "gray12"))

# ---------------- LRU-кэш пиксельных спрайтов ----------------

IMG_CACHE_MAX = 64
_img_cache = OrderedDict()


def sprite_colors(body):
    """Палитра ключей спрайта для данного цвета кузова."""
    from game.utils import shade
    return {"B": body, "D": shade(body, 0.6), "T": "#20223a",
            "W": COL_BG, "L": "#f7f7ff", "R": COL_DANGER,
            "S": shade(body, 0.75)}


def _build_photo(sprite, scale, body, stripe):
    """Генерирует tk.PhotoImage спрайта (один раз на комбинацию ключей)."""
    w_units, h_units, rects = sprite
    colors = sprite_colors(body)
    w = max(1, int(round(w_units * scale)))
    h = max(1, int(round(h_units * scale)))
    img = tk.PhotoImage(width=w, height=h)
    k = scale
    for (x, y, rw, rh, key) in rects:
        col = colors.get(key, key)
        x0 = int(round(x * k))
        y0 = int(round(y * k))
        x1 = max(x0 + 1, int(round((x + rw) * k)))
        y1 = max(y0 + 1, int(round((y + rh) * k)))
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(w, x1), min(h, y1)
        if x1 > x0 and y1 > y0:
            img.put(col, to=(x0, y0, x1, y1))
    if stripe and "S" not in {r[4] for r in rects}:
        cxu = w_units / 2
        x0 = max(0, int(round((cxu - 0.5) * k)))
        x1 = min(w, max(x0 + 1, int(round((cxu + 0.5) * k))))
        if x1 > x0:
            img.put(colors["S"], to=(x0, 0, x1, h))
    return img


def cached_photo(sprite, scale, body, stripe=False):
    """PhotoImage из LRU-кэша; ключ включает всё, что влияет на картинку."""
    key = (id(sprite), sprite[0], sprite[1], scale, body, bool(stripe))
    img = _img_cache.get(key)
    if img is not None:
        _img_cache.move_to_end(key)
        return img
    img = _build_photo(sprite, scale, body, stripe)
    _img_cache[key] = img
    while len(_img_cache) > IMG_CACHE_MAX:
        _img_cache.popitem(last=False)
    return img


def clear_photo_cache():
    """Полная выгрузка кэша (например, при выходе из игры)."""
    _img_cache.clear()


def cache_size():
    return len(_img_cache)


def txt(cv, x, y, s, size=14, color=COL_TEXT, bold=True, anchor="center",
        width=None, justify="left"):
    """Текст; с width — перенос по словам внутри заданной ширины."""
    kw = {"text": s, "fill": color, "anchor": anchor, "font": font(size, bold)}
    if width:
        kw["width"] = width
        kw["justify"] = justify
    return cv.create_text(x, y, **kw)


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


def _draw_sprite_rects(cv, cx, bottom_y, sprite, scale, body, scale_x, stripe):
    """Резервный путь: псевдо-3D (scale_x != 1) — прямоугольниками, как раньше."""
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


def draw_sprite(cv, cx, bottom_y, sprite, scale, body, scale_x=1.0, stripe=False):
    """Пиксельный силуэт машины. Горячий путь — кэшированный PhotoImage."""
    if scale_x != 1.0:
        _draw_sprite_rects(cv, cx, bottom_y, sprite, scale, body, scale_x, stripe)
        return
    w_units, h_units, _rects = sprite
    img = cached_photo(sprite, scale, body, stripe)
    cv.create_image(int(cx - w_units * scale / 2),
                    int(bottom_y - h_units * scale),
                    image=img, anchor="nw")


def draw_deco(cv, cx, bottom_y, sprite, scale):
    """Декорация обочины: кэшированный PhotoImage (цвета внутри спрайта)."""
    w_units, h_units, _rects = sprite
    img = cached_photo(sprite, scale, "#000000", False)
    cv.create_image(int(cx - w_units * scale / 2),
                    int(bottom_y - h_units * scale),
                    image=img, anchor="nw")
