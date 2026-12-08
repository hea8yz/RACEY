"""
Точка входа RACEY v2.0: создаёт окно, запускает игру, при сбое показывает
сообщение об ошибке вместо молчаливого чёрного экрана и пишет racey_error.log.

Пакетная структура:
    main.py          — запуск
    game/            — движок, константы, эффекты, кампания, локализация
    ui/              — экраны, виджеты, спидометр, катсцены
    cars/            — каталог машин и пиксельные спрайты
    tracks/          — трассы и погода
    shop/            — логика магазина
    saves/           — JSON-сохранения с миграцией
"""

import os
import traceback
import tkinter as tk
import tkinter.messagebox as mb

from game.constants import HEIGHT, VERSION, WIDTH


def _error_log_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "racey_error.log")


def _show_fatal(title, message):
    """Последняя надежда: показать ошибку игроку любым доступным способом."""
    try:
        with open(_error_log_path(), "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
    except OSError:
        pass
    try:
        root = tk.Tk()
        root.withdraw()
        mb.showerror(title, message)
    except Exception:
        print("%s: %s" % (title, message))
        traceback.print_exc()


def main():
    from game.localize import t
    from game.engine import Game
    try:
        root = tk.Tk()
        root.title("RACEY v%s" % VERSION)
        # Окно по центру экрана
        root.update_idletasks()
        if hasattr(root, "winfo_screenwidth"):
            sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
            root.geometry("%dx%d+%d+%d" % (WIDTH, HEIGHT,
                                           max(0, (sw - WIDTH) // 2),
                                           max(0, (sh - HEIGHT) // 2)))
        else:
            root.geometry("%dx%d" % (WIDTH, HEIGHT))
        root.resizable(False, False)
        Game(root)
        root.mainloop()
    except Exception:
        _show_fatal(t("err_title"), t("err_msg"))


if __name__ == "__main__":
    main()
