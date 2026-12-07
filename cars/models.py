"""
Каталог машин RACEY v2.0: реальные модели в 6 классах.

Характеристики:
    power     — максимальная скорость, px/s (км/ч = power * 0.36)
    accel     — разгон, px/s²
    brake     — торможение, px/s²
    grip      — сцепление (множитель к сцеплению погоды/трассы)
    handling  — скорость бокового руления, px/s
    nos       — есть ли баллон закиси азота (спорткары, маслкары, суперкары)

Соотношения близки к реальным: хэтчбеки дешёвые и медленные, суперкары
быстрые и дорогие, внедорожники тянут на грунте, но не на шоссе.
"""

from cars.sprites import SPRITES


class Car:
    def __init__(self, cid, name, cls, price, power, accel, brake, grip,
                 handling, color, sprite, nos=False, stripe=False):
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
        self.nos = nos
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
    # --- Хэтчбеки: дёшево, юрко, без NOS ---
    Car("golf", "VW Golf GTI", "hatch", 0, 280, 130, 310, 0.95, 260,
        "#63c74d", "hatch"),
    Car("clio", "Renault Clio RS", "hatch", 400, 300, 140, 315, 1.00, 275,
        "#ffcd75", "hatch_s", stripe=True),
    Car("civic", "Honda Civic Type R", "hatch", 900, 320, 150, 320, 1.05, 290,
        "#e43b44", "hatch_s"),
    # --- Седаны: комфортный баланс ---
    Car("camry", "Toyota Camry", "sedan", 700, 300, 120, 320, 0.95, 215,
        "#f4f4f4", "sedan"),
    Car("m5", "BMW M5", "sedan", 1600, 370, 160, 340, 0.95, 225,
        "#2f5fd0", "sedan", stripe=True),
    Car("e63", "Mercedes-AMG E63", "sedan", 1800, 380, 165, 345, 0.95, 230,
        "#9a9aa8", "sedan", stripe=True),
    # --- Спорткары: NOS, цепкость ---
    Car("supra", "Toyota Supra", "sport", 1900, 385, 170, 350, 1.05, 245,
        "#feae34", "sport", nos=True),
    Car("nissanz", "Nissan Z", "sport", 2000, 390, 175, 350, 1.05, 250,
        "#b55088", "sport", nos=True, stripe=True),
    Car("vette", "Chevrolet Corvette", "sport", 2400, 410, 180, 360, 1.05, 260,
        "#57cc99", "sport_s", nos=True),
    Car("p911", "Porsche 911", "sport", 2600, 415, 185, 365, 1.10, 265,
        "#f4f4f4", "sport_s", nos=True, stripe=True),
    # --- Маслкары: NOS, мощь, тяжёлый нос ---
    Car("mustang", "Ford Mustang GT", "muscle", 1500, 380, 160, 330, 0.90, 210,
        "#e43b44", "muscle", nos=True),
    Car("camaro", "Chevrolet Camaro SS", "muscle", 1700, 390, 165, 335, 0.90, 215,
        "#ffcd75", "muscle_s", nos=True, stripe=True),
    Car("hellcat", "Dodge Challenger", "muscle", 2200, 415, 170, 340, 0.85, 200,
        "#5b6ee1", "muscle_s", nos=True),
    # --- Суперкары: всё лучшее, за большие деньги ---
    Car("huracan", "Lamborghini Huracán", "super", 3600, 445, 195, 380, 1.10, 270,
        "#c0c8d8", "super", nos=True),
    Car("f488", "Ferrari 488 GTB", "super", 4000, 455, 205, 390, 1.10, 280,
        "#ff2e63", "super_s", nos=True, stripe=True),
    Car("mclaren", "McLaren 720S", "super", 4400, 465, 210, 395, 1.10, 285,
        "#2ce8f5", "super_s", nos=True),
    Car("chiron", "Bugatti Chiron", "super", 6000, 480, 215, 400, 1.15, 300,
        "#3a3a52", "super", nos=True, stripe=True),
    # --- Внедорожники: короли грунта и снега, без NOS ---
    Car("niva", "Lada Niva 4x4", "offroad", 350, 250, 95, 280, 0.85, 170,
        "#c48d5a", "suv"),
    Car("wrangler", "Jeep Wrangler", "offroad", 800, 285, 110, 300, 0.80, 180,
        "#4e6e4e", "suv", stripe=True),
    Car("defender", "Land Rover Defender", "offroad", 1100, 305, 115, 305, 0.85, 190,
        "#7d8aa0", "suv"),
    Car("landcruiser", "Toyota Land Cruiser", "offroad", 1300, 315, 120, 310, 0.85, 195,
        "#b86f50", "suv", stripe=True),
]

CAR_IDS = [c.id for c in CARS]
CAR_BY_ID = {c.id: c for c in CARS}

# Спрайты и цвета трафика (приглушённые, чтобы не спорили с игроком)
TRAFFIC_IDS = ["hatch", "sedan", "van", "pickup", "muscle"]
TRAFFIC_COLORS = ["#7d8aa0", "#9a4f5f", "#4e6e8e", "#7a6a56", "#5b6e5b"]


def get_car(cid):
    return CAR_BY_ID.get(cid, CARS[0])
