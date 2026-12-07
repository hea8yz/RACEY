"""
Движок игры RACEY: игровой цикл с фиксированным шагом, ввод, физика,
трасса, трафик, погода, урон, режим «Гонка» и переходы между экранами.
"""

import random
import time
import tkinter as tk

from cars import CAR_IDS, get_car
from cars.sprites import DECO, SPRITES
from game import effects
from ui import screens
from game.constants import (COL_ACCENT, COL_SHADOW, COL_TEXT,
                            DAMAGE_OBSTACLE, DAMAGE_TRAFFIC, DT, FPS,
                            HEALTH_MAX, HEIGHT, INVULN_TIME, KEYMAP, MAX_STEPS,
                            MODE_CLASSIC, MODE_RACE, MODE_TIME, RACE_LAPS,
                            RACE_REWARDS, ST_GAME, ST_GARAGE, ST_LOAD, ST_MENU,
                            ST_OVER, ST_SETTINGS, ST_TRACKS, TA_LAP_BONUS,
                            TA_PICKUP_BONUS, TA_START_TIME, WIDTH)
from game.effects import (add_skid, spawn_coin_fly, spawn_dust, spawn_sparkle,
                          spawn_sparks, update_particles, update_skids)
from game.racing import (make_rivals, player_position, standings,
                         update_rivals)
from game.utils import clamp
from saves import SaveManager
from shop import shop_action
from tracks import CIRCUITS, TRACKS, WeatherFX, adjust_palette, weather_grip
from ui.widgets import draw_deco, draw_sprite, fade_overlay, txt

CHECKPOINT_GAP = 1000.0
CHECKPOINT_TIME = 5.0
CHECKPOINT_SCORE = 50
PLAYER_CY = HEIGHT - 130


class Game:
    """Управляет состояниями, вводом и всем игровым миром."""

    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                bg="#1a1c2c", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.save = SaveManager()
        self._now = time.time
        self._last = self._now()
        self.running = True

        self.state = ST_LOAD
        self.ui_time = 0.0
        self.fade = 1.0
        self.buttons = []
        self.mouse = (-1.0, -1.0)
        self.keys = set()
        self.paused = False

        self.particles = []
        self.skids = []
        self.menu_dist = 0.0
        self.load_t = 0.0

        self.car = get_car(self.save.data["selected_car"])
        self.shop_index = (CAR_IDS.index(self.save.data["selected_car"])
                           if self.save.data["selected_car"] in CAR_IDS else 0)
        self.gar_off = 0.0
        self.stat_fill = 0.0
        self.buy_fx = 0.0
        self.gar_banner = ""
        self.gar_banner_t = 0.0

        self._reset_run()
        self._bind()

    # ---------------- Инициализация заезда ----------------

    def _reset_run(self):
        self.track = TRACKS[self.save.data["selected_track"]]
        self.mode = self.save.data["selected_mode"]
        self.weather = self.track.weathers[0]
        self.wfx = None
        self.rivals = []
        self.traffic = []
        self.pickups = []
        self.obstacles = []
        self.decos = []
        self.dist = 0.0
        self.speed = 0.0
        self.needle = 0.0
        self.player_x = float(WIDTH) / 2
        self.score = 0
        self.display_score = 0
        self.mult = 1.0
        self.run_coins = 0
        self.health = HEALTH_MAX
        self.invuln = 0.0
        self.shake = 0.0
        self.time_left = TA_START_TIME
        self.lap = 0
        self.banner = ""
        self.banner_t = 0.0
        self.countdown = 0.0
        self.results = None
        self.next_traffic_d = 500.0
        self.next_pickup_d = 250.0
        self.next_obs_d = 900.0
        self.next_deco_d = 40.0
        self.next_checkpoint_d = CHECKPOINT_GAP
        self.bump_cd = 0.0

    def set_state(self, state):
        self.state = state
        self.buttons = []
        self.fade = 1.0
        if state == ST_GARAGE:
            self.stat_fill = 0.0

    # ---------------- Ввод ----------------

    def _bind(self):
        self.root.bind("<KeyPress>", self._on_key)
        self.root.bind("<KeyRelease>", self._on_key_release)
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_motion)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

    def _on_key(self, event):
        k = event.keysym.lower()
        if k == "space":
            self.keys.add("space")
            return
        act = KEYMAP.get(k)
        if act:
            self.keys.add(act)
        if k in ("escape", "p"):
            if self.state == ST_GAME:
                self.paused = not self.paused
                self.buttons = []
            elif self.state in (ST_GARAGE, ST_TRACKS, ST_SETTINGS, ST_OVER):
                self.go_menu()
        if k == "return" and self.state == ST_MENU:
            self.start_race()
        if self.state == ST_GARAGE:
            if k == "left":
                self.change_car(-1)
            elif k == "right":
                self.change_car(1)

    def _on_key_release(self, event):
        k = event.keysym.lower()
        if k == "space":
            self.keys.discard("space")
        act = KEYMAP.get(k)
        if act:
            self.keys.discard(act)

    def _on_click(self, event):
        for (x, y, w, h, cb) in reversed(self.buttons):
            if x <= event.x <= x + w and y <= event.y <= y + h:
                cb()
                return

    def _on_motion(self, event):
        self.mouse = (event.x, event.y)
        over = any(x <= event.x <= x + w and y <= event.y <= y + h
                   for (x, y, w, h, _cb) in self.buttons)
        self.canvas.config(cursor="hand2" if over else "")

    # ---------------- Действия кнопок ----------------

    def start_race(self):
        self.car = get_car(self.save.data["selected_car"])
        self.track = TRACKS[self.save.data["selected_track"]]
        self.mode = self.save.data["selected_mode"]
        if self.mode == MODE_RACE and self.track.laps is None:
            self.track = CIRCUITS[0]
            self.save.data["selected_track"] = TRACKS.index(self.track)
            self.save.save()
        wid = self.save.data["weathers"].get(self.track.id, self.track.weathers[0])
        self.weather = wid if wid in self.track.weathers else self.track.weathers[0]
        self._reset_run()
        self.wfx = WeatherFX(self.weather)
        if self.mode == MODE_RACE:
            self.rivals = make_rivals(self)
        self.countdown = 3.0
        self.paused = False
        self.set_state(ST_GAME)

    def change_car(self, direction):
        self.shop_index = (self.shop_index + direction) % len(CAR_IDS)
        self.gar_off = 60.0 * direction
        self.stat_fill = 0.0
        self.gar_banner_t = 0.0

    def buy_click(self):
        res = shop_action(self.save, self.shop_index)
        if res == "bought":
            self.buy_fx = 1.1
            self.gar_banner = "КУПЛЕНО!"
            self.gar_banner_t = 1.4
            for _ in range(12):
                spawn_sparkle(self, 240, 380)
            spawn_coin_fly(self, 240, 380, 400, 30, 10)
        elif res == "selected":
            self.gar_banner = "ВЫБРАНО"
            self.gar_banner_t = 1.0
        elif res == "poor":
            self.gar_banner = "НЕ ХВАТАЕТ МОНЕТ"
            self.gar_banner_t = 1.4

    def set_mode(self, mode):
        self.save.data["selected_mode"] = mode
        if mode == MODE_RACE:
            track = TRACKS[self.save.data["selected_track"]]
            if track.laps is None:
                self.save.data["selected_track"] = TRACKS.index(CIRCUITS[0])
        self.save.save()

    def select_track(self, index):
        self.save.data["selected_track"] = index
        if (self.save.data["selected_mode"] == MODE_RACE
                and TRACKS[index].laps is None):
            self.save.data["selected_mode"] = MODE_CLASSIC
        self.save.save()

    def cycle_weather(self):
        track = TRACKS[self.save.data["selected_track"]]
        cur = self.save.data["weathers"].get(track.id, track.weathers[0])
        if cur not in track.weathers:
            cur = track.weathers[0]
        nxt = track.weathers[(track.weathers.index(cur) + 1) % len(track.weathers)]
        self.save.data["weathers"][track.id] = nxt
        self.save.save()

    def change_sens(self, delta):
        sens = clamp(self.save.data["sensitivity"] + delta, 0.5, 2.0)
        self.save.data["sensitivity"] = round(sens, 2)
        self.save.save()

    def resume_game(self):
        self.paused = False
        self.buttons = []

    def go_menu(self):
        self.paused = False
        self.set_state(ST_MENU)

    def quit_app(self):
        self.running = False
        self.save.save()
        self.root.destroy()

    # ---------------- Игровой цикл ----------------

    def run(self):
        self._loop()

    def _loop(self):
        if not self.running:
            return
        now = self._now()
        frame_dt = clamp(now - self._last, 0.0, 0.25)
        self._last = now
        self.ui_time += frame_dt
        if self.fade > 0.0:
            self.fade = max(0.0, self.fade - 3.0 * frame_dt)

        update_particles(self, frame_dt)
        update_skids(self, frame_dt)
        if self.state in (ST_LOAD, ST_MENU, ST_GARAGE, ST_TRACKS, ST_SETTINGS):
            self.menu_dist += frame_dt * 140.0
            self.gar_off *= max(0.0, 1.0 - 6.0 * frame_dt)
            self.stat_fill = min(1.0, self.stat_fill + 2.0 * frame_dt)
            if self.buy_fx > 0:
                self.buy_fx -= frame_dt
                if random.random() < 0.5:
                    effects.spawn_sparkle(self, 240, 380)
        if self.gar_banner_t > 0.0:
            self.gar_banner_t -= frame_dt
        if self.banner_t > 0.0:
            self.banner_t -= frame_dt
        if self.state == ST_LOAD:
            self.load_t += frame_dt
            if self.load_t >= 2.0:
                self.set_state(ST_MENU)
        elif self.state == ST_GAME:
            acc = frame_dt
            steps = 0
            while acc >= DT and steps < MAX_STEPS:
                self.update_game(DT)
                acc -= DT
                steps += 1

        # Плавная стрелка спидометра
        target = self.speed / max(1.0, self.car.power * 1.1)
        self.needle += (target - self.needle) * min(1.0, 6.0 * frame_dt)
        # Анимированный подсчёт очков
        if self.display_score < self.score:
            grow = (self.score - self.display_score) * 8.0 * frame_dt + 50.0 * frame_dt
            self.display_score = min(self.score, self.display_score + max(1, int(grow)))

        self.draw()
        self.root.after(int(1000 / FPS), self._loop)

    # ---------------- Обновление мира ----------------

    def update_game(self, dt):
        if self.paused:
            return
        self.shake = max(0.0, self.shake - 30.0 * dt)
        if self.wfx:
            self.wfx.update(dt)
        if self.countdown > 0:
            self.countdown -= dt
            return

        track = self.track
        car = self.car
        w_grip = weather_grip(self.weather)
        sens = self.save.data["sensitivity"]

        # --- Скорость ---
        cruise = min(car.power, track.base_speed + min(160.0, self.dist * 0.004))
        target = cruise
        if "space" in self.keys:
            target = car.power * 1.08
        elif "up" in self.keys:
            target = min(car.power, cruise + 40.0)
        if "down" in self.keys:
            self.speed = max(0.0, self.speed - car.brake * dt)
        elif self.speed < target:
            self.speed = min(target, self.speed + car.accel * dt)
        else:
            self.speed = max(target, self.speed - car.accel * 0.6 * dt)

        prev_dist = self.dist
        self.dist += self.speed * dt

        # --- Руль: чувствительность + скольжение по погоде ---
        grip_steer = 0.55 + 0.45 * w_grip * track.grip
        dx = 0.0
        if "left" in self.keys:
            dx -= 1.0
        if "right" in self.keys:
            dx += 1.0
        center = track.center_x(self.dist)
        if dx:
            speed_k = 0.5 + 0.5 * min(1.0, self.speed / 200.0)
            self.player_x += dx * car.handling * sens * grip_steer * speed_k * dt
        # Дорога уводит машину: держаться нужно рулём
        road_dx = center - track.center_x(prev_dist)
        self.player_x += road_dx * 0.55
        # Помощь водителю: без руления машина мягко возвращается на дорогу
        if dx == 0.0:
            self.player_x += (center - self.player_x) * min(1.0, 1.5 * dt)

        # --- Обочина ---
        half = track.width_at(self.dist) / 2
        offroad = abs(self.player_x - center) > half - 6
        if offroad:
            self.speed = max(60.0, self.speed - 260.0 * dt)
            self.mult = 1.0
            spawn_dust(self, self.player_x, PLAYER_CY + 14)
            if random.random() < 0.3:
                add_skid(self, self.player_x, self.dist)
        else:
            self.mult = min(3.0, self.mult + 0.08 * dt)
        self.player_x = clamp(self.player_x, 16, WIDTH - 16)

        self.score += self.speed * dt * 0.06 * self.mult
        if self.invuln > 0:
            self.invuln -= dt
        if self.bump_cd > 0:
            self.bump_cd -= dt

        # --- Погода ---
        if self.wfx and self.weather == "rain" and random.random() < 0.04:
            add_skid(self, self.player_x, self.dist)

        # --- Круги и финиш ---
        if track.laps:
            new_lap = int(self.dist // track.lap_len)
            if new_lap > self.lap:
                self.lap = new_lap
                self.banner = "КРУГ %d/%d" % (min(self.lap + 1, track.laps), track.laps)
                self.banner_t = 1.4
                self.score += 100
                if self.mode == MODE_TIME:
                    self.time_left += TA_LAP_BONUS
            if self.dist >= track.laps * track.lap_len:
                self.finish("race")
                return
        elif self.mode == MODE_TIME and self.dist >= self.next_checkpoint_d:
            self.time_left += CHECKPOINT_TIME
            self.score += CHECKPOINT_SCORE
            self.banner = "ЧЕКПОИНТ +%.0fС" % CHECKPOINT_TIME
            self.banner_t = 1.2
            self.next_checkpoint_d += CHECKPOINT_GAP

        # --- Таймер режима «На время» ---
        if self.mode == MODE_TIME:
            self.time_left -= dt
            if self.time_left <= 0:
                self.finish("time")
                return

        # --- Спавн сущностей ---
        self._spawn_all(track)

        # --- Трафик ---
        for e in list(self.traffic):
            e["dist"] += e["speed"] * dt
            tx = track.center_x(e["dist"]) + e["lane"] * max(20.0, track.width_at(e["dist"]) / 2 - 30)
            e["x"] += clamp(tx - e["x"], -60 * dt, 60 * dt)
            if e["dist"] < self.dist - 150:
                self.traffic.remove(e)
                continue
            sw = SPRITES[e["sprite"]][0] * 3
            sh = SPRITES[e["sprite"]][1] * 3
            if (abs(e["dist"] - self.dist) < (car.h + sh) / 2 - 10
                    and abs(self.player_x - e["x"]) < (car.w + sw) / 2 - 8):
                self.traffic.remove(e)
                if self.invuln <= 0:
                    self.health -= DAMAGE_TRAFFIC + min(10.0, self.speed / 40.0)
                    self.invuln = INVULN_TIME
                    self.mult = 1.0
                    self.speed *= 0.55
                    self.shake = 9.0
                    spawn_sparks(self, self.player_x, PLAYER_CY, 16)
                    if self.health <= 0:
                        self.finish("wreck")
                        return

        # --- Соперники (режим «Гонка») ---
        if self.rivals:
            update_rivals(self, dt, 1.0)
            for r in self.rivals:
                if self.bump_cd <= 0 and (
                        abs(r.dist - self.dist) < (car.h + r.h) / 2 - 8
                        and abs(self.player_x - r.x) < (car.w + r.w) / 2 - 8):
                    push = 70.0 if self.player_x <= r.x else -70.0
                    self.player_x += push * dt * 6
                    self.speed *= 0.97
                    self.bump_cd = 0.4
                    spawn_sparks(self, (self.player_x + r.x) / 2, PLAYER_CY, 5)

        # --- Бонусы ---
        for p in list(self.pickups):
            if p["dist"] < self.dist - 100:
                self.pickups.remove(p)
                continue
            if abs(p["dist"] - self.dist) < 34 and abs(self.player_x - p["x"]) < 30:
                self.pickups.remove(p)
                if p["kind"] == "coin":
                    self.run_coins += 1
                    self.score += 25
                    spawn_sparkle(self, p["x"], HEIGHT - (p["dist"] - self.dist))
                elif p["kind"] == "time":
                    self.score += 40
                    if self.mode == MODE_TIME:
                        self.time_left += TA_PICKUP_BONUS
                    spawn_sparkle(self, p["x"], HEIGHT - (p["dist"] - self.dist), "#2ce8f5")
                else:
                    self.health = min(HEALTH_MAX, self.health + 30)
                    spawn_sparkle(self, p["x"], HEIGHT - (p["dist"] - self.dist), "#63c74d")

        # --- Препятствия ---
        for o in list(self.obstacles):
            if o["dist"] < self.dist - 100:
                self.obstacles.remove(o)
                continue
            if (self.invuln <= 0 and abs(o["dist"] - self.dist) < (car.h / 2 + 12)
                    and abs(self.player_x - o["x"]) < (car.w / 2 + 10)):
                self.obstacles.remove(o)
                self.health -= DAMAGE_OBSTACLE
                self.invuln = INVULN_TIME
                self.mult = 1.0
                self.speed *= 0.75
                self.shake = 6.0
                spawn_sparks(self, self.player_x, PLAYER_CY, 8)
                if self.health <= 0:
                    self.finish("wreck")
                    return

    def _spawn_all(self, track):
        horizon = self.dist + HEIGHT + 200
        while self.next_traffic_d < horizon:
            d = self.next_traffic_d
            lane = random.uniform(-0.7, 0.7)
            self.traffic.append({
                "dist": d, "x": track.center_x(d) + lane * track.width_at(d) / 2 * 0.6,
                "lane": lane,
                "speed": track.traffic_speed * random.uniform(0.8, 1.05),
                "sprite": random.choice(["hatch", "sedan", "van", "pickup", "muscle"]),
                "color": random.choice(["#7d8aa0", "#9a4f5f", "#4e6e8e",
                                        "#7a6a56", "#5b6e5b"]),
            })
            self.next_traffic_d += random.uniform(track.gap_min, track.gap_max)
        while self.next_pickup_d < horizon:
            d = self.next_pickup_d
            r = random.random()
            kind = "coin" if r < 0.6 else ("time" if r < 0.8 else "repair")
            if kind == "repair" and self.health >= 70:
                kind = "coin"
            self.pickups.append({
                "dist": d,
                "x": track.center_x(d) + random.uniform(-0.7, 0.7) * track.width_at(d) / 2 * 0.8,
                "kind": kind,
            })
            self.next_pickup_d += random.uniform(260, 520)
        if track.obstacles:
            while self.next_obs_d < horizon:
                d = self.next_obs_d
                self.obstacles.append({
                    "dist": d,
                    "x": track.center_x(d) + random.uniform(-0.6, 0.6) * track.width_at(d) / 2 * 0.7,
                })
                self.next_obs_d += random.uniform(500, 900)
        while self.next_deco_d < horizon:
            d = self.next_deco_d
            self.decos.append({
                "dist": d,
                "side": random.choice((-1, 1)),
                "off": random.uniform(34, 150),
                "kind": track.deco,
            })
            self.next_deco_d += random.uniform(90, 170)

    # ---------------- Финиш ----------------

    def finish(self, reason):
        pos = player_position(self) if self.mode == MODE_RACE else None
        coins = int(self.run_coins + self.score // 40 + self.dist // 10
                    + (RACE_REWARDS.get(pos, 25) if pos else 0))
        self.save.data["coins"] += coins
        key = "%s_%s" % (self.mode, self.track.id)
        rows = list(self.save.data["scores"].get(key, []))
        new_record = (not rows) or int(self.score) > rows[0]["score"]
        rows.append({"score": int(self.score), "dist": int(self.dist),
                     "car": self.car.id})
        rows.sort(key=lambda r: -r["score"])
        self.save.data["scores"][key] = rows[:5]
        self.save.save()
        self.results = {
            "reason": reason,
            "score": int(self.score),
            "coins": coins,
            "dist": int(self.dist),
            "record": new_record,
            "pos": pos,
            "standings": standings(self) if self.mode == MODE_RACE else None,
        }
        self.set_state(ST_OVER)

    # ---------------- Отрисовка ----------------

    def draw(self):
        self.buttons = []
        st = self.state
        if st == ST_LOAD:
            screens.draw_loading(self)
        elif st == ST_MENU:
            screens.draw_menu(self)
        elif st == ST_GARAGE:
            screens.draw_garage(self)
        elif st == ST_TRACKS:
            screens.draw_tracks(self)
        elif st == ST_SETTINGS:
            screens.draw_settings(self)
        elif st == ST_GAME:
            self.draw_game()
        elif st == ST_OVER:
            screens.draw_over(self)
        fade_overlay(self.canvas, self.fade)

    def draw_game(self):
        cv = self.canvas
        cv.delete("all")
        sx = int(random.uniform(-1, 1) * self.shake)
        sy = int(random.uniform(-1, 1) * self.shake)
        track = self.track
        car = self.car
        pal = adjust_palette(track.palette, self.weather)

        # Дорога полосами (чередование газона + покрытие + разметка)
        for y in range(-24, HEIGHT + 24, 24):
            wd = self.dist + (HEIGHT - y - sy)
            grass = pal["g_a"] if int(wd // 24) % 2 == 0 else pal["g_b"]
            cv.create_rectangle(0, y + sy, WIDTH, y + 24 + sy, fill=grass, outline="")
            cx = track.center_x(wd) + sx
            half = track.width_at(wd) / 2
            cv.create_rectangle(int(cx - half), y + sy, int(cx + half), y + 24 + sy,
                                fill=pal["road"], outline="")
            cv.create_rectangle(int(cx - half) - 3, y + sy, int(cx - half), y + 24 + sy,
                                fill=pal["edge"], outline="")
            cv.create_rectangle(int(cx + half), y + sy, int(cx + half) + 3, y + 24 + sy,
                                fill=pal["edge"], outline="")
            if int(wd // 48) % 2 == 0:
                cv.create_rectangle(int(cx) - 2, y + sy, int(cx) + 2, y + 24 + sy,
                                    fill=pal["mark"], outline="")

        # Линии кругов (круговые трассы) и чекпоинты
        marks = []
        if track.laps:
            k = max(1, int(self.dist // track.lap_len) + 1)
            marks = [k * track.lap_len]
        elif self.mode == MODE_TIME:
            marks = [self.next_checkpoint_d]
        for md in marks:
            y = HEIGHT - (md - self.dist) + sy
            if -10 < y < HEIGHT + 10:
                cx = track.center_x(md) + sx
                half = track.width_at(md) / 2
                seg = max(4, int(half * 2 / 10))
                for i in range(10):
                    col = "#f4f4f4" if i % 2 == 0 else "#20223a"
                    x0 = cx - half + i * seg
                    cv.create_rectangle(int(x0), int(y) - 6, int(x0 + seg), int(y) + 6,
                                        fill=col, outline="")

        # Декор обочины
        for d in self.decos:
            y = HEIGHT - (d["dist"] - self.dist) + sy
            if -40 < y < HEIGHT + 40:
                x = track.center_x(d["dist"]) + d["side"] * (
                    track.width_at(d["dist"]) / 2 + d["off"]) + sx
                draw_deco(cv, x, y, DECO[d["kind"]], 3)

        # Бонусы
        for p in self.pickups:
            y = HEIGHT - (p["dist"] - self.dist) + sy
            if -20 < y < HEIGHT + 20:
                x = p["x"] + sx
                if p["kind"] == "coin":
                    cv.create_rectangle(x - 7, y - 7, x + 7, y + 7,
                                        fill="#ffcd75", outline="#b8860b")
                    cv.create_rectangle(x - 3, y - 3, x + 3, y + 3,
                                        fill="#ffe9a8", outline="")
                elif p["kind"] == "time":
                    cv.create_rectangle(x - 9, y - 7, x + 9, y + 7,
                                        fill="#2ce8f5", outline="#0f7f8a")
                    txt(cv, x, y, "+3", 8, "#0f3f4a")
                else:
                    cv.create_rectangle(x - 8, y - 8, x + 8, y + 8,
                                        fill="#63c74d", outline="#1f5a2a")
                    cv.create_rectangle(x - 2, y - 5, x + 2, y + 5,
                                        fill="#f4f4f4", outline="")
                    cv.create_rectangle(x - 5, y - 2, x + 5, y + 2,
                                        fill="#f4f4f4", outline="")

        # Препятствия
        for o in self.obstacles:
            y = HEIGHT - (o["dist"] - self.dist) + sy
            if -20 < y < HEIGHT + 20:
                x = o["x"] + sx
                cv.create_rectangle(x - 12, y - 8, x + 12, y + 8,
                                    fill="#feae34", outline="#20223a")
                cv.create_rectangle(x - 8, y - 4, x - 2, y + 4,
                                    fill="#20223a", outline="")
                cv.create_rectangle(x + 2, y - 4, x + 8, y + 4,
                                    fill="#20223a", outline="")

        # Трафик
        for e in self.traffic:
            y = HEIGHT - (e["dist"] - self.dist) + sy
            if -40 < y < HEIGHT + 40:
                draw_sprite(cv, e["x"] + sx, y, SPRITES[e["sprite"]], 3, e["color"])

        # Соперники
        for r in self.rivals:
            y = HEIGHT - (r.dist - self.dist) + sy
            if -40 < y < HEIGHT + 40:
                cv.create_oval(r.x + sx - r.w / 2, y - 4, r.x + sx + r.w / 2, y + 4,
                               fill=COL_SHADOW, outline="")
                draw_sprite(cv, r.x + sx, y, r.car.sprite, 3, r.color,
                            stripe=True)

        # Игрок (моргает при неуязвимости)
        blink = self.invuln > 0 and int(self.ui_time * 10) % 2 == 0
        if not blink:
            cv.create_oval(self.player_x + sx - car.w / 2, PLAYER_CY + sy + 10,
                           self.player_x + sx + car.w / 2, PLAYER_CY + sy + 18,
                           fill=COL_SHADOW, outline="")
            draw_sprite(cv, self.player_x + sx, PLAYER_CY + sy, car.sprite, 3,
                        car.color, stripe=car.stripe)

        effects.draw_particles(self, sy, sx)
        effects.draw_skids(self)
        if self.wfx:
            self.wfx.draw(cv, self.player_x + sx, PLAYER_CY + sy)

        screens.draw_hud(self)

        # Баннер события
        if self.banner_t > 0:
            col = COL_ACCENT if int(self.ui_time * 6) % 2 else COL_TEXT
            txt(cv, 240, 200 - int((1.4 - self.banner_t) * 14), self.banner, 20, col)

        # Обратный отсчёт
        if self.countdown > 0:
            from ui.widgets import dim
            dim(cv, "gray25")
            txt(cv, 240, 280, str(int(self.countdown) + 1), 48, COL_ACCENT)
            txt(cv, 240, 340, "ПРИГОТОВЬТЕСЬ!", 14, COL_TEXT)

        if self.paused:
            screens.draw_pause(self)
