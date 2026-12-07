"""Экран прокачки деталей: уровни, стоимость (монеты + шаблоны), прирост."""

from cars import CARS
from game import tuning
from game.constants import (COL_ACCENT, COL_BG, COL_DANGER, COL_DIM, COL_GOOD,
                            COL_PANEL, COL_PANEL_D, COL_SHADOW, COL_TEXT,
                            HEIGHT, WIDTH, TUNE_LEVELS)
from game.localize import t
from ui.widgets import add_button, bar, panel, txt

PART_COLORS = {
    "engine": COL_DANGER, "accel": COL_ACCENT, "brake": COL_GOOD,
    "grip": "#63c74d", "handling": "#2ce8f5",
}


def _res_panel(g, y=52):
    cv = g.canvas
    panel(cv, 20, y, 210, 30)
    txt(cv, 30, y + 15, "%s: %d" % (t("coins"), g.save.data["coins"]), 11,
        COL_ACCENT, anchor="w")
    panel(cv, 250, y, 210, 30)
    txt(cv, 260, y + 15, "%s: %d" % (t("templates"), g.save.data["templates"]),
        11, COL_GOOD, anchor="w")


def draw_tune(g):
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 20, 30, t("tune_title"), 18, COL_ACCENT, anchor="w")
    _res_panel(g)
    car = CARS[g.shop_index]
    owned = car.id in g.save.data["owned"]
    ups = tuning.get_upgrades(g.save, car.id)
    txt(cv, 240, 104, car.name, 14, COL_TEXT)
    y = 130
    for part in tuning.PARTS:
        lvl = ups.get(part, 0)
        cost = tuning.tune_cost(lvl)
        panel(cv, 20, y, 440, 82, border=COL_PANEL_D)
        # Название детали и уровень
        txt(cv, 34, y + 18, t(tuning.PART_KEY_MAP[part]), 12, COL_TEXT, anchor="w")
        for i in range(TUNE_LEVELS):
            x0 = 300 + i * 26
            col = PART_COLORS[part] if i < lvl else COL_PANEL_D
            cv.create_rectangle(x0, y + 10, x0 + 20, y + 26, fill=col,
                                outline=COL_SHADOW)
        # Прирост следующего уровня
        if cost is None:
            txt(cv, 34, y + 44, t("max_level"), 11, COL_ACCENT, anchor="w")
        else:
            pct = int(tuning.TUNE_BONUS[part] * 100)
            txt(cv, 34, y + 44, "+%d%%" % pct, 12, COL_GOOD, anchor="w")
            label = t("tune_cost", cost[0], cost[1])
            can = (g.save.data["coins"] >= cost[0]
                   and g.save.data["templates"] >= cost[1])
            if not owned:
                can = False
            add_button(g, 300, y + 40, 140, 32, t("tune") if can else label,
                       lambda p=part: g.tune_part(p), accent=can and cost is not None,
                       enabled=can, size=11)
            if not can and cost is not None:
                txt(cv, 300 + 70, y + 80, t("need_tpl") if g.save.data["coins"] >= cost[0]
                    else t("not_enough"), 8, COL_DANGER)
        y += 92
    add_button(g, 130, 610, 220, 40, t("back"), lambda: g.set_state("garage"),
               accent=True)
    if g.tune_banner_t > 0:
        col = COL_GOOD if g.tune_ok else COL_DANGER
        if int(g.ui_time * 6) % 2:
            txt(cv, 240, 588, g.tune_banner, 14, col)
    txt(cv, 240, 668, t("tpl_only_campaign"), 9, COL_DIM)
