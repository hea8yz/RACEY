"""
Состояние и правила кампании: прогресс, запуск заездов, награды.

Прогресс хранится в save.data["campaign"] = {"ch": int, "ev": int, "done": bool}.
ch/ev указывают на следующий непройденный заезд.
"""

from game import story


def prog(save):
    p = save.data.get("campaign")
    if not isinstance(p, dict):
        p = {"ch": 0, "ev": 0, "done": False}
    ch = max(0, min(len(story.CHAPTERS) - 1, int(p.get("ch", 0))))
    ei = max(0, int(p.get("ev", 0)))
    ci = story.chapter(ch)
    if ei >= len(ci["events"]):
        ch += 1
        ei = 0
        if ch >= len(story.CHAPTERS):
            return {"ch": len(story.CHAPTERS) - 1,
                    "ev": len(story.CHAPTERS[-1]["events"]) - 1, "done": True}
    done = bool(p.get("done")) or ch >= len(story.CHAPTERS)
    return {"ch": ch, "ev": ei, "done": done}


def current(save):
    """(индекс_главы, индекс_заезда, глава, заезд) или None, если всё пройдено."""
    p = prog(save)
    if p["done"]:
        return None
    ch = story.chapter(p["ch"])
    return p["ch"], p["ev"], ch, story.event(p["ch"], p["ev"])


def is_done(save, ci, ei):
    p = prog(save)
    if p["done"]:
        return True
    return (ci, ei) < (p["ch"], p["ev"])


def is_current(save, ci, ei):
    p = prog(save)
    return not p["done"] and (p["ch"], p["ev"]) == (ci, ei)


def event_status(save, ci, ei):
    """'done' | 'current' | 'locked'."""
    if is_done(save, ci, ei):
        return "done"
    if is_current(save, ci, ei):
        return "current"
    return "locked"


def complete(save, ci, ei, won, clean):
    """
    Завершение заезда: награды, продвижение прогресса.
    Возвращает {"won", "clean", "coins", "tpl", "bonus"}.
    """
    ev = story.event(ci, ei)
    coins = tpl = bonus = 0
    if won:
        coins = ev["reward"]["coins"]
        tpl = ev["reward"]["tpl"]
        save.data["coins"] += coins
        save.data["templates"] += tpl
        if clean and ev.get("bonus_tpl"):
            bonus = ev["bonus_tpl"]
            save.data["templates"] += bonus
    p = prog(save)
    if won and not p["done"] and (p["ch"], p["ev"]) == (ci, ei):
        ei2 = ei + 1
        ch2 = ci
        if ei2 >= len(story.CHAPTERS[ci]["events"]):
            ch2, ei2 = ci + 1, 0
        if ch2 >= len(story.CHAPTERS):
            save.data["campaign"] = {"ch": ci, "ev": ei, "done": True}
        else:
            save.data["campaign"] = {"ch": ch2, "ev": ei2, "done": False}
    save.save()
    return {"won": won, "clean": clean and won,
            "coins": coins, "tpl": tpl, "bonus": bonus}
