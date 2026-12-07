"""Каталог машин: класс Car и список из 16 машин.

Характеристики:
    power     — максимальная скорость, px/s (км/ч = power * 0.36)
    accel     — разгон, px/s²
    brake     — торможение, px/s²
    grip      — сцепление (множитель к сцеплению погоды/трассы)
    handling  — скорость бокового руления, px/s
Цена растёт с классом: хэтчбеки дешёвые и медленные, суперкары и болид — дорогие.
"""

from cars.sprites import SPRITES


class Car:
    def __init__(self, cid, name, cls, price, power, accel, brake, grip,
                 handling, color, sprite, desc="", stripe=False):
        self.id = cid
        self.name = name
        self.cls = cls
        self.price = price
        self.power = power
        self.accel = accel
        self.brake = brake
        self.grip = grip
        self.handling = handling
        self.color = color
        self.sprite = SPRITES[sprite]
        self.desc = desc
        self.stripe = stripe

    @property
    def w(self):
        return self.sprite[0] * 3

    @property
    def h(self):
        return self.sprite[1] * 3

    @property
    def kmh(self):
        return int(self.power * 0.36)


CARS = [
    Car("pico", "ПИКО", "Хэтчбек", 0, 255, 120, 300, 0.90, 250,
        "#63c74d", "hatch", "Первый автомобиль каждого гонщика"),
    Car("vektor", "ВЕКТОР", "Хэтчбек", 350, 275, 135, 310, 0.95, 270,
        "#a8e05f", "hatch_s", "Злой хэтч со спойлером", stripe=True),
    Car("travian", "ТРАВИАН", "Фургон", 450, 250, 95, 280, 0.85, 160,
        "#b86f50", "van", "Медленный, но неубиваемый"),
    Car("bison", "БИСОН", "Пикап", 600, 290, 105, 290, 0.85, 170,
        "#5b6ee1", "pickup", "Тянет как поезд"),
    Car("kruzer", "КРУЗЕР", "Внедорожник", 750, 285, 110, 300, 0.80, 180,
        "#d9a066", "suv", "Король обочины и бездорожья"),
    Car("retro", "РЕТРО 58", "Классика", 800, 300, 115, 300, 0.90, 200,
        "#57cc99", "classic", "Хром, этика и слава"),
    Car("golden", "ГОЛДЕН", "Седан", 900, 310, 120, 320, 0.95, 210,
        "#ffcd75", "sedan", "Бизнес-класс на каждый день"),
    Car("bulldog", "БУЛЬДОГ", "Багги", 1000, 320, 150, 320, 1.00, 290,
        "#feae34", "buggy", "Цепкий и лёгкий"),
    Car("vulkan", "ВУЛКАН", "Маслкар", 1400, 370, 145, 330, 0.85, 195,
        "#e43b44", "muscle", "Мощь без тормозов", stripe=True),
    Car("reaptor", "РЭПТОР", "Маслкар", 1700, 385, 160, 340, 0.90, 205,
        "#b55088", "muscle_s", "Хищник с двумя полосами", stripe=True),
    Car("kvarts", "КВАРЦ", "Спорткар", 2000, 400, 165, 350, 1.00, 240,
        "#f4f4f4", "sport", "Скорость и контроль"),
    Car("neuro", "НЕЙРО", "Спорткар", 2400, 410, 175, 360, 1.05, 250,
        "#2ce8f5", "sport_s", "Киберспорт на колёсах", stripe=True),
    Car("zenith", "ЗЕНИТ GT", "Спорткар", 2800, 420, 180, 370, 1.05, 255,
        "#2f5fd0", "sport_s", "Турбо-ледокол", stripe=True),
    Car("phantom", "ФАНТОМ", "Суперкар", 3600, 445, 195, 380, 1.10, 270,
        "#c0c8d8", "super", "Призрак среди трафика"),
    Car("kometa", "КОМЕТА", "Суперкар", 4200, 455, 205, 390, 1.10, 280,
        "#ff2e63", "super_s", "Свет с гудроновым следом", stripe=True),
    Car("apex_f1", "АПЕКС Ф1", "Болид", 6000, 480, 215, 400, 1.15, 300,
        "#f4f4f4", "f1", "Абсолютное оружие трека"),
]

CAR_IDS = [c.id for c in CARS]
CAR_BY_ID = {c.id: c for c in CARS}

# Машины и цвета трафика (приглушённые, чтобы не спорили с игроком)
TRAFFIC_IDS = ["hatch", "sedan", "van", "pickup", "muscle"]
TRAFFIC_COLORS = ["#7d8aa0", "#9a4f5f", "#4e6e8e", "#7a6a56", "#5b6e5b"]


def get_car(cid):
    return CAR_BY_ID.get(cid, CARS[0])
