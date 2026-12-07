"""ИИ-соперники и подсчёт позиций для режима «Гонка»."""

import random

from cars import get_car
from game.utils import clamp

RIVAL_NAMES = ["ВОЛКОВ", "ШТУРМ", "ГРОМ", "БЛИК", "ТЕНЬ"]
RIVAL_COLORS = ["#b55088", "#feae34", "#57cc99", "#4e6e8e", "#a8e05f"]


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
            start_speed, skills[i],
            random.choice(["pico", "vektor", "golden", "bulldog", "kvarts"])))
    return rivals


def update_rivals(g, dt, ts_scale):
    track = g.track
    for r in g.rivals:
        # Ошибки: соперник на миг теряет темп и виляет
        if r.mistake > 0:
            r.mistake -= dt
        else:
            r.mistake_t -= dt
            if r.mistake_t <= 0:
                r.mistake = random.uniform(0.5, 1.0)
                r.mistake_t = random.uniform(3.0, 8.0)
                r.lane_t = clamp(r.lane + random.uniform(-0.4, 0.4), -0.75, 0.75)
        r.lane_timer -= dt
        if r.lane_timer <= 0:
            r.lane_timer = random.uniform(2.5, 6.0)
            r.lane_t = clamp(random.uniform(-0.7, 0.7), -0.75, 0.75)
        factor = 0.75 if r.mistake > 0 else 1.0
        r.lane += (r.lane_t - r.lane) * min(1.0, 2.0 * dt)
        r.dist += r.base_speed * r.skill * factor * ts_scale * dt
        target = (track.center_x(r.dist)
                  + r.lane * max(20.0, track.width_at(r.dist) / 2 - r.w / 2 - 8))
        r.x += clamp(target - r.x, -90 * dt, 90 * dt)


def standings(g):
    """Список (дистанция, имя, цвет, это_игрок) по убыванию прогресса."""
    rows = [(r.dist, r.name, r.color, False) for r in g.rivals]
    rows.append((g.dist, "ВЫ", g.car.color, True))
    rows.sort(key=lambda t: -t[0])
    return rows


def player_position(g):
    pos = 1
    for r in g.rivals:
        if r.dist > g.dist:
            pos += 1
    return pos
