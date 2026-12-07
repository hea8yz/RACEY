"""Логика магазина: покупка и выбор машин."""

from cars import CARS
from game.localize import t


def purchase_label(save, car):
    owned = save.data["owned"]
    if car.id in owned:
        if save.data["selected_car"] == car.id:
            return t("selected_car"), False
        return t("select_car"), True
    return t("buy_for", car.price), save.data["coins"] >= car.price


def shop_action(save, shop_index):
    """Возвращает 'bought' | 'selected' | 'poor' | None."""
    car = CARS[shop_index]
    owned = save.data["owned"]
    if car.id in owned:
        if save.data["selected_car"] != car.id:
            save.data["selected_car"] = car.id
            save.save()
            return "selected"
        return None
    if save.data["coins"] >= car.price:
        save.data["coins"] -= car.price
        owned.append(car.id)
        save.data["selected_car"] = car.id
        save.save()
        return "bought"
    return "poor"
