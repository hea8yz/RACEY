"""
Экраны игры: загрузка, меню, гараж, выбор трассы, настройки, HUD, пауза, итоги.

Каждая функция рисует один кадр своего экрана на канвасе и регистрирует кнопки
в g.buttons. Все анимации завязаны на g.ui_time и обновляются фиксированным
шагом игрового цикла.
"""

import math

from cars import CARS
from game.constants import (COL_ACCENT, COL_BG, COL_DANGER, COL_DIM, COL_GOOD,
                            COL_PANEL, COL_PANEL_D, COL_SHADOW, COL_TEXT,
                            HEALTH_MAX, HEIGHT, LOAD_TIME, MODES, MODE_NAMES,
                            MODE_RACE, RACE_LAPS, RACE_REWARDS, VERSION, WIDTH,
                            font)
from game.racing import player_position, standings
from game.utils import clamp
from shop import purchase_label
from tracks import TRACKS, weather_name
from ui.speedometer import draw_speedometer
from ui.widgets import add_button, bar, dim, draw_deco, draw_sprite, panel, txt

SKY_BANDS = ["#2a2a4a", "#313565", "#3a4078", "#454d8a"]

STAT_ROWS = (
    ("СКОРОСТЬ", lambda c: c.power / 480.0, COL_DANGER),
    ("РАЗГОН", lambda c: c.accel / 215.0, COL_ACCENT),
    ("ТОРМОЗА", lambda c: c.brake / 400.0, COL_GOOD),
    ("СЦЕПЛЕНИЕ", lambda c: (c.grip - 0.75) / 0.45, "#63c74d"),
    ("УПРАВЛЕНИЕ", lambda c: c.handling / 300.0, COL_GOOD),
)


def _blend(c1, c2, t):
    """Плавный переход между двумя hex-цветами (для появления логотипа)."""
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    return "#%02x%02x%02x" % (int(r1 + (r2 - r1) * t),
                              int(g1 + (g2 - g1) * t),
                              int(b1 + (b2 - b1) * t))


def _stars(n):
    return "★" * n + "☆" * (5 - n)


def _coins_panel(g, x=330, y=14):
    cv = g.canvas
    panel(cv, x, y, 136, 32)
    txt(cv, x + 10, y + 16, "МОНЕТЫ: %d" % g.save.data["coins"], 11,
        COL_ACCENT, anchor="w")


def _road_scene(g, horizon, dist):
    """Анимированный пиксельный фон: небо полосами, земля, дорога, деревья."""
    cv = g.canvas
    for i, col in enumerate(SKY_BANDS):
        cv.create_rectangle(0, i * 40, WIDTH, (i + 1) * 40, fill=col, outline="")
    for y in range(160, horizon + 24, 24):
        wd = dist + (horizon - y)
        col = "#2d6e3a" if int(wd // 24) % 2 == 0 else "#255e31"
        cv.create_rectangle(0, y, WIDTH, y + 24, fill=col, outline="")
        cx = 240 + 40 * math.sin(wd * 0.0022)
        half = 110 + 8 * math.sin(wd * 0.001)
        cv.create_rectangle(int(cx - half), y, int(cx + half), y + 24,
                            fill="#4f566b", outline="")
        if int(wd // 48) % 2 == 0:
            cv.create_rectangle(int(cx) - 2, y, int(cx) + 2, y + 24,
                                fill="#f4f4f4", outline="")
        cv.create_rectangle(int(cx - half) - 3, y, int(cx - half), y + 24,
                            fill="#f4f4f4", outline="")
        cv.create_rectangle(int(cx + half), y, int(cx + half) + 3, y + 24,
                            fill="#f4f4f4", outline="")
    # Деревья с параллаксом (половина скорости дороги)
    for i in range(8):
        side = 1 if i % 2 else -1
        y = horizon - ((i * 260.0 - dist * 0.5) % 520.0)
        if 150 < y < horizon + 10:
            x = 240 + side * (170 + 30 * ((i * 37) % 3))
            from cars.sprites import DECO
            draw_deco(cv, x, y, DECO["tree"], 3)


def draw_loading(g):
    """Загрузка: полосы неба, едет машина, прогресс-бар, появление логотипа."""
    cv = g.canvas
    t = clamp(g.load_t / LOAD_TIME, 0.0, 1.0)
    _road_scene(g, 500, g.menu_dist * 2.0)
    # Машина едет слева направо с лёгкой тряской
    x = int(-60 + t * (WIDTH + 140))
    bob = int(math.sin(g.ui_time * 18) * 2)
    cv.create_rectangle(x - 22, 598, x + 22, 606, fill=COL_SHADOW, outline="")
    draw_sprite(cv, x, 600 + bob, CARS[0].sprite, 3, "#e43b44")
    # Логотип плавно проявляется
    a = clamp((t - 0.12) / 0.4, 0.0, 1.0)
    if a > 0.02:
        col = _blend(COL_BG, COL_ACCENT, a)
        y = 150 + int(math.sin(g.ui_time * 2.0) * 3)
        txt(cv, 243, y + 3, "RACEY", 44, COL_SHADOW)
        txt(cv, 240, y, "RACEY", 44, col)
        sub = clamp((t - 0.45) / 0.3, 0.0, 1.0)
        if sub > 0.02:
            txt(cv, 240, y + 44, "П И К С Е Л Ь Н Ы Е   Г О Н К И", 11,
                _blend(COL_BG, COL_DIM, sub))
    # Прогресс-бар
    panel(cv, 88, 636, 304, 40)
    bar(cv, 96, 644, 288, 14, t, COL_ACCENT)
    txt(cv, 240, 664, "ЗАГРУЗКА… %d%%" % int(t * 100), 9, COL_DIM)


def draw_menu(g):
    """Главное меню: параллакс-сцена, анимированный заголовок, кнопки."""
    cv = g.canvas
    _road_scene(g, 430, g.menu_dist)
    # Заголовок с тенью и покачиванием
    y = 84 + int(math.sin(g.ui_time * 2.0) * 4)
    txt(cv, 243, y + 3, "RACEY", 46, COL_SHADOW)
    txt(cv, 240, y, "RACEY", 46, COL_ACCENT)
    txt(cv, 240, y + 42, "v%s · ПИКСЕЛЬНЫЕ ГОНКИ" % VERSION, 10, COL_TEXT)
    _coins_panel(g, 330, 14)
    best = 0
    for rows in g.save.data["scores"].values():
        if rows:
            best = max(best, rows[0]["score"])
    panel(cv, 14, 14, 150, 32)
    txt(cv, 24, 30, "РЕКОРД: %d" % best, 11, COL_GOOD, anchor="w")
    # Кнопки
    panel(cv, 100, 442, 280, 262, border=COL_PANEL_D)
    items = (
        ("ИГРАТЬ", g.start_race, True, True),
        ("ГАРАЖ", lambda: g.set_state("garage"), False, False),
        ("ТРАССЫ", lambda: g.set_state("tracks"), False, False),
        ("НАСТРОЙКИ", lambda: g.set_state("settings"), False, False),
        ("ВЫХОД", g.quit_app, False, False),
    )
    y = 458
    for label, cb, accent, pulse in items:
        add_button(g, 130, y, 220, 40, label, cb, accent=accent, pulse=pulse)
        y += 50


def draw_garage(g):
    """Гараж-витрина: подиум с подсветкой, псевдо-3D поворот, характеристики."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    # Полосы-градиент фона
    for i in range(4):
        cv.create_rectangle(0, i * 90, WIDTH, (i + 1) * 90,
                            fill=_blend(COL_BG, COL_PANEL_D, 0.25 + i * 0.12),
                            outline="")
    txt(cv, 20, 34, "ГАРАЖ", 22, COL_ACCENT, anchor="w")
    _coins_panel(g, 330, 14)
    car = CARS[g.shop_index]
    # Подиум с пульсирующей подсветкой
    glow = 120 + int(math.sin(g.ui_time * 2.5) * 8)
    cv.create_oval(240 - glow, 400 - 26, 240 + glow, 400 + 26,
                   fill=COL_ACCENT, outline="", stipple="gray25")
    cv.create_oval(240 - 104, 400 - 16, 240 + 104, 400 + 16,
                   fill=COL_PANEL, outline=COL_SHADOW, width=3)
    cv.create_oval(240 - 88, 400 - 10, 240 + 88, 400 + 10,
                   fill=COL_PANEL_D, outline="")
    # Тень и машина (псевдо-3D поворот)
    scale_x = 0.35 + 0.65 * abs(math.sin(g.ui_time * 1.4))
    cx = 240 + g.gar_off
    cv.create_oval(cx - 60, 392, cx + 60, 402, fill=COL_SHADOW, outline="")
    draw_sprite(cv, cx, 396, car.sprite, 7, car.color, scale_x=scale_x,
                stripe=car.stripe)
    if g.buy_fx > 0:
        from game import effects
        effects.draw_particles(g)
    # Название и описание
    owned = car.id in g.save.data["owned"]
    txt(cv, 240, 452, car.name, 18, COL_ACCENT if owned else COL_TEXT)
    price = "" if owned else " · %d МОНЕТ" % car.price
    txt(cv, 240, 474, "%s%s" % (car.cls.upper(), price), 10, COL_DIM)
    txt(cv, 240, 492, car.desc, 9, COL_DIM)
    # Характеристики с анимированным заполнением
    panel(cv, 40, 508, 400, 130, border=COL_PANEL_D)
    y = 524
    for label, fn, col in STAT_ROWS:
        txt(cv, 52, y + 7, label, 9, COL_DIM, anchor="w")
        bar(cv, 160, y, 250, 12, fn(car) * g.stat_fill, col)
        y += 23
    # Стрелки листания
    add_button(g, 24, 340, 52, 44, "◀", lambda: g.change_car(-1))
    add_button(g, 404, 340, 52, 44, "▶", lambda: g.change_car(1))
    # Точки-индикаторы (заполненные — куплены)
    from cars import CAR_IDS
    for i, cid in enumerate(CAR_IDS):
        dx = 240 - (len(CAR_IDS) - 1) * 11 + i * 22
        if i == g.shop_index:
            cv.create_rectangle(dx - 4, 650, dx + 4, 658, fill=COL_ACCENT, outline="")
        elif cid in g.save.data["owned"]:
            cv.create_rectangle(dx - 2, 652, dx + 2, 656, fill=COL_GOOD, outline="")
        else:
            cv.create_rectangle(dx - 2, 652, dx + 2, 656, outline=COL_DIM)
    # Кнопки действия
    label, enabled = purchase_label(g.save, car)
    add_button(g, 150, 672, 200, 36, label, g.buy_click, accent=enabled,
               enabled=enabled)
    add_button(g, 16, 672, 110, 36, "МЕНЮ", lambda: g.set_state("menu"))
    if g.gar_banner_t > 0:
        col = COL_ACCENT if int(g.ui_time * 6) % 2 else COL_TEXT
        txt(cv, 240, 300, g.gar_banner, 18, col)


def draw_tracks(g):
    """Выбор режима, трассы и погоды."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 20, 32, "ТРАССЫ", 20, COL_ACCENT, anchor="w")
    _coins_panel(g, 330, 14)
    mode = g.save.data["selected_mode"]
    # Режимы
    xs = (16, 172, 328)
    for i, m in enumerate(MODES):
        sel = m == mode
        add_button(g, xs[i], 52, 136, 32, MODE_NAMES[m],
                   lambda mm=m: g.set_mode(mm), accent=sel)
    # Карточки трасс 2×5
    for i, tr in enumerate(TRACKS):
        col_i, row = i % 2, i // 2
        x = 14 + col_i * 234
        y = 98 + row * 90
        sel = i == g.save.data["selected_track"]
        border = COL_ACCENT if sel else COL_PANEL
        cv.create_rectangle(x + 2, y + 2, x + 224, y + 84, fill=COL_SHADOW, outline="")
        cv.create_rectangle(x, y, x + 222, y + 82, fill=COL_PANEL,
                            outline=border, width=2 if sel else 1)
        if sel and int(g.ui_time * 3) % 2:
            cv.create_rectangle(x - 3, y - 3, x + 225, y + 85,
                                outline=COL_TEXT, width=1)
        laps_info = "%d КРУГА" % tr.laps if tr.laps else "ОТКРЫТАЯ"
        txt(cv, x + 10, y + 18, tr.name, 12,
            COL_ACCENT if sel else COL_TEXT, anchor="w")
        txt(cv, x + 212, y + 18, _stars(tr.stars), 10, COL_ACCENT, anchor="e")
        txt(cv, x + 10, y + 38, tr.desc, 8, COL_DIM, anchor="w")
        wid = g.save.data["weathers"].get(tr.id, tr.weathers[0])
        txt(cv, x + 10, y + 56, "ПОГОДА: %s" % weather_name(wid), 8,
            COL_GOOD, anchor="w")
        txt(cv, x + 212, y + 56, laps_info, 8, COL_DIM, anchor="e")
        g.buttons.append((x, y, 222, 82, lambda idx=i: g.select_track(idx)))
    # Погода выбранной трассы
    tr = TRACKS[g.save.data["selected_track"]]
    wid = g.save.data["weathers"].get(tr.id, tr.weathers[0])
    add_button(g, 90, 556, 300, 30, "ПОГОДА: %s ▸" % weather_name(wid),
               g.cycle_weather)
    # Старт
    add_button(g, 130, 600, 220, 42, "ПОЕХАЛИ!", g.start_race, accent=True,
               pulse=True)
    add_button(g, 16, 660, 110, 36, "МЕНЮ", lambda: g.set_state("menu"))
    txt(cv, 240, 678, "ESC — НАЗАД", 9, COL_DIM)


def draw_settings(g):
    """Настройки: чувствительность управления."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 240, 50, "НАСТРОЙКИ", 24, COL_ACCENT)
    sens = g.save.data["sensitivity"]
    panel(cv, 60, 140, 360, 150, border=COL_PANEL_D)
    txt(cv, 240, 170, "ЧУВСТВИТЕЛЬНОСТЬ", 11, COL_TEXT)
    txt(cv, 240, 196, "x%.2f" % sens, 18, COL_ACCENT)
    bar(cv, 100, 220, 280, 12, (sens - 0.5) / 1.5, COL_GOOD)
    add_button(g, 100, 244, 60, 32, "−", lambda: g.change_sens(-0.25))
    add_button(g, 320, 244, 60, 32, "+", lambda: g.change_sens(0.25))
    panel(cv, 60, 320, 360, 130, border=COL_PANEL_D)
    txt(cv, 240, 344, "УПРАВЛЕНИЕ", 11, COL_TEXT)
    txt(cv, 240, 368, "СТРЕЛКИ / WASD — РУЛЬ", 9, COL_DIM)
    txt(cv, 240, 390, "ПРОБЕЛ — УСКОРЕНИЕ", 9, COL_DIM)
    txt(cv, 240, 412, "ESC / P — ПАУЗА", 9, COL_DIM)
    txt(cv, 240, 434, "ПОГОДА МЕНЯЕТ СЦЕПЛЕНИЕ!", 9, COL_GOOD)
    add_button(g, 130, 500, 220, 42, "МЕНЮ", lambda: g.set_state("menu"),
               accent=True)


def draw_hud(g):
    """Игровой HUD: очки, монеты, здоровье, режим, спидометр."""
    cv = g.canvas
    # Очки (анимированный подсчёт)
    panel(cv, 10, 10, 158, 56)
    txt(cv, 20, 26, "ОЧКИ", 9, COL_DIM, anchor="w")
    txt(cv, 20, 48, "%d" % int(g.display_score), 18, COL_TEXT, anchor="w")
    if g.mult > 1.05:
        txt(cv, 158, 48, "x%.1f" % g.mult, 11, COL_ACCENT, anchor="e")
    # Монеты за заезд
    panel(cv, 320, 10, 150, 40)
    txt(cv, 330, 24, "МОНЕТЫ", 9, COL_DIM, anchor="w")
    txt(cv, 330, 40, "+%d" % g.run_coins, 14, COL_ACCENT, anchor="w")
    # Здоровье
    hcol = COL_GOOD if g.health > 50 else (COL_ACCENT if g.health > 25 else COL_DANGER)
    txt(cv, 20, 80, "КУЗОВ", 8, COL_DIM, anchor="w")
    bar(cv, 70, 74, 98, 12, g.health / HEALTH_MAX, hcol)
    # Режим
    if g.mode == "time":
        col = COL_DANGER if (g.time_left < 10 and int(g.ui_time * 4) % 2) else COL_TEXT
        txt(cv, 240, 34, "ВРЕМЯ: %.1f" % max(0.0, g.time_left), 18, col)
    elif g.mode == "race":
        pos = player_position(g)
        txt(cv, 240, 30, "МЕСТО %d/6" % pos, 15,
            COL_ACCENT if pos <= 3 else COL_TEXT)
        txt(cv, 240, 52, "КРУГ %d/%d" % (min(g.lap + 1, RACE_LAPS), RACE_LAPS),
            10, COL_DIM)
        rows = standings(g)[:4]
        panel(cv, 322, 56, 148, 28 + 18 * len(rows))
        txt(cv, 396, 68, "ПОЗИЦИИ", 8, COL_DIM)
        for i, (d, name, color, is_me) in enumerate(rows):
            y = 84 + i * 18
            cv.create_rectangle(330, y - 5, 337, y + 2, fill=color, outline="")
            txt(cv, 344, y - 1, "%d. %s" % (i + 1, name), 9,
                COL_ACCENT if is_me else COL_TEXT, anchor="w")
    else:
        txt(cv, 240, 34, "ДИСТАНЦИЯ: %d м" % int(g.dist / 10), 12, COL_TEXT)
        key = "%s_%s" % (g.mode, g.track.id)
        txt(cv, 240, 54, "РЕКОРД: %d" % g.save.best(key), 9, COL_DIM)
    # Спидометр и подсказка
    draw_speedometer(g)
    txt(cv, 84, 690, "ESC — ПАУЗА", 8, COL_DIM)


def draw_pause(g):
    """Пауза поверх затемнённой игры."""
    cv = g.canvas
    dim(cv, "gray50")
    panel(cv, 110, 230, 260, 250)
    txt(cv, 240, 268, "ПАУЗА", 24, COL_ACCENT)
    add_button(g, 140, 300, 200, 40, "ПРОДОЛЖИТЬ", g.resume_game, accent=True)
    add_button(g, 140, 350, 200, 40, "ЗАНОВО", g.start_race)
    add_button(g, 140, 400, 200, 40, "В МЕНЮ", g.go_menu)
    txt(cv, 240, 458, "ESC / P — ПРОДОЛЖИТЬ", 9, COL_DIM)


def draw_over(g):
    """Итоги заезда с анимированным подсчётом очков."""
    cv = g.canvas
    res = g.results or {}
    dim(cv, "gray75")
    tall = 500 if res.get("standings") else 420
    panel(cv, 70, 120, 340, tall)
    reason = res.get("reason", "wreck")
    if reason == "wreck":
        title, tcol = "МАШИНА РАЗБИТА", COL_DANGER
    elif reason == "time":
        title, tcol = "ВРЕМЯ ВЫШЛО", COL_ACCENT
    else:
        pos = res.get("pos") or 6
        title = "ФИНИШ — %d МЕСТО" % pos
        tcol = COL_ACCENT if pos <= 3 else COL_TEXT
    txt(cv, 240, 158, title, 20, tcol)
    txt(cv, 240, 196, "ОЧКИ", 10, COL_DIM)
    txt(cv, 240, 226, "%d" % int(g.display_score), 26, COL_TEXT)
    txt(cv, 240, 258, "ДИСТАНЦИЯ: %d м" % res.get("dist", 0), 11, COL_DIM)
    txt(cv, 240, 282, "МОНЕТЫ: +%d" % res.get("coins", 0), 13, COL_ACCENT)
    if res.get("record"):
        if int(g.ui_time * 3) % 2:
            txt(cv, 240, 310, "★ НОВЫЙ РЕКОРД! ★", 13, COL_GOOD)
    else:
        txt(cv, 240, 310, "", 10, COL_DIM)
    y = 336
    if res.get("standings"):
        txt(cv, 240, y, "РЕЗУЛЬТАТЫ ГОНКИ", 10, COL_DIM)
        y += 22
        for i, (d, name, color, is_me) in enumerate(res["standings"]):
            cv.create_rectangle(120, y - 6, 128, y + 2, fill=color, outline="")
            txt(cv, 140, y - 2, "%d. %s" % (i + 1, name), 11,
                COL_ACCENT if is_me else COL_TEXT, anchor="w")
            y += 20
    add_button(g, 100, 560, 130, 42, "ЕЩЁ РАЗ", g.start_race, accent=True)
    add_button(g, 250, 560, 130, 42, "В МЕНЮ", g.go_menu)
