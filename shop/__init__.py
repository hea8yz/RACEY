"""Логика магазина: покупка и выбор машин."""

from cars import CARS


def purchase_label(save, car):
    owned = save.data["owned"]
    if car.id in owned:
        return ("ВЫБРАНО", False) if save.data["selected_car"] == car.id else ("ВЫБРАТЬ ЭТУ", True)
    return ("КУПИТЬ ЗА %d" % car.price, save.data["coins"] >= car.price)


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
