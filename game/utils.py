"""Мелкие утилиты: математика, цвета, коллизии."""


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * clamp(t, 0.0, 1.0)


def _rgb(color):
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def shade(color, factor):
    """Затемнить hex-цвет (factor < 1)."""
    r, g, b = _rgb(color)
    return "#%02x%02x%02x" % (int(r * factor), int(g * factor), int(b * factor))


def lighten(color, factor):
    """Осветлить hex-цвет (factor > 1) с ограничением до 255."""
    r, g, b = _rgb(color)
    return "#%02x%02x%02x" % (min(255, int(r * factor)),
                              min(255, int(g * factor)),
                              min(255, int(b * factor)))


def rects_overlap(ax, ay, aw, ah, bx, by, bw, bh):
    return abs(ax - bx) * 2 < (aw + bw) and abs(ay - by) * 2 < (ah + bh)
