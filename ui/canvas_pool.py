"""
Пул элементов Canvas (v2.0-патч производительности).

Проблема: draw-код пересоздавал сотни элементов Canvas каждый кадр
(cv.delete("all") + create_*), из-за чего росла внутренняя память tkinter
и проседал FPS.

Решение: PoolCanvas переиспользует элементы прошлого кадра — вместо создания
нового элемента делаются coords() + itemconfigure() у существующего. Создаются
только новые элементы (когда элементов нужно больше, чем в прошлом кадре),
лишние удаляются в конце кадра. Пул отдельный на каждый тип элемента, потому
что тип существующего элемента в tkinter поменять нельзя.
"""

import tkinter as tk

_KINDS = ("rect", "text", "oval", "polygon", "line", "arc", "image")

# Какие опции itemconfigure() принимать для каждого типа (остальные игнорируем
# на переиспользованных элементах, но все наши вызовы их и не используют).
_RECT_OPTS = ("fill", "outline", "width", "stipple", "state", "dash")
_TEXT_OPTS = ("text", "fill", "font", "anchor", "width", "justify", "state")
_OVAL_OPTS = ("fill", "outline", "width", "stipple", "state")
_POLY_OPTS = ("fill", "outline", "width", "stipple", "smooth", "state")
_LINE_OPTS = ("fill", "width", "state", "arrow", "capstyle")
_ARC_OPTS = ("fill", "outline", "width", "start", "extent", "style", "state")
_IMG_OPTS = ("image", "anchor", "state")

_OPTS_BY_KIND = {
    "rect": _RECT_OPTS,
    "text": _TEXT_OPTS,
    "oval": _OVAL_OPTS,
    "polygon": _POLY_OPTS,
    "line": _LINE_OPTS,
    "arc": _ARC_OPTS,
    "image": _IMG_OPTS,
}

# Сколько «запасных» скрытых элементов держать сверх текущего кадра: поглощает
# покадровые колебания счётчика (частицы, погода), не давая создавать/удалять
# элементы каждый кадр. Верхний предел пула = cursor кадра + SLACK.
_POOL_SLACK = 48

# Может отсутствовать в тестовых заглушках tkinter.
_TAG_RAISE = getattr(tk.Canvas, "tag_raise", None)


def _freeze(opts):
    return tuple(sorted(opts.items()))


class PoolCanvas(tk.Canvas):
    """Canvas с переиспользованием элементов между кадрами."""

    def __init__(self, *args, **kwargs):
        tk.Canvas.__init__(self, *args, **kwargs)
        self._pools = {k: [] for k in _KINDS}
        self._cursors = {k: 0 for k in _KINDS}
        self._last_counts = {k: 0 for k in _KINDS}
        self._dirty = False
        # z-order восстанавливается одним проходом в end_frame(): после каждого
        # элемента в порядке его отрисовки в текущем кадре (_order). Это даёт
        # детерминированный painter's-порядок без шторма одиночных tag_raise.
        self._shifted = False
        self._order = []
        self._opts_cache = {}
        self._coords_cache = {}

    # ---------------- Управление кадрами ----------------

    def begin_frame(self):
        """Начало кадра: все пулы снова доступны с нуля."""
        if self._order:
            del self._order[:]
        for k in _KINDS:
            self._cursors[k] = 0

    def end_frame(self):
        """Конец кадра: невидимые элементы скрываются, пул подрезается до
        cursor + _POOL_SLACK — на Canvas фактически остаётся только видимое.
        Здесь же фиксируем, изменилась ли раскладка кадра (для z-order)."""
        counts_changed = self._dirty
        self._dirty = False
        for k in _KINDS:
            pool = self._pools[k]
            cur = self._cursors[k]
            if cur != self._last_counts[k]:
                counts_changed = True
                self._last_counts[k] = cur
            if cur < len(pool):
                for item in pool[cur:]:
                    try:
                        tk.Canvas.itemconfigure(self, item, state="hidden")
                    except tk.TclError:
                        pass
                    # Слот скрыт: кэш опций сбрасываем, чтобы при следующем
                    # переиспользовании itemconfigure вернул видимость.
                    self._opts_cache.pop(item, None)
                limit = cur + _POOL_SLACK
                if len(pool) > limit:
                    for item in pool[limit:]:
                        try:
                            tk.Canvas.delete(self, item)
                        except tk.TclError:
                            pass
                        self._opts_cache.pop(item, None)
                        self._coords_cache.pop(item, None)
                    del pool[limit:]
        if counts_changed and _TAG_RAISE is not None:
            for item in self._order:
                try:
                    _TAG_RAISE(self, item)
                except tk.TclError:
                    pass
        self._shifted = counts_changed

    def _take(self, kind):
        """Возвращает (item_id, создан_ли_новый) для переиспользования."""
        pool = self._pools[kind]
        cur = self._cursors[kind]
        if cur < len(pool):
            self._cursors[kind] = cur + 1
            return pool[cur], False
        self._dirty = True
        item = tk.Canvas.create_rectangle(self, -10, -10, -9, -9, outline="")
        if kind != "rect":
            # Заготовку делали прямоугольником — заменяем элементом нужного типа.
            tk.Canvas.coords(self, item, -10, -10, -9, -9)
            tk.Canvas.delete(self, item)
            item = self._create_raw(kind)
        pool.append(item)
        self._cursors[kind] = len(pool)
        return item, True

    def _create_raw(self, kind):
        if kind == "text":
            return tk.Canvas.create_text(self, -10, -10, text="")
        if kind == "oval":
            return tk.Canvas.create_oval(self, -10, -10, -9, -9, outline="")
        if kind == "polygon":
            return tk.Canvas.create_polygon(self, -10, -10, -9, -9, -8, -9,
                                            outline="")
        if kind == "line":
            return tk.Canvas.create_line(self, -10, -10, -9, -9)
        if kind == "arc":
            return tk.Canvas.create_arc(self, -10, -10, -9, -9)
        if kind == "image":
            return tk.Canvas.create_image(self, -10, -10)
        return tk.Canvas.create_rectangle(self, -10, -10, -9, -9, outline="")

    def _reuse(self, kind, coords, opts):
        item, fresh = self._take(kind)
        self._order.append(item)
        if coords and (fresh or self._coords_cache.get(item) != coords):
            try:
                tk.Canvas.coords(self, item, *coords)
            except tk.TclError:
                pass
            self._coords_cache[item] = coords
        allowed = _OPTS_BY_KIND[kind]
        clean = {k: v for k, v in opts.items() if k in allowed and v is not None}
        # Видимость возвращаем всегда при изменении опций: скрытый в конце
        # прошлого кадра слот имеет сброшенный кэш и получит state=normal.
        if "state" in allowed:
            clean.setdefault("state", "normal")
        if clean:
            frozen = _freeze(clean)
            if fresh or self._opts_cache.get(item) != frozen:
                try:
                    tk.Canvas.itemconfigure(self, item, **clean)
                except tk.TclError:
                    pass
                self._opts_cache[item] = frozen
        return item

    # ---------------- Переопределённые create_* ----------------

    def create_rectangle(self, x0, y0, x1, y1, **kw):
        return self._reuse("rect", (x0, y0, x1, y1), kw)

    def create_oval(self, x0, y0, x1, y1, **kw):
        return self._reuse("oval", (x0, y0, x1, y1), kw)

    def create_text(self, x, y, **kw):
        return self._reuse("text", (x, y), kw)

    def create_line(self, x0, y0, x1, y1, *more, **kw):
        return self._reuse("line", (x0, y0, x1, y1) + more, kw)

    def create_polygon(self, *pts, **kw):
        return self._reuse("polygon", pts, kw)

    def create_arc(self, x0, y0, x1, y1, **kw):
        return self._reuse("arc", (x0, y0, x1, y1), kw)

    def create_image(self, x, y, **kw):
        return self._reuse("image", (x, y), kw)

    def delete(self, tag_or_id="all"):
        if tag_or_id == "all":
            tk.Canvas.delete(self, "all")
            for k in _KINDS:
                self._pools[k] = []
                self._cursors[k] = 0
                self._last_counts[k] = 0
            self._dirty = False
            del self._order[:]
            self._opts_cache.clear()
            self._coords_cache.clear()
            return
        tk.Canvas.delete(self, tag_or_id)

    def stats(self):
        """Для диагностики: (всего элементов в пулах, использовано в кадре)."""
        total = sum(len(p) for p in self._pools.values())
        used = sum(self._cursors.values())
        return total, used
