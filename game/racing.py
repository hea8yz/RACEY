"""
ИИ-соперники и подсчёт позиций для режимов «Гонка» и кампании."""

import random

from cars import get_car
from game import story
from game.localize import t
from game.utils import clamp

RIVAL_NAMES = ["ВОЛКОВ", "ШТУРМ", "ГРОМ", "БЛИК", "ТЕНЬ"]
RIVAL_COLORS = ["#b55088", "#feae34", "#57cc99", "#4e6e8e", "#a8e05f"]
RIVAL_CARS = ["golf", "camry", "mustang", "civic", "supra"]


class Rival:
    def __init__(self, name, color, dist, base_speed, skill, car_id):
        self.name = name
        self.color = color
        self.car = get_car(car_id)
        self.dist = dist
        self.lane = random.uniform(-0.6, 0.6)
        self.lane_t = self.lane
        self.lane_timer = random.uniform(2.0, 5.0)
        self.base_speed = base_speed
        self.skill = skill
        self.mistake_t = random.uniform(3.0, 8.0)
        self.mistake = 0.0
        self.x = 240

    @property
    def w(self):
        return self.car.w

    @property
    def h(self):
        return self.car.h


def make_rivals(g):
    """5 соперников с разным уровнем: честные, но требовательные."""
    rivals = []
    track = g.track
    start_speed = (track.base_speed + 30.0)
    skills = [0.86, 0.92, 0.97, 1.0, 1.04]
    for i, name in enumerate(RIVAL_NAMES):
        rivals.append(Rival(
            name, RIVAL_COLORS[i], 120.0 + i * 40.0,
            start_speed, skills[i], RIVAL_CARS[i]))
    return rivals


def make_campaign_rival(g, rid):
    """Один соперник-персонаж кампании с его машиной и манерой езды."""
    spec = story.rival(rid)
    r = Rival(t(spec["name_key"]), spec["color"], 140.0,
              g.track.base_speed + 30.0, spec["skill"], spec["car"])
    r.rival_id = rid
    return r


def update_rivals(g, dt, ts_scale):
    track = g.track
    for r in g.rivals:
        # Ошибки: слабые гонщики ошибаются чаще, сильные — стабильны
        if r.mistake > 0:
            r.mistake -= dt
        else:
            r.mistake_t -= dt
            if r.mistake_t <= 0:
                if random.random() < max(0.10, 1.2 - r.skill):
                    r.mistake = random.uniform(0.5, 1.0)
                    r.lane_t = clamp(r.lane + random.uniform(-0.4, 0.4),
                                     -0.75, 0.75)
                r.mistake_t = random.uniform(3.0, 8.0) * (2.0 - r.skill)
        r.lane_timer -= dt
        if r.lane_timer <= 0:
            r.lane_timer = random.uniform(2.5, 6.0)
            r.lane_t = clamp(random.uniform(-0.7, 0.7), -0.75, 0.75)
        # Апекс: смотрим на поворот впереди и срезаем к внутренней части
        if r.mistake <= 0:
            look = 200.0 + 120.0 * r.skill
            apex = track.center_x(r.dist + look) - track.center_x(r.dist)
            goal = clamp(apex / max(60.0, track.width_at(r.dist) / 2), -0.6, 0.6)
            r.lane_t = clamp(r.lane_t * 0.5 + goal * 0.5, -0.75, 0.75)
        # Реакция на трафик: объезжаем машины впереди
        for e in g.traffic:
            d = e["dist"] - r.dist
            if 0.0 < d < 160.0 and abs(e["x"] - r.x) < 45.0:
                side = -1.0 if e["x"] >= r.x else 1.0
                r.lane_t = clamp(r.lane + side * 0.45, -0.75, 0.75)
                break
        # Защита позиции: опытные теснят атакующего сзади
        back = r.dist - g.dist
        if 0.0 < back < 90.0 and abs(g.player_x - r.x) < 50.0 and r.skill >= 0.97:
            side = 1.0 if g.player_x >= r.x else -1.0
            r.lane_t = clamp(r.lane + side * 0.4, -0.75, 0.75)
        # Обгон соперника впереди
        for o in g.rivals:
            if o is r:
                continue
            d = o.dist - r.dist
            if 0.0 < d < 120.0 and abs(o.x - r.x) < 40.0:
                side = -1.0 if o.x >= r.x else 1.0
                r.lane_t = clamp(r.lane + side * 0.45, -0.75, 0.75)
                break
        factor = 0.75 if r.mistake > 0 else 1.0
        r.lane += (r.lane_t - r.lane) * min(1.0, 2.0 * dt)
        r.dist += r.base_speed * r.skill * factor * ts_scale * dt
        target = (track.center_x(r.dist)
                  + r.lane * max(20.0, track.width_at(r.dist) / 2 - r.w / 2 - 8))
        r.x += clamp(target - r.x, -90 * dt, 90 * dt)


def standings(g):
    """Список (дистанция, имя, цвет, это_игрок) по убыванию прогресса."""
    rows = [(r.dist, r.name, r.color, False) for r in g.rivals]
    rows.append((g.dist, t("you"), g.car.color, True))
    rows.sort(key=lambda t_: -t_[0])
    return rows


def player_position(g):
    rows = standings(g)
    for i, row in enumerate(rows):
        if row[3]:
            return i + 1
    return len(rows)
