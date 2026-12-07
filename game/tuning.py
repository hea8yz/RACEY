"""
Прокачка деталей машины: уровни, стоимость (монеты + шаблоны), эффективные характеристики.

Шаблоны деталей можно получить только в кампании. Прокачка хранится в
save.data["upgrades"][car_id][part] = уровень (0..TUNE_LEVELS).
"""

from game.constants import TUNE_BONUS, TUNE_COST, TUNE_LEVELS

PARTS = ("engine", "accel", "brake", "grip", "handling")
PART_KEY_MAP = {"engine": "part_engine", "accel": "part_accel", "brake": "part_brake",
                "grip": "part_grip", "handling": "part_handling"}
STAT_KEY_MAP = {"engine": "stat_power", "accel": "stat_accel", "brake": "stat_brake",
                "grip": "stat_grip", "handling": "stat_handling"}


class TunedCar:
    """Копия машины с прокачанными характеристиками."""

    def __init__(self, car, ups):
        self.src = car
        self.id = car.id
        self.name = car.name
        self.cls = car.cls
        self.price = car.price
        self.nos = car.nos
        self.color = car.color
        self.sprite = car.sprite
        self.desc = getattr(car, "desc", "")
        self.stripe = car.stripe
        lvl = ups.get
        self.power = car.power * (1.0 + TUNE_BONUS["engine"] * lvl("engine", 0))
        self.accel = car.accel * (1.0 + TUNE_BONUS["accel"] * lvl("accel", 0))
        self.brake = car.brake * (1.0 + TUNE_BONUS["brake"] * lvl("brake", 0))
        self.grip = car.grip * (1.0 + TUNE_BONUS["grip"] * lvl("grip", 0))
        self.handling = car.handling * (1.0 + TUNE_BONUS["handling"] * lvl("handling", 0))

    @property
    def w(self):
        return self.src.w

    @property
    def h(self):
        return self.src.h

    @property
    def kmh(self):
        return int(self.power * 0.36)


def get_upgrades(save, cid):
    """Словарь {part: уровень} для машины; отсутствующие детали = 0."""
    raw = save.data.get("upgrades", {}).get(cid, {})
    if not isinstance(raw, dict):
        return {}
    out = {}
    for part in PARTS:
        try:
            lvl = int(raw.get(part, 0))
        except (TypeError, ValueError):
            lvl = 0
        out[part] = max(0, min(TUNE_LEVELS, lvl))
    return out


def eff_car(car, ups):
    """Машина с прокачанными характеристиками (для физики и HUD)."""
    return TunedCar(car, ups)


def tune_level(save, cid, part):
    return get_upgrades(save, cid).get(part, 0)


def tune_cost(lvl):
    """Стоимость перехода на уровень lvl+1: (монеты, шаблоны) или None."""
    return TUNE_COST.get(lvl + 1) if lvl < TUNE_LEVELS else None


def apply_tune(save, cid, part):
    """
    Покупка следующего уровня детали.
    Возвращает 'bought' | 'poor' | 'need_tpl' | 'max'.
    """
    lvl = tune_level(save, cid, part)
    cost = tune_cost(lvl)
    if cost is None:
        return "max"
    coins, tpl = cost
    if save.data["coins"] < coins:
        return "poor"
    if save.data["templates"] < tpl:
        return "need_tpl"
    save.data["coins"] -= coins
    save.data["templates"] -= tpl
    ups = save.data.setdefault("upgrades", {})
    car_ups = ups.setdefault(cid, {})
    car_ups[part] = lvl + 1
    save.save()
    return "bought"
