"""
Экраны игры v2.0: загрузка, меню, гараж, выбор трассы (с пригодностью классов),
настройки (язык, переназначение клавиш), HUD (NOS, поломки, пит-стоп), пауза, итоги.

Каждая функция рисует один кадр своего экрана и регистрирует кнопки в g.buttons.
Все строки интерфейса — через локализацию t(). Все анимации завязаны на g.ui_time.
"""

import math

from cars import CARS, CAR_IDS
from game.constants import (CLASS_KEYS, COL_ACCENT, COL_BG, COL_DANGER,
                            COL_DIM, COL_GOOD, COL_PANEL, COL_PANEL_D,
                            COL_SHADOW, COL_TEXT, HEALTH_MAX, HEIGHT,
                            MODES, MODE_KEYS, MODE_RACE,
                            NOS_MAX, RACE_LAPS, VERSION, WIDTH)
from game.inputs import ACTIONS, bind_label
from game.localize import t
from game.racing import player_position, standings
from game.utils import clamp
from shop import purchase_label
from tracks import TRACKS, weather_name
from ui.speedometer import draw_speedometer
from ui.widgets import (add_button, bar, dim, draw_deco, draw_sprite, panel,
                        txt)

SKY_BANDS = ["#2a2a4a", "#313565", "#3a4078", "#454d8a"]

STAT_ROWS = (
    ("stat_power", lambda c: c.power / 500.0, COL_DANGER),
    ("stat_accel", lambda c: c.accel / 230.0, COL_ACCENT),
    ("stat_brake", lambda c: c.brake / 410.0, COL_GOOD),
    ("stat_grip", lambda c: (c.grip - 0.75) / 0.45, "#63c74d"),
    ("stat_handling", lambda c: c.handling / 310.0, "#2ce8f5"),
)


def _blend(c1, c2, k):
    """Плавный переход между двумя hex-цветами (для появления логотипа)."""
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    return "#%02x%02x%02x" % (int(r1 + (r2 - r1) * k),
                              int(g1 + (g2 - g1) * k),
                              int(b1 + (b2 - b1) * k))


def _stars(n):
    return "★" * n + "☆" * (5 - n)


def _stars3(n):
    return "★" * n + "☆" * (3 - n)


def _coins_panel(g, x=330, y=14):
    cv = g.canvas
    panel(cv, x, y, 136, 32)
    txt(cv, x + 10, y + 16, "%s: %d" % (t("coins"), g.save.data["coins"]), 11,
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
    from cars.sprites import DECO
    for i in range(8):
        side = 1 if i % 2 else -1
        y = horizon - ((i * 260.0 - dist * 0.5) % 520.0)
        if 150 < y < horizon + 10:
            x = 240 + side * (170 + 30 * ((i * 37) % 3))
            draw_deco(cv, x, y, DECO["tree"], 3)


def draw_loading(g):
    """Загрузка: полосы неба, едет машина, прогресс-бар, появление логотипа."""
    cv = g.canvas
    k = clamp(getattr(g, "load_ratio", 0.0), 0.0, 1.0)
    _road_scene(g, 500, g.menu_dist * 2.0)
    x = int(-60 + k * (WIDTH + 140))
    bob = int(math.sin(g.ui_time * 18) * 2)
    cv.create_rectangle(x - 22, 598, x + 22, 606, fill=COL_SHADOW, outline="")
    draw_sprite(cv, x, 600 + bob, CARS[0].sprite, 3, CARS[0].color)
    a = clamp((k - 0.12) / 0.4, 0.0, 1.0)
    if a > 0.02:
        col = _blend(COL_BG, COL_ACCENT, a)
        y = 150 + int(math.sin(g.ui_time * 2.0) * 3)
        txt(cv, 243, y + 3, "RACEY", 44, COL_SHADOW)
        txt(cv, 240, y, "RACEY", 44, col)
        sub = clamp((k - 0.45) / 0.3, 0.0, 1.0)
        if sub > 0.02:
            txt(cv, 240, y + 44, t("loading_hint").upper(), 11,
                _blend(COL_BG, COL_DIM, sub))
    panel(cv, 88, 636, 304, 40)
    bar(cv, 96, 644, 288, 14, k, COL_ACCENT)
    txt(cv, 240, 664, "%s %d%%" % (t("loading"), int(k * 100)), 9, COL_DIM)


def draw_menu(g):
    """Главное меню: параллакс-сцена, анимированный заголовок, 6 кнопок."""
    cv = g.canvas
    _road_scene(g, 430, g.menu_dist)
    y = 84 + int(math.sin(g.ui_time * 2.0) * 4)
    txt(cv, 243, y + 3, "RACEY", 46, COL_SHADOW)
    txt(cv, 240, y, "RACEY", 46, COL_ACCENT)
    txt(cv, 240, y + 42, "v%s · %s" % (VERSION, t("loading_hint").upper()),
        10, COL_TEXT)
    _coins_panel(g, 330, 14)
    best = 0
    for rows in g.save.data["scores"].values():
        if rows:
            best = max(best, rows[0]["score"])
    panel(cv, 14, 14, 150, 32)
    txt(cv, 24, 30, "%s: %d" % (t("record"), best), 11, COL_GOOD, anchor="w")
    if g.mig_banner_t > 0 and int(g.ui_time * 3) % 2:
        txt(cv, 240, 386, t("migrated"), 13, COL_GOOD)
    panel(cv, 100, 418, 280, 296, border=COL_PANEL_D)
    items = (
        (t("play"), g.start_race, True, True),
        (t("campaign"), g.open_campaign, False, False),
        (t("garage"), lambda: g.set_state("garage"), False, False),
        (t("tracks"), lambda: g.set_state("tracks"), False, False),
        (t("settings"), lambda: g.set_state("settings"), False, False),
        (t("quit"), g.quit_app, False, False),
    )
    y = 434
    for label, cb, accent, pulse in items:
        add_button(g, 130, y, 220, 40, label, cb, accent=accent, pulse=pulse)
        y += 46


def draw_garage(g):
    """Гараж-витрина: подиум, псевдо-3D поворот, характеристики, NOS, прокачка."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    for i in range(4):
        cv.create_rectangle(0, i * 90, WIDTH, (i + 1) * 90,
                            fill=_blend(COL_BG, COL_PANEL_D, 0.25 + i * 0.12),
                            outline="")
    txt(cv, 20, 34, t("garage"), 22, COL_ACCENT, anchor="w")
    _coins_panel(g, 330, 14)
    car = CARS[g.shop_index]
    glow = 120 + int(math.sin(g.ui_time * 2.5) * 8)
    cv.create_oval(240 - glow, 400 - 26, 240 + glow, 400 + 26,
                   fill=COL_ACCENT, outline="", stipple="gray25")
    cv.create_oval(240 - 104, 400 - 16, 240 + 104, 400 + 16,
                   fill=COL_PANEL, outline=COL_SHADOW, width=3)
    cv.create_oval(240 - 88, 400 - 10, 240 + 88, 400 + 10,
                   fill=COL_PANEL_D, outline="")
    scale_x = 0.35 + 0.65 * abs(math.sin(g.ui_time * 1.4))
    cx = 240 + g.gar_off
    cv.create_oval(cx - 60, 392, cx + 60, 402, fill=COL_SHADOW, outline="")
    draw_sprite(cv, cx, 396, car.sprite, 7, car.color, scale_x=scale_x,
                stripe=car.stripe)
    if g.buy_fx > 0:
        from game import effects
        effects.draw_particles(g)
    owned = car.id in g.save.data["owned"]
    txt(cv, 240, 452, car.name, 18, COL_ACCENT if owned else COL_TEXT)
    price = "" if owned else " · %d %s" % (car.price, t("coins"))
    txt(cv, 240, 474, "%s%s · %s" % (t(CLASS_KEYS[car.cls]).upper(), price,
                                     t("nos_yes") if car.nos else t("nos_no")),
        10, COL_DIM)
    panel(cv, 40, 496, 400, 130, border=COL_PANEL_D)
    y = 512
    cur = g.car if g.car.id != car.id else None
    for key, fn, col in STAT_ROWS:
        txt(cv, 52, y + 7, t(key), 9, COL_DIM, anchor="w")
        bar(cv, 160, y, 250, 12, fn(car) * g.stat_fill, col)
        if cur is not None:
            # Метка-призрак: уровень той же характеристики текущей машины
            gx = 160 + 250 * max(0.0, min(1.0, fn(cur)))
            cv.create_rectangle(gx - 1, y - 3, gx + 1, y + 15,
                                fill=COL_TEXT, outline="")
        y += 23
    add_button(g, 24, 340, 52, 44, "◀", lambda: g.change_car(-1))
    add_button(g, 404, 340, 52, 44, "▶", lambda: g.change_car(1))
    for i, cid in enumerate(CAR_IDS):
        dx = 240 - (len(CAR_IDS) - 1) * 5 + i * 10
        if i == g.shop_index:
            cv.create_rectangle(dx - 3, 648, dx + 3, 656, fill=COL_ACCENT,
                                outline="")
        elif cid in g.save.data["owned"]:
            cv.create_rectangle(dx - 1, 650, dx + 1, 654, fill=COL_GOOD,
                                outline="")
        else:
            cv.create_rectangle(dx - 1, 650, dx + 1, 654, outline=COL_DIM)
    label, enabled = purchase_label(g.save, car)
    add_button(g, 150, 672, 140, 36, label, g.buy_click, accent=enabled,
               enabled=enabled)
    add_button(g, 302, 672, 90, 36, t("tune"), lambda: g.set_state("tune"),
               enabled=owned)
    add_button(g, 16, 672, 110, 36, t("menu"), lambda: g.set_state("menu"))
    if g.gar_banner_t > 0:
        col = COL_ACCENT if int(g.ui_time * 6) % 2 else COL_TEXT
        txt(cv, 240, 300, g.gar_banner, 18, col)


def draw_tracks(g):
    """Выбор режима, трассы и погоды; звёзды пригодности класса машины."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 20, 30, t("tracks"), 20, COL_ACCENT, anchor="w")
    _coins_panel(g, 330, 14)
    mode = g.save.data["selected_mode"]
    xs = (16, 172, 328)
    for i, m in enumerate(MODES):
        add_button(g, xs[i], 52, 136, 30, t(MODE_KEYS[m]),
                   lambda mm=m: g.set_mode(mm), accent=(m == mode), size=10)
    for i, tr in enumerate(TRACKS):
        col_i, row = i % 2, i // 2
        x = 14 + col_i * 234
        y = 88 + row * 64
        sel = i == g.save.data["selected_track"]
        border = COL_ACCENT if sel else COL_PANEL
        cv.create_rectangle(x + 2, y + 2, x + 224, y + 60, fill=COL_SHADOW,
                            outline="")
        cv.create_rectangle(x, y, x + 222, y + 58, fill=COL_PANEL,
                            outline=border, width=2 if sel else 1)
        if sel and int(g.ui_time * 3) % 2:
            cv.create_rectangle(x - 3, y - 3, x + 225, y + 61,
                                outline=COL_TEXT, width=1)
        txt(cv, x + 10, y + 14, t("track_" + tr.id), 10,
            COL_ACCENT if sel else COL_TEXT, anchor="w")
        txt(cv, x + 212, y + 14, _stars(tr.stars), 8, COL_ACCENT, anchor="e")
        laps_info = (t("laps_l", tr.laps) if tr.laps else t("open_track"))
        txt(cv, x + 10, y + 30, "%s · %s" % (t("surf_" + tr.surf), laps_info),
            8, COL_DIM, anchor="w")
        s = tr.suit.get(g.car.cls, 2)
        txt(cv, x + 212, y + 30, _stars3(s), 8,
            COL_GOOD if s >= 2 else COL_DANGER, anchor="e")
        wid = g.save.data["weathers"].get(tr.id, tr.weathers[0])
        txt(cv, x + 10, y + 46, "%s: %s" % (t("weather"), weather_name(wid)),
            8, COL_GOOD, anchor="w")
        g.buttons.append((x, y, 222, 58, lambda idx=i: g.select_track(idx)))
    tr = TRACKS[g.save.data["selected_track"]]
    wid = g.save.data["weathers"].get(tr.id, tr.weathers[0])
    add_button(g, 90, 548, 300, 28,
               "%s: %s ▸" % (t("weather"), weather_name(wid)),
               g.cycle_weather, size=10)
    add_button(g, 130, 584, 220, 42, t("go"), g.start_race, accent=True,
               pulse=True)
    add_button(g, 16, 634, 110, 34, t("menu"), lambda: g.set_state("menu"))
    txt(cv, 240, 656, t("suit_hint"), 8, COL_DIM)
    txt(cv, 240, 676, t("key_esc_cancel"), 8, COL_DIM)


def draw_settings(g):
    """Настройки: чувствительность, язык, управление."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 240, 44, t("settings_title"), 24, COL_ACCENT)
    sens = g.save.data["sensitivity"]
    panel(cv, 60, 96, 360, 116, border=COL_PANEL_D)
    txt(cv, 240, 122, t("sensitivity"), 11, COL_TEXT)
    txt(cv, 240, 148, "x%.2f" % sens, 18, COL_ACCENT)
    bar(cv, 100, 168, 280, 12, (sens - 0.5) / 1.5, COL_GOOD)
    add_button(g, 100, 186, 60, 30, "−", lambda: g.change_sens(-0.25), size=12)
    add_button(g, 320, 186, 60, 30, "+", lambda: g.change_sens(0.25), size=12)
    panel(cv, 60, 228, 360, 74, border=COL_PANEL_D)
    txt(cv, 240, 250, t("language"), 11, COL_TEXT)
    add_button(g, 110, 266, 110, 28, "RU",
               lambda: g.set_lang_click("ru"),
               accent=(g.save.data.get("lang") == "ru"), size=11)
    add_button(g, 260, 266, 110, 28, "EN",
               lambda: g.set_lang_click("en"),
               accent=(g.save.data.get("lang") == "en"), size=11)
    panel(cv, 60, 318, 360, 178, border=COL_PANEL_D)
    txt(cv, 240, 338, t("controls"), 11, COL_TEXT)
    y = 360
    for act in ACTIONS:
        txt(cv, 76, y + 8, t("act_" + act), 9, COL_DIM, anchor="w")
        txt(cv, 404, y + 8, bind_label(g.save, act), 9, COL_ACCENT, anchor="e")
        y += 22
    txt(cv, 240, 478, t("key_esc_cancel"), 8, COL_DIM)
    add_button(g, 130, 512, 220, 40, t("keys_title"),
               lambda: g.set_state("keys"))
    add_button(g, 130, 562, 220, 40, t("menu"), lambda: g.set_state("menu"),
               accent=True)


def draw_keys(g):
    """Переназначение клавиш: список действий с текущими привязками."""
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 240, 40, t("keys_title"), 22, COL_ACCENT)
    y = 78
    for act in ACTIONS:
        panel(cv, 60, y, 360, 50, border=COL_PANEL_D)
        txt(cv, 76, y + 25, t("act_" + act), 12, COL_TEXT, anchor="w")
        add_button(g, 280, y + 10, 124, 30, bind_label(g.save, act),
                   lambda a=act: g.start_capture(a), size=10)
        y += 60
    add_button(g, 130, y + 10, 220, 40, t("key_reset"), g.reset_keys)
    add_button(g, 130, y + 62, 220, 40, t("back"),
               lambda: g.set_state("settings"), accent=True)
    if g.capture_action:
        dim(cv, "gray50")
        panel(cv, 90, 280, 300, 130)
        txt(cv, 240, 322, t("press_key"), 15, COL_ACCENT)
        txt(cv, 240, 358, t("key_esc_cancel"), 9, COL_DIM)


def draw_hud(g):
    """Игровой HUD: очки, монеты, кузов, NOS, поломка, пит-стоп, спидометр."""
    cv = g.canvas
    panel(cv, 10, 10, 158, 56)
    cv.create_rectangle(10, 10, 168, 14, fill=COL_ACCENT, outline="")
    cv.create_rectangle(18, 20, 26, 28, fill="#ffcd75", outline="#b8860b")
    txt(cv, 32, 26, t("score"), 9, COL_DIM, anchor="w")
    txt(cv, 20, 48, "%d" % int(g.display_score), 18, COL_TEXT, anchor="w")
    if g.mult > 1.05:
        txt(cv, 158, 48, "x%.1f" % g.mult, 11, COL_ACCENT, anchor="e")
    panel(cv, 320, 10, 150, 40)
    cv.create_rectangle(320, 10, 470, 14, fill=COL_ACCENT, outline="")
    cv.create_rectangle(328, 22, 336, 30, fill="#ffcd75", outline="#b8860b")
    txt(cv, 342, 24, t("coins"), 9, COL_DIM, anchor="w")
    txt(cv, 330, 40, "+%d" % g.run_coins, 14, COL_ACCENT, anchor="w")
    hcol = COL_GOOD if g.health > 50 else (COL_ACCENT if g.health > 25
                                           else COL_DANGER)
    txt(cv, 20, 80, t("body"), 8, COL_DIM, anchor="w")
    bar(cv, 70, 74, 98, 12, g.health / HEALTH_MAX, hcol)
    if g.car.nos:
        ncol = COL_GOOD if not g.nos_active else COL_ACCENT
        txt(cv, 20, 100, t("nos"), 8, COL_DIM, anchor="w")
        bar(cv, 70, 94, 98, 12, g.nos / NOS_MAX, ncol)
    else:
        txt(cv, 20, 100, t("nos_no"), 8, COL_DIM, anchor="w")
    if g.broken:
        col = COL_DANGER if int(g.ui_time * 4) % 2 else COL_TEXT
        txt(cv, 240, 78, t("hud_broken"), 13, col)
    if g.pitting:
        txt(cv, 240, 102, "%s %.1f" % (t("pit_enter"), g.pit_t), 12,
            COL_ACCENT)
    if g.mode == "time":
        col = COL_DANGER if (g.time_left < 10 and int(g.ui_time * 4) % 2) \
            else COL_TEXT
        txt(cv, 240, 34, "%s: %.1f" % (t("time_left"), max(0.0, g.time_left)),
            18, col)
    elif g.mode == MODE_RACE:
        pos = player_position(g)
        total = len(g.rivals) + 1
        txt(cv, 240, 30, "%s %d/%d" % (t("result_pos"), pos, total), 15,
            COL_ACCENT if pos <= 3 else COL_TEXT)
        txt(cv, 240, 52, t("lap", min(g.lap + 1, RACE_LAPS), RACE_LAPS), 10,
            COL_DIM)
        rows = standings(g)[:4]
        panel(cv, 322, 56, 148, 28 + 18 * len(rows))
        txt(cv, 396, 68, t("race_results"), 8, COL_DIM)
        for i, (d, name, color, is_me) in enumerate(rows):
            y = 84 + i * 18
            cv.create_rectangle(330, y - 5, 337, y + 2, fill=color, outline="")
            txt(cv, 344, y - 1, "%d. %s" % (i + 1, name), 9,
                COL_ACCENT if is_me else COL_TEXT, anchor="w")
    else:
        txt(cv, 240, 34, "%s: %d %s" % (t("result_dist"), int(g.dist / 10),
                                        t("m_unit")), 12, COL_TEXT)
        key = "%s_%s" % (g.mode, g.track.id)
        txt(cv, 240, 54, "%s: %d" % (t("record"), g.save.best(key)), 9,
            COL_DIM)
    draw_speedometer(g)
    txt(cv, 84, 690, t("hud_esc"), 8, COL_DIM)


def draw_pause(g):
    """Пауза поверх затемнённой игры."""
    cv = g.canvas
    dim(cv, "gray50")
    panel(cv, 110, 230, 260, 250)
    txt(cv, 240, 268, t("pause"), 24, COL_ACCENT)
    add_button(g, 140, 300, 200, 40, t("resume"), g.resume_game, accent=True)
    add_button(g, 140, 350, 200, 40, t("restart"), g.start_race)
    add_button(g, 140, 400, 200, 40, t("to_menu"), g.go_menu)
    txt(cv, 240, 458, t("press_esc_p"), 9, COL_DIM)


def draw_over(g):
    """Итоги заезда: очки, награды, таблица, итоги кампании."""
    cv = g.canvas
    res = g.results or {}
    dim(cv, "gray75")
    # Анимация появления: панель всплывает снизу и «дозревает»
    k = g.over_t
    dy = int((1.0 - k) * 40)
    panel(cv, 70, 110 + dy, 340, 570)
    cv.create_rectangle(70, 110 + dy, 410, 118 + dy, fill=COL_ACCENT,
                        outline="")
    reason = res.get("reason", "wreck")
    if reason == "wreck":
        title, tcol = t("wreck"), COL_DANGER
    elif reason == "time":
        title, tcol = t("time_out"), COL_ACCENT
    else:
        pos = res.get("pos")
        title = t("finished") if not pos else \
            "%s · %s %d" % (t("finished"), t("result_pos"), pos)
        tcol = COL_ACCENT if (pos or 99) <= 3 else COL_TEXT
    txt(cv, 240, 150 + dy, title, 20, tcol)
    txt(cv, 240, 188 + dy, t("result_score"), 10, COL_DIM)
    txt(cv, 240, 216 + dy, "%d" % res.get("score", 0), 26, COL_TEXT)
    txt(cv, 240, 248 + dy, "%s: %d %s" % (t("result_dist"), res.get("dist", 0),
                                          t("m_unit")), 11, COL_DIM)
    txt(cv, 240, 272 + dy, "%s: +%d" % (t("result_coins"), res.get("coins", 0)),
        13, COL_ACCENT)
    prev_rec = res.get("prev_record")
    if res.get("record"):
        if int(g.ui_time * 3) % 2:
            txt(cv, 240, 298 + dy, t("new_record"), 13, COL_GOOD)
    elif prev_rec is not None:
        delta = prev_rec - res.get("score", 0)
        txt(cv, 240, 298 + dy, "%s: %d (+%d)" % (t("record"), prev_rec, delta),
            10, COL_DIM)
    y = 322 + dy
    if res.get("standings"):
        txt(cv, 240, y, t("race_results"), 10, COL_DIM)
        y += 22
        for i, (d, name, color, is_me) in enumerate(res["standings"]):
            cv.create_rectangle(120, y - 6, 128, y + 2, fill=color, outline="")
            txt(cv, 140, y - 2, "%d. %s" % (i + 1, name), 11,
                COL_ACCENT if is_me else COL_TEXT, anchor="w")
            y += 20
    camp = res.get("campaign_reward")
    if res.get("campaign") and camp is not None:
        y = max(y + 14, 412 + dy)
        txt(cv, 240, y, t("finished") if camp["won"] else t("race_lost"), 13,
            COL_GOOD if camp["won"] else COL_DANGER)
        if camp["won"]:
            txt(cv, 240, y + 24, t("reward", camp["coins"], camp["tpl"]), 11,
                COL_ACCENT, width=180)
            if camp["bonus"]:
                txt(cv, 240, y + 46, t("bonus_tpl", camp["bonus"]), 10,
                    COL_GOOD)
    add_button(g, 100, 620 + dy, 130, 42,
               t("skip") if (res.get("campaign") and camp and camp["won"])
               else t("again"),
               g.campaign_next if (res.get("campaign") and camp
                                   and camp["won"]) else g.start_race,
               accent=True)
    add_button(g, 250, 620 + dy, 130, 42, t("to_menu"), g.go_menu)
