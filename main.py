"""
Точка входа RACEY: создаёт окно и запускает игровой цикл.

Пакетная структура:
    main.py          — запуск
    game/            — движок, константы, эффекты, ИИ-соперники
    ui/              — экраны, виджеты, спидометр
    cars/            — каталог машин и пиксельные спрайты
    tracks/          — трассы и погода
    shop/            — логика магазина
    saves/           — JSON-сохранения с миграцией
"""

import tkinter as tk

from game.engine import Game


def main():
    root = tk.Tk()
    root.title("RACEY v1.0")
    root.geometry("480x720")
    root.resizable(False, False)
    Game(root)
    root.mainloop()


if __name__ == "__main__":
    main()
