"""Хаб кампании: главы, заезды, статусы, награды."""

from game import campaign, story
from game.constants import (COL_ACCENT, COL_BG, COL_DIM, COL_GOOD,
                            COL_PANEL, COL_PANEL_D, COL_TEXT, HEIGHT,
                            WIDTH)
from game.localize import t
from ui.cutscene import draw_portrait
from ui.widgets import add_button, panel, txt


def _status_color(status):
    if status == "done":
        return COL_GOOD
    if status == "current":
        return COL_ACCENT
    return COL_DIM


def draw_story(g):
    cv = g.canvas
    cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill=COL_BG, outline="")
    txt(cv, 20, 30, t("story_title"), 20, COL_ACCENT, anchor="w")
    panel(cv, 240, 12, 226, 36)
    txt(cv, 250, 24, "%s: %d" % (t("coins"), g.save.data["coins"]), 10,
        COL_ACCENT, anchor="w")
    txt(cv, 250, 40, "%s: %d" % (t("templates"), g.save.data["templates"]), 10,
        COL_GOOD, anchor="w")

    sel = max(0, min(len(story.CHAPTERS) - 1, g.story_sel))
    cur = campaign.current(g.save)

    # Список глав
    y = 58
    for i, ch in enumerate(story.CHAPTERS):
        status = campaign.event_status(g.save, i, 0)
        if status == "current" and cur and cur[0] == i:
            first_cur = True
        else:
            first_cur = campaign.is_done(g.save, i, 0)
        border = COL_ACCENT if i == sel else COL_PANEL
        fill = COL_PANEL if (first_cur or i <= sel) else COL_PANEL_D
        cv.create_rectangle(20, y, 180, y + 44, fill=fill, outline=border, width=2)
        g.buttons.append((20, y, 160, 44, lambda idx=i: g.select_chapter(idx)))
        col = COL_TEXT if i <= sel else COL_DIM
        txt(cv, 30, y + 14, t("chapter", i + 1), 10, _status_color(
            "current" if (cur and cur[0] == i and not cur_ch_done(g, i)) else
            ("done" if campaign.is_done(g.save, i, 0) else "locked")), anchor="w")
        txt(cv, 30, y + 32, t(ch["key"] + "_t"), 11, col, anchor="w", width=112)
        # Портрет соперника главы
        spec = story.rival(ch["rival"])["portrait"]
        if i <= sel:
            draw_portrait(cv, 150, y + 4, spec, 3)
        y += 52

    # События выбранной главы
    ch = story.CHAPTERS[sel]
    panel(cv, 200, 58, 266, 300, border=COL_PANEL_D)
    ey = 74
    for ei, ev in enumerate(ch["events"]):
        status = campaign.event_status(g.save, sel, ei)
        col = _status_color(status)
        txt(cv, 214, ey, t(ev["title"]), 11, col, anchor="w", width=156)
        txt(cv, 214, ey + 16, t("reward", ev["reward"]["coins"], ev["reward"]["tpl"]),
            8, COL_DIM, anchor="w", width=156)
        if ev.get("bonus_tpl"):
            txt(cv, 214, ey + 30, t("obj_clean", ev["bonus_tpl"]), 8,
                COL_GOOD, anchor="w", width=156)
        if status == "current":
            add_button(g, 380, ey + 2, 74, 26, t("go"),
                       lambda c=sel, e=ei: g.launch_campaign_event(c, e),
                       accent=True, pulse=True, size=9)
        elif status == "done":
            txt(cv, 452, ey + 10, "✓", 14, COL_GOOD)
        else:
            txt(cv, 452, ey + 10, "×", 14, COL_DIM)
        ey += 46

    # Подсказка / финал
    if cur is None:
        panel(cv, 200, 380, 266, 60)
        txt(cv, 333, 410, t("campaign_done"), 13, COL_GOOD)
    else:
        panel(cv, 200, 380, 266, 60, border=COL_PANEL_D)
        obj = "obj_win" if cur[3]["type"] == "race1" else "obj_dist"
        txt(cv, 214, 398, t("objective", t(obj)), 9, COL_TEXT, anchor="w", width=240)
        txt(cv, 214, 418, t(ch["key"] + "_t") + " · " + t(cur[3]["title"]),
            9, COL_ACCENT, anchor="w", width=240)
    add_button(g, 130, 610, 220, 40, t("back"), lambda: g.set_state("menu"),
               accent=True)


def cur_ch_done(g, ci):
    """Все события главы ci пройдены?"""
    return all(campaign.is_done(g.save, ci, ei)
               for ei in range(len(story.CHAPTERS[ci]["events"])))
