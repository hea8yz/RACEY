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
    # --- Хэтчбеки: дёшево, юрко; NOS только у топа класса ---
    Car("golf", "VW Golf GTI", "hatch", 0, 280, 130, 310, 0.95, 260,
        "#63c74d", "hatch"),
    Car("polo", "VW Polo GTI", "hatch", 900, 270, 115, 300, 0.95, 240,
        "#2f5fd0", "hatch"),
    Car("clio", "Renault Clio RS", "hatch", 1600, 300, 140, 315, 1.00, 275,
        "#ffcd75", "hatch_s", stripe=True),
    Car("civic", "Honda Civic Type R", "hatch", 2800, 320, 150, 320, 1.05, 290,
        "#e43b44", "hatch_s"),
    Car("ae86", "Toyota AE86", "hatch", 2000, 310, 145, 320, 1.05, 300,
        "#f4f4f4", "hatch_s", stripe=True),
    # --- Седаны: от бюджетника до заряженных ---
    Car("granta", "Lada Granta", "sedan", 600, 240, 95, 290, 0.90, 205,
        "#9a9aa8", "sedan"),
    Car("rio", "Kia Rio", "sedan", 1000, 265, 110, 300, 0.95, 225,
        "#e43b44", "sedan"),
    Car("camry", "Toyota Camry", "sedan", 1400, 300, 120, 320, 0.95, 215,
        "#f4f4f4", "sedan"),
    Car("octavia", "Škoda Octavia RS", "sedan", 3200, 340, 150, 335, 0.98, 235,
        "#57cc99", "sedan", stripe=True),
    Car("m5", "BMW M5", "sedan", 7000, 400, 175, 355, 0.95, 240,
        "#2f5fd0", "sedan", stripe=True),
    Car("e63", "Mercedes-AMG E63", "sedan", 8000, 410, 180, 360, 0.95, 245,
        "#9a9aa8", "sedan", stripe=True),
    # --- Спорткары: NOS, цепкость; полноприводные цепче всех ---
    Car("rx7", "Mazda RX-7", "sport", 8500, 395, 180, 355, 1.05, 265,
        "#e43b44", "sport", nos=True),
    Car("wrx", "Subaru WRX STI", "sport", 9500, 385, 175, 355, 1.15, 270,
        "#2f5fd0", "sport_s", nos=True, stripe=True),
    Car("supra", "Toyota Supra", "sport", 11000, 400, 185, 360, 1.05, 255,
        "#feae34", "sport", nos=True),
    Car("nissanz", "Nissan Z", "sport", 12000, 405, 190, 360, 1.05, 260,
        "#b55088", "sport", nos=True, stripe=True),
    Car("skyline", "Nissan Skyline R34", "sport", 13000, 415, 190, 365, 1.15, 270,
        "#5b6ee1", "sport", nos=True),
    Car("gtr", "Nissan GT-R", "sport", 15000, 435, 200, 375, 1.15, 280,
        "#c0c8d8", "sport_s", nos=True),
    Car("vette", "Chevrolet Corvette", "sport", 16000, 440, 200, 380, 1.05, 275,
        "#57cc99", "sport_s", nos=True),
    Car("p911", "Porsche 911", "sport", 18000, 450, 205, 385, 1.10, 285,
        "#f4f4f4", "sport_s", nos=True, stripe=True),
    # --- Маслкары: NOS, мощность, тяжёлый нос ---
    Car("mustang", "Ford Mustang GT", "muscle", 5500, 390, 170, 340, 0.90, 220,
        "#e43b44", "muscle", nos=True),
    Car("camaro", "Chevrolet Camaro SS", "muscle", 6500, 400, 175, 345, 0.90, 225,
        "#ffcd75", "muscle_s", nos=True, stripe=True),
    Car("charger", "Dodge Charger", "muscle", 7500, 405, 170, 340, 0.88, 215,
        "#3a3a52", "muscle_s", nos=True),
    Car("hellcat", "Dodge Challenger", "muscle", 10000, 430, 185, 350, 0.85, 205,
        "#5b6ee1", "muscle_s", nos=True),
    # --- Суперкары: всё лучшее, цель на часы игры ---
    Car("huracan", "Lamborghini Huracán", "super", 20000, 470, 215, 395, 1.10, 290,
        "#c0c8d8", "super", nos=True),
    Car("f488", "Ferrari 488 GTB", "super", 24000, 480, 220, 400, 1.10, 295,
        "#ff2e63", "super_s", nos=True, stripe=True),
    Car("mclaren", "McLaren 720S", "super", 28000, 490, 225, 405, 1.10, 300,
        "#2ce8f5", "super_s", nos=True),
    Car("chiron", "Bugatti Chiron", "super", 35000, 500, 230, 410, 1.15, 310,
        "#3a3a52", "super", nos=True, stripe=True),
    # --- Внедорожники: короли грунта и снега ---
    Car("niva", "Lada Niva 4x4", "offroad", 800, 250, 95, 280, 0.85, 170,
        "#c48d5a", "suv"),
    Car("wrangler", "Jeep Wrangler", "offroad", 2200, 285, 110, 300, 0.80, 180,
        "#4e6e4e", "suv", stripe=True),
    Car("defender", "Land Rover Defender", "offroad", 6000, 305, 115, 305, 0.85, 190,
        "#7d8aa0", "suv"),
    Car("landcruiser", "Toyota Land Cruiser", "offroad", 6500, 315, 120, 310, 0.85, 195,
        "#b86f50", "suv", stripe=True),
    Car("cayenne", "Porsche Cayenne Turbo", "offroad", 12000, 380, 160, 350, 0.95, 230,
        "#3a3a52", "suv", nos=True, stripe=True),
]

CAR_IDS = [c.id for c in CARS]
CAR_BY_ID = {c.id: c for c in CARS}

# Спрайты и цвета трафика (приглушённые, чтобы не спорили с игроком)
TRAFFIC_IDS = ["hatch", "sedan", "van", "pickup", "muscle"]
TRAFFIC_COLORS = ["#7d8aa0", "#9a4f5f", "#4e6e8e", "#7a6a56", "#5b6e5b"]


def get_car(cid):
    return CAR_BY_ID.get(cid, CARS[0])
