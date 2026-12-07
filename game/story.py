"""
Сюжет кампании RACEY: персонажи, главы, заезды.

Герой — гонщик-новичок на старом Golf GTI из провинции. Цель — пробиться
на вершину уличных гонок и победить Императора. По пути: Гвоздь во дворе,
тёмные дела Ловца, неон Вираж, гроза Шторма, горы Мамонта.

Реплики — кортежи (кто, ключ_локализации): "r" — соперник, "h" — герой.
Портреты — палитра {skin, hair, shirt, acc} для пиксельного рисунка.
"""

# --- Соперники-персонажи ---
RIVALS = {
    "gvozd": {
        "name_key": "r_gvozd", "car": "clio", "skill": 0.88,
        "color": "#a8e05f",
        "portrait": {"skin": "#e8b08a", "hair": "#3a2a20",
                     "shirt": "#a8e05f", "acc": "#e43b44"},
    },
    "lovkets": {
        "name_key": "r_lovkets", "car": "camaro", "skill": 0.93,
        "color": "#e43b44",
        "portrait": {"skin": "#d9a066", "hair": "#20223a",
                     "shirt": "#e43b44", "acc": "#ffcd75"},
    },
    "virazh": {
        "name_key": "r_virazh", "car": "nissanz", "skill": 0.96,
        "color": "#2ce8f5",
        "portrait": {"skin": "#f0c8a0", "hair": "#2ce8f5",
                     "shirt": "#b55088", "acc": "#f4f4f4"},
    },
    "shtorm": {
        "name_key": "r_shtorm", "car": "m5", "skill": 0.99,
        "color": "#2f5fd0",
        "portrait": {"skin": "#d9b08a", "hair": "#4e6e8e",
                     "shirt": "#2f5fd0", "acc": "#20223a"},
    },
    "mamont": {
        "name_key": "r_mamont", "car": "defender", "skill": 1.02,
        "color": "#c48d5a",
        "portrait": {"skin": "#e8b08a", "hair": "#8a6a4a",
                     "shirt": "#c48d5a", "acc": "#5b6e5b"},
    },
    "imperator": {
        "name_key": "r_imperator", "car": "huracan", "skill": 1.06,
        "color": "#c0c8d8",
        "portrait": {"skin": "#d9a066", "hair": "#20223a",
                     "shirt": "#3a3a52", "acc": "#ffcd75"},
    },
}

# --- Главы и заезды ---
# type: "race1" — гонка 1 на 1, "time" — заезд на время до target дистанции.
# bonus_tpl — шаблоны за финиш без столкновений (чистая езда).
CHAPTERS = [
    {
        "key": "ch1", "rival": "gvozd",
        "events": [
            {
                "id": "ev1_1", "type": "race1", "track": "suburb",
                "title": "ev1_1_t", "rival": "gvozd",
                "reward": {"coins": 300, "tpl": 2}, "bonus_tpl": 2,
                "cut": ["cut1_1", "cut1_2"],
                "pre": [("r", "d1_r1"), ("h", "d1_h1"), ("r", "d1_r2")],
                "post": [("r", "d1_p1"), ("r", "d1_p2")],
            },
        ],
    },
    {
        "key": "ch2", "rival": "lovkets",
        "events": [
            {
                "id": "ev2_1", "type": "time", "track": "docks", "target": 3200.0,
                "title": "ev2_1_t", "rival": "lovkets",
                "reward": {"coins": 250, "tpl": 1},
                "cut": ["cut2_1", "cut2_2"],
                "pre": [("r", "d2_r1"), ("h", "d2_h1"), ("r", "d2_r2b")],
                "post": [],
            },
            {
                "id": "ev2_2", "type": "race1", "track": "docks",
                "title": "ev2_2_t", "rival": "lovkets",
                "reward": {"coins": 400, "tpl": 2}, "bonus_tpl": 2,
                "pre": [("r", "d2_r3"), ("r", "d2_r4")],
                "post": [("r", "d2_p1"), ("r", "d2_p2")],
            },
        ],
    },
    {
        "key": "ch3", "rival": "virazh",
        "events": [
            {
                "id": "ev3_1", "type": "race1", "track": "cityring",
                "title": "ev3_1_t", "rival": "virazh",
                "reward": {"coins": 500, "tpl": 2}, "bonus_tpl": 2,
                "cut": ["cut3_1"],
                "pre": [("r", "d3_r1"), ("h", "d3_h1"), ("r", "d3_r2")],
                "post": [("r", "d3_p1")],
            },
        ],
    },
    {
        "key": "ch4", "rival": "shtorm",
        "events": [
            {
                "id": "ev4_1", "type": "race1", "track": "rainring",
                "title": "ev4_1_t", "rival": "shtorm",
                "reward": {"coins": 600, "tpl": 2}, "bonus_tpl": 2,
                "cut": ["cut4_1"],
                "pre": [("r", "d4_r1"), ("h", "d4_h1"), ("r", "d4_r2")],
                "post": [("r", "d4_p1"), ("r", "d4_p2")],
            },
        ],
    },
    {
        "key": "ch5", "rival": "mamont",
        "events": [
            {
                "id": "ev5_1", "type": "time", "track": "pass", "target": 3600.0,
                "title": "ev5_1_t", "rival": "mamont",
                "reward": {"coins": 350, "tpl": 2},
                "cut": ["cut5_1"],
                "pre": [("r", "d5_r1"), ("r", "d5_r2")],
                "post": [("r", "d5_p1")],
            },
            {
                "id": "ev5_2", "type": "race1", "track": "snowring",
                "title": "ev5_2_t", "rival": "mamont",
                "reward": {"coins": 700, "tpl": 3}, "bonus_tpl": 2,
                "pre": [("r", "d5_r3")],
                "post": [("r", "d5_p2")],
            },
        ],
    },
    {
        "key": "ch6", "rival": "imperator",
        "events": [
            {
                "id": "ev6_1", "type": "race1", "track": "empire",
                "title": "ev6_1_t", "rival": "imperator",
                "reward": {"coins": 1000, "tpl": 5}, "bonus_tpl": 3,
                "cut": ["cut6_1"], "cut_end": ["cut6_2"],
                "pre": [("r", "d6_r1"), ("r", "d6_r2"), ("h", "d6_h1")],
                "post": [("r", "d6_p1"), ("r", "d6_p2"), ("r", "d6_p3")],
            },
        ],
    },
]

TOTAL_REWARD = {
    "coins": sum(ev["reward"]["coins"] for ch in CHAPTERS for ev in ch["events"]),
    "tpl": sum(ev["reward"]["tpl"] for ch in CHAPTERS for ev in ch["events"]),
}


def chapter(ci):
    return CHAPTERS[ci]


def event(ci, ei):
    return CHAPTERS[ci]["events"][ei]


def rival(rid):
    return RIVALS[rid]
