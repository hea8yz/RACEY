"""
Движок игры RACEY v2.0: игровой цикл с фиксированным шагом, ввод, физика,
трасса, трафик, погода, урон, NOS, поломки, пит-стоп, кампания и переходы
между экранами.

Главный фикс v2.0: Game.__init__ завершается вызовом self.run() — раньше
игровой цикл никто не запускал, и игрок видел только чёрный экран.
"""

import os
import random
import time
import traceback

from cars import CAR_IDS, get_car
from cars.sprites import DECO, SPRITES
from game import effects, tuning
from game import inputs
from game.constants import (BREAK_CHANCE, BREAK_SPEED_HIT,
                            COL_ACCENT, COL_DANGER, COL_GOOD, COL_SHADOW,
                            COL_TEXT, DAMAGE_OBSTACLE, DAMAGE_TRAFFIC, DT,
                            FPS,
                            HEALTH_MAX, HEIGHT, INVULN_TIME, MAX_STEPS,
                            MODE_CLASSIC, MODE_RACE, MODE_TIME, NOS_ACCEL,
                            NOS_CHECKPOINT, NOS_DRAIN, NOS_LAP, NOS_MAX,
                            NOS_MIN_FILL, NOS_PICKUP, NOS_REGEN, NOS_SPEED,
                            LOAD_TIME, PIT_MAX, PIT_MIN, PIT_ZONE, RACE_REWARDS,
                            ST_CUT,
                            ST_DIALOG, ST_GAME, ST_GARAGE, ST_KEYS, ST_LOAD,
                            ST_MENU, ST_OVER, ST_SETTINGS, ST_STORY, ST_TRACKS,
                            ST_TUNE, TA_LAP_BONUS, TA_PICKUP_BONUS,
                            TA_START_TIME, WIDTH, font)
from game.effects import (add_skid, spawn_coin_fly, spawn_dust, spawn_flame,
                          spawn_smoke, spawn_sparkle, spawn_sparks,
                          update_particles, update_skids)
from game.localize import set_lang, t
from game.racing import (make_campaign_rival, make_rivals, player_position,
                         standings, update_rivals)
from game.utils import clamp
from saves import SaveManager
from shop import shop_action
from tracks import CIRCUITS, TRACKS, WeatherFX, adjust_palette, weather_grip
from ui import cutscene, screens
from ui import story as story_screen
from ui import tune as tune_screen
from ui.canvas_pool import PoolCanvas
from ui.widgets import (bar, clear_photo_cache, draw_deco, draw_sprite,
                        fade_overlay, txt)

CHECKPOINT_GAP = 1500.0
CHECKPOINT_TIME = 3.5
CHECKPOINT_SCORE = 50
PLAYER_CY = HEIGHT - 130
TRACK_INDEX = {tr.id: i for i, tr in enumerate(TRACKS)}
ERROR_LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "racey_error.log")


class Game:
    """Управляет состояниями, вводом и всем игровым миром."""

    def __init__(self, root):
        self.root = root
        self.canvas = PoolCanvas(root, width=WIDTH, height=HEIGHT,
                                 bg="#1a1c2c", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.save = SaveManager()
        set_lang(self.save.data.get("lang") or "ru")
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

        # --- Пулы частиц/следов фиксированной ёмкости (нужны с первого кадра) ---
        effects.reset(self)
        self.menu_dist = 0.0
        self.load_t = 0.0
        self.load_ratio = 0.0
        self._after_id = None
        self._prof = []
        # Скаляры анимаций UI нужны _tick с первого кадра загрузки —
        # поэтому базовые значения задаём сразу, а не на шагах загрузки.
        self.gar_off = 0.0
        self.stat_fill = 0.0
        self.buy_fx = 0.0
        self.gar_banner = ""
        self.gar_banner_t = 0.0
        self.tune_banner = ""
        self.tune_banner_t = 0.0
        self.tune_ok = True
        self.banner = ""
        self.banner_t = 0.0
        self.mig_banner_t = 4.0 if self.save.data.get("migrated_from") else 0.0
        # Минимум для плавной работы _tick до завершения шагов загрузки:
        self.speed = 0.0
        self.dist = 0.0
        self.needle = 0.0
        self.score = 0
        self.display_score = 0
        self.mult = 1.0
        self.stats = None

        # --- Кампания / катсцены / диалоги (данные грузятся на шаге campaign) ---
        self.campaign_ctx = None
        self.capture_action = None

        # --- Поэтапная загрузка: один маленький шаг за кадр через игровой цикл,
        # окно остаётся отзывчивым, прогресс-бар отражает реальную работу ---
        self.load_done = 0
        self._load_steps = (
            ("save", self._load_save),
            ("cars", self._load_cars),
            ("tracks", self._load_tracks),
            ("campaign", self._load_campaign),
            ("run", self._load_run),
        )
        self._bind()
        # --- ФИКС ЧЁРНОГО ЭКРАНА: запускаем игровой цикл ---
        self.run()

    # ---------------- Поэтапная загрузка (ST_LOAD) ----------------

    def _load_save(self):
        """Проверка целостности сохранения."""
        if "coins" not in self.save.data or "owned" not in self.save.data:
            raise ValueError("save: отсутствуют обязательные поля")
        self.mig_banner_t = 4.0 if self.save.data.get("migrated_from") else 0.0

    def _load_cars(self):
        """Каталог машин и выбранная машина (данные и так мгновенные словари)."""
        self.car = get_car(self.save.data["selected_car"])
        self.shop_index = (CAR_IDS.index(self.save.data["selected_car"])
                           if self.save.data["selected_car"] in CAR_IDS else 0)
        self.gar_off = 0.0
        self.stat_fill = 0.0
        self.buy_fx = 0.0
        self.gar_banner = ""
        self.gar_banner_t = 0.0
        self.tune_banner = ""
        self.tune_banner_t = 0.0
        self.tune_ok = True

    def _load_tracks(self):
        """Валидация выбранной трассы."""
        idx = self.save.data["selected_track"]
        if not (0 <= idx < len(TRACKS)):
            self.save.data["selected_track"] = 0
            self.save.save()

    def _load_campaign(self):
        """Сюжетные данные грузим только здесь — по требованию (лениво)."""
        from game import campaign, story
        self.cut_lines = []
        self.cut_i = 0
        self.cut_t = 0.0
        self.cut_phase = "pre"
        self.dlg_seq = []
        self.dlg_i = 0
        self.dlg_t = 0.0
        self.dlg_phase = "pre"
        self.dlg_rival_spec = (story.HERO_PORTRAIT
                               if hasattr(story, "HERO_PORTRAIT")
                               else {"skin": "#e8b08a", "hair": "#2a2a35",
                                     "shirt": "#2f5fd0", "acc": "#f4f4f4"})
        self.dlg_rival_name = ""
        self.story_sel = campaign.prog(self.save)["ch"]

    def _load_run(self):
        """Подготовка мира первого (ещё не начатого) заезда."""
        self._reset_run()
        if os.environ.get("RACEY_PROFILE"):
            total = sum(ms for _name, ms in self._prof)
            lines = ["%s: %.2f ms" % (name, ms) for name, ms in self._prof]
            print("[RACEY] загрузка: всего %.2f ms" % total)
            print("[RACEY]   " + "\n[RACEY]   ".join(lines))

    # ---------------- Инициализация заезда ----------------

    def _reset_run(self):
        self.track = TRACKS[self.save.data["selected_track"]]
        self.mode = self.save.data["selected_mode"]
        # Погода выбранная игроком (иначе первая для трассы) — здесь, а не в
        # start_race: раньше _reset_run затирал выбор обратно на weathers[0].
        wid = self.save.data["weathers"].get(self.track.id,
                                             self.track.weathers[0])
        self.weather = (wid if wid in self.track.weathers
                        else self.track.weathers[0])
        # Палитра с поправкой на погоду неизменна весь заезд — считаем один раз
        self.pal = adjust_palette(self.track.palette, self.weather)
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
        self.over_t = 0.0
        self.go_flash = 0.0
        self.steer_v = 0.0
        self.pit_total = 0.0
        self.results = None
        self.next_traffic_d = 500.0
        self.next_pickup_d = 250.0
        self.next_obs_d = 900.0
        self.next_deco_d = 40.0
        self.next_checkpoint_d = CHECKPOINT_GAP
        self.bump_cd = 0.0
        # --- v2.0: прокачка, NOS, поломки, пит-стоп, чистая езда ---
        self.stats = tuning.eff_car(
            self.car, tuning.get_upgrades(self.save, self.car.id))
        self.nos = NOS_MAX if self.car.nos else 0.0
        self.nos_active = False
        self.broken = None
        self.pitting = False
        self.pit_t = 0.0
        self.hits = 0
        self.hit_src = ""
        self.hit_src_t = 0.0
        self.smoke_t = 0.0
        effects.reset(self)

    def set_state(self, state):
        self.state = state
        self.buttons = []
        self.fade = 1.0
        if state == ST_GARAGE:
            self.stat_fill = 0.0
        if state == ST_OVER:
            self.over_t = 0.0
        if state != ST_KEYS:
            self.capture_action = None

    # ---------------- Ввод ----------------

    def _bind(self):
        self.root.bind("<KeyPress>", self._on_key)
        self.root.bind("<KeyRelease>", self._on_key_release)
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_motion)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        # Ошибки в колбэках вне игрового цикла (события Tk) — тоже в лог и на экран,
        # чтобы игрок никогда не оставался с чёрным/пустым окном.
        self.root.report_callback_exception = self._on_tk_error

    def _on_tk_error(self, exc, val, tb):
        try:
            with open(ERROR_LOG, "a", encoding="utf-8") as f:
                f.write("".join(traceback.format_exception(exc, val, tb)))
                f.write("\n" + "-" * 60 + "\n")
        except OSError:
            pass
        try:
            self.canvas.create_rectangle(0, HEIGHT - 56, WIDTH, HEIGHT,
                                         fill="#1a1c2c", outline="")
            self.canvas.create_text(WIDTH / 2, HEIGHT - 28, text=t("err_msg"),
                                    fill="#e43b44", font=font(10), width=440)
        except Exception:
            pass

    def _on_key(self, event):
        # Захват клавиши для переназначения
        if self.capture_action:
            if event.keysym == "Escape":
                self.capture_action = None
                return
            inputs.set_bind(self.save, self.capture_action, event)
            self.capture_action = None
            self.banner = t("key_saved")
            self.banner_t = 1.0
            return
        k = event.keysym.lower()
        act = inputs.event_action(event, self.save.data["binds"])
        if act:
            self.keys.add(act)
        if k == "space":
            self.keys.add("space")
        if k in ("escape", "p"):
            if self.state == ST_GAME:
                self.paused = not self.paused
                self.buttons = []
            elif self.state == ST_CUT:
                self.cut_advance()
            elif self.state == ST_DIALOG:
                self.dlg_advance()
            elif self.state in (ST_GARAGE, ST_TRACKS, ST_SETTINGS, ST_OVER):
                self.go_menu()
            elif self.state == ST_TUNE:
                self.set_state(ST_GARAGE)
            elif self.state == ST_KEYS:
                self.set_state(ST_SETTINGS)
            elif self.state == ST_STORY:
                self.go_menu()
        if k == "return" and self.state == ST_MENU:
            self.start_race()
        if self.state == ST_GARAGE:
            if act == "left":
                self.change_car(-1)
            elif act == "right":
                self.change_car(1)

    def _on_key_release(self, event):
        k = event.keysym.lower()
        if k == "space":
            self.keys.discard("space")
        act = inputs.event_action(event, self.save.data["binds"])
        if act:
            self.keys.discard(act)

    def _on_click(self, event):
        for (x, y, w, h, cb) in reversed(self.buttons):
            if x <= event.x <= x + w and y <= event.y <= y + h:
                cb()
                return
        if self.state == ST_CUT:
            self.cut_advance()
        elif self.state == ST_DIALOG:
            self.dlg_advance()

    def _on_motion(self, event):
        self.mouse = (event.x, event.y)
        over = any(x <= event.x <= x + w and y <= event.y <= y + h
                   for (x, y, w, h, _cb) in self.buttons)
        self.canvas.config(cursor="hand2" if over else "")

    # ---------------- Действия кнопок ----------------

    def start_race(self):
        ctx = self.campaign_ctx
        self.car = get_car(self.save.data["selected_car"])
        self.track = TRACKS[self.save.data["selected_track"]]
        self.mode = self.save.data["selected_mode"]
        if not ctx and self.mode == MODE_RACE and self.track.laps is None:
            self.track = CIRCUITS[0]
            self.save.data["selected_track"] = TRACKS.index(self.track)
            self.save.save()
        if ctx:
            self.mode = (MODE_RACE if ctx["event"]["type"] == "race1"
                         else MODE_TIME)
        self._reset_run()
        self.wfx = WeatherFX(self.weather)
        if self.mode == MODE_RACE:
            if ctx and ctx["event"]["type"] == "race1":
                self.rivals = [make_campaign_rival(self, ctx["event"]["rival"])]
            else:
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
            self.gar_banner = t("bought")
            self.gar_banner_t = 1.4
            for _ in range(12):
                spawn_sparkle(self, 240, 380)
            spawn_coin_fly(self, 240, 380, 400, 30, 10)
        elif res == "selected":
            self.gar_banner = t("selected_car")
            self.gar_banner_t = 1.0
        elif res == "poor":
            self.gar_banner = t("not_enough")
            self.gar_banner_t = 1.4

    def tune_part(self, part):
        car = get_car(CAR_IDS[self.shop_index])
        res = tuning.apply_tune(self.save, car.id, part)
        if res == "bought":
            self.tune_banner = t("tuned")
            self.tune_ok = True
            self.tune_banner_t = 1.4
            self.stats = tuning.eff_car(car, tuning.get_upgrades(self.save, car.id))
            for _ in range(10):
                spawn_sparkle(self, 240, 380)
        elif res == "poor":
            self.tune_banner = t("not_enough")
            self.tune_ok = False
            self.tune_banner_t = 1.4
        elif res == "need_tpl":
            self.tune_banner = t("need_tpl")
            self.tune_ok = False
            self.tune_banner_t = 1.4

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

    def set_lang_click(self, lang):
        self.save.data["lang"] = lang
        self.save.save()
        set_lang(lang)

    def start_capture(self, action):
        self.capture_action = action

    def reset_keys(self):
        inputs.reset_binds(self.save)

    # ---------------- Кампания ----------------

    def open_campaign(self):
        from game import campaign
        self.story_sel = campaign.prog(self.save)["ch"]
        self.set_state(ST_STORY)

    def select_chapter(self, index):
        self.story_sel = index

    def launch_campaign_event(self, ci, ei, skip_cut=False):
        from game import story
        ev = story.event(ci, ei)
        ti = TRACK_INDEX.get(ev["track"])
        if ti is None:
            return
        self.save.data["selected_track"] = ti
        self.save.data["selected_mode"] = (MODE_RACE if ev["type"] == "race1"
                                           else MODE_TIME)
        self.save.save()
        self.campaign_ctx = {"ch": ci, "ev": ei, "event": ev}
        rival = story.rival(ev.get("rival") or story.CHAPTERS[ci]["rival"])
        self.dlg_rival_spec = rival["portrait"]
        self.dlg_rival_name = t(rival["name_key"])
        if not skip_cut and ev.get("cut"):
            self._open_cut(ev["cut"], "pre")
        else:
            self._open_pre_dialog()

    def _open_cut(self, lines, phase):
        self.cut_lines = list(lines)
        self.cut_i = 0
        self.cut_t = 0.0
        self.cut_phase = phase
        self.set_state(ST_CUT)

    def cut_advance(self):
        full = t(self.cut_lines[self.cut_i]) if self.cut_i < len(self.cut_lines) else ""
        if len(full[:int(self.cut_t * 40)]) < len(full):
            self.cut_t = 99.0
            return
        self.cut_i += 1
        self.cut_t = 0.0
        if self.cut_i >= len(self.cut_lines):
            self._cut_done()

    def _cut_done(self):
        if self.cut_phase == "pre":
            self._open_pre_dialog()
        else:
            self.campaign_ctx = None
            self.set_state(ST_STORY)

    def _open_pre_dialog(self):
        ev = self.campaign_ctx["event"]
        self.dlg_seq = list(ev.get("pre") or [])
        self.dlg_phase = "pre"
        if not self.dlg_seq:
            self._do_start_race()
        else:
            self.dlg_i = 0
            self.dlg_t = 0.0
            self.set_state(ST_DIALOG)

    def dlg_advance(self):
        if self.dlg_i >= len(self.dlg_seq):
            return
        key = self.dlg_seq[self.dlg_i][1]
        if len(t(key)[:int(self.dlg_t * 40)]) < len(t(key)):
            self.dlg_t = 99.0
            return
        self.dlg_i += 1
        self.dlg_t = 0.0
        if self.dlg_i >= len(self.dlg_seq):
            if self.dlg_phase == "pre":
                self._do_start_race()
            else:
                self._campaign_after_post()

    def _do_start_race(self):
        self.start_race()

    def campaign_next(self):
        ctx = self.campaign_ctx
        if not ctx:
            self.set_state(ST_STORY)
            return
        ev = ctx["event"]
        if ev.get("post"):
            self.dlg_seq = list(ev["post"])
            self.dlg_phase = "post"
            self.dlg_i = 0
            self.dlg_t = 0.0
            self.set_state(ST_DIALOG)
        else:
            self._campaign_after_post()

    def _campaign_after_post(self):
        ev = self.campaign_ctx["event"] if self.campaign_ctx else None
        if ev and ev.get("cut_end"):
            lines = list(ev["cut_end"])
            self.campaign_ctx = None
            self._open_cut(lines, "end")
        else:
            self.campaign_ctx = None
            self.set_state(ST_STORY)

    def retry_event(self):
        ctx = self.campaign_ctx
        if not ctx:
            self.start_race()
            return
        self.launch_campaign_event(ctx["ch"], ctx["ev"], skip_cut=True)

    def resume_game(self):
        self.paused = False
        self.buttons = []

    def go_menu(self):
        self.paused = False
        self.campaign_ctx = None
        self.set_state(ST_MENU)

    def quit_app(self):
        self.running = False
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        clear_photo_cache()
        self.save.save()
        self.root.destroy()

    # ---------------- Игровой цикл ----------------

    def run(self):
        self._loop()

    def _loop(self):
        if not self.running:
            return
        try:
            self._tick()
        except Exception:
            self.running = False
            self._fatal()
            return
        if self.running:
            # ЕДИНСТВЕННАЯ точка планирования кадра. Раньше after() вызывался
            # и здесь, и в конце _tick(): каждый исполненный колбэк добавлял
            # два новых, tkinter исполняет все просроченные таймеры за один
            # цикл — очередь росла экспоненциально, окно «умирало» ещё на
            # загрузке, а память взрывалась.
            self._after_id = self.root.after(int(1000 / FPS), self._loop)

    def _fatal(self, step=""):
        """Аварийный экран вместо тихого зависания: текст + лог-файл."""
        try:
            with open(ERROR_LOG, "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
        except OSError:
            pass
        cv = self.canvas
        try:
            cv.delete("all")
            cv.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#1a1c2c", outline="")
            cv.create_text(WIDTH / 2, HEIGHT / 2 - 40, text=t("err_title"),
                           fill="#e43b44", font=font(20))
            msg = t("err_msg")
            if step:
                msg = "%s\n[%s]" % (msg, step)
            cv.create_text(WIDTH / 2, HEIGHT / 2 + 10, text=msg,
                           fill="#f4f4f4", font=font(11), width=420)
        except Exception:
            pass

    def _tick(self):
        now = self._now()
        frame_dt = clamp(now - self._last, 0.0, 0.25)
        self._last = now
        self.ui_time += frame_dt
        if self.state == ST_OVER:
            self.over_t = min(1.0, self.over_t + 2.5 * frame_dt)
        if self.fade > 0.0:
            self.fade = max(0.0, self.fade - 3.0 * frame_dt)

        update_particles(self, frame_dt)
        update_skids(self, frame_dt)
        if self.state in (ST_LOAD, ST_MENU, ST_GARAGE, ST_TRACKS, ST_SETTINGS,
                          ST_STORY, ST_TUNE, ST_KEYS):
            self.menu_dist += frame_dt * 140.0
            self.gar_off *= max(0.0, 1.0 - 6.0 * frame_dt)
            self.stat_fill = min(1.0, self.stat_fill + 2.0 * frame_dt)
            if self.buy_fx > 0:
                self.buy_fx -= frame_dt
                if random.random() < 0.5:
                    effects.spawn_sparkle(self, 240, 380)
        if self.gar_banner_t > 0.0:
            self.gar_banner_t -= frame_dt
        if self.tune_banner_t > 0.0:
            self.tune_banner_t -= frame_dt
        if self.mig_banner_t > 0.0:
            self.mig_banner_t -= frame_dt
        if self.banner_t > 0.0:
            self.banner_t -= frame_dt
        if self.state == ST_LOAD:
            self.load_t += frame_dt
            total = len(self._load_steps)
            # Шаги привязаны ко времени: шаг k выполняется, когда время загрузки
            # доходит до его отметки. Один маленький шаг за кадр — окно живо,
            # прогресс-бар отражает реально выполненную работу и не застревает.
            due = (self.load_done / total) * LOAD_TIME
            if self.load_done < total and self.load_t >= due:
                name, fn = self._load_steps[self.load_done]
                t0 = time.perf_counter()
                try:
                    fn()
                except Exception:
                    self.running = False
                    self._fatal(step=name)
                    return
                self._prof.append((name, (time.perf_counter() - t0) * 1000.0))
                self.load_done += 1
            step_ratio = self.load_done / total
            time_ratio = min(1.0, self.load_t / LOAD_TIME)
            cap = (self.load_done + 1) / total if self.load_done < total else 1.0
            self.load_ratio = min(time_ratio, cap)
            if step_ratio > self.load_ratio:
                self.load_ratio = step_ratio
            if self.load_done >= total and self.load_t >= LOAD_TIME:
                self.set_state(ST_MENU)
        elif self.state == ST_CUT:
            self.cut_t += frame_dt
        elif self.state == ST_DIALOG:
            self.dlg_t += frame_dt
        elif self.state == ST_GAME:
            acc = frame_dt
            steps = 0
            while acc >= DT and steps < MAX_STEPS:
                self.update_game(DT)
                acc -= DT
                steps += 1

        # Плавная стрелка спидометра (до конца загрузки stats ещё None)
        if self.stats is not None:
            target = self.speed / max(1.0, self.stats.power * 1.1)
            self.needle += (target - self.needle) * min(1.0, 6.0 * frame_dt)
        # Анимированный подсчёт очков
        if self.display_score < self.score:
            grow = (self.score - self.display_score) * 8.0 * frame_dt + 50.0 * frame_dt
            self.display_score = min(self.score, self.display_score + max(1, int(grow)))

        self.draw()

    # ---------------- Обновление мира ----------------

    def update_game(self, dt):
        if self.paused:
            return
        self.shake = max(0.0, self.shake - 30.0 * dt)
        if self.go_flash > 0:
            self.go_flash = max(0.0, self.go_flash - dt)
        if self.wfx:
            self.wfx.update(dt)
        if self.countdown > 0:
            self.countdown -= dt
            if self.countdown <= 0.0:
                self.go_flash = 1.0
            return

        track = self.track
        stats = self.stats
        w_grip = weather_grip(self.weather)
        sens = self.save.data["sensitivity"]
        stars = track.stars_for(stats.cls)
        grip_f, power_f = tracks_suit(stars)

        # --- Пит-стоп: ремонт на следующем круге ---
        if self.pitting:
            self.pit_t -= dt
            self.speed = max(0.0, self.speed - 400.0 * dt)
            self.dist += self.speed * dt
            half = track.width_at(self.dist) / 2
            pit_x = track.center_x(self.dist) + half - 40
            self.player_x += (pit_x - self.player_x) * min(1.0, 3.0 * dt)
            if self.pit_t <= 0:
                self.pitting = False
                self.broken = None
                self.health = min(HEALTH_MAX, self.health + 20)
                self.invuln = 1.0
                self.banner = t("pit_done")
                self.banner_t = 1.6
            return

        # --- Скорость: прокачка + пригодность класса + NOS ---
        power_eff = stats.power * power_f
        if self.broken == "radiator":
            power_eff *= 0.72
        cruise = min(power_eff, track.base_speed + min(160.0, self.dist * 0.004))
        self.nos_active = bool(
            "nos" in self.keys and self.car.nos
            and self.nos >= NOS_MIN_FILL and self.speed > 10.0)
        if self.nos_active:
            self.nos = max(0.0, self.nos - NOS_DRAIN * dt)
            if self.nos <= 0.0:
                self.nos_active = False
        target = cruise
        accel_eff = stats.accel
        if "space" in self.keys:
            target = power_eff * 1.08
        elif "up" in self.keys:
            target = min(power_eff, cruise + 40.0)
        if self.nos_active:
            target = min(power_eff * NOS_SPEED, target * NOS_SPEED)
            accel_eff *= NOS_ACCEL
            self.shake = max(self.shake, 2.0)
        if "down" in self.keys:
            self.speed = max(0.0, self.speed - stats.brake * dt)
        elif self.speed < target:
            self.speed = min(target, self.speed + accel_eff * dt)
        else:
            self.speed = max(target, self.speed - accel_eff * 0.6 * dt)
        if self.speed > 380.0:
            self.shake = max(self.shake, min(3.0, (self.speed - 380.0) * 0.03))

        prev_dist = self.dist
        self.dist += self.speed * dt

        # --- Руль: чувствительность + погода + покрытие + класс + поломка ---
        grip_steer = 0.55 + 0.45 * w_grip * track.grip * grip_f
        handling_eff = stats.handling
        if self.broken == "suspension":
            grip_steer *= 0.7
            handling_eff *= 0.7
        dx = 0.0
        if "left" in self.keys:
            dx -= 1.0
        if "right" in self.keys:
            dx += 1.0
        center = track.center_x(self.dist)
        speed_k = 0.5 + 0.5 * min(1.0, self.speed / 200.0)
        if dx:
            # Плавный набор поворота: руль доходит до полного за ~0.1 с
            self.steer_v += (dx - self.steer_v) * min(1.0, 10.0 * dt)
        elif abs(self.steer_v) > 0.02:
            # Лёгкий дрифт: машина доезжает вбок по инерции после отпускания
            self.steer_v *= max(0.0, 1.0 - 6.0 * dt)
        else:
            self.steer_v = 0.0
        if self.steer_v:
            self.player_x += (self.steer_v * handling_eff * sens * grip_steer
                              * speed_k * dt)
        road_dx = center - track.center_x(prev_dist)
        self.player_x += road_dx * 0.55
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

        # --- NOS: реген за чистую езду + пламя выхлопа ---
        if self.car.nos and not self.nos_active and not offroad:
            self.nos = min(NOS_MAX, self.nos + NOS_REGEN * dt)
        if self.nos_active and int(self.ui_time * 30) % 2 == 0:
            spawn_flame(self, self.player_x, PLAYER_CY + 16)

        # --- Дым поломки ---
        if self.broken:
            self.smoke_t += dt
            if self.smoke_t > 0.12:
                self.smoke_t = 0.0
                spawn_smoke(self, self.player_x, PLAYER_CY - 22)

        self.score += self.speed * dt * 0.06 * self.mult
        if self.invuln > 0:
            self.invuln -= dt
        if self.bump_cd > 0:
            self.bump_cd -= dt
        if self.hit_src_t > 0:
            self.hit_src_t -= dt

        # --- Круги, чекпоинты и финиш ---
        if track.laps:
            new_lap = int(self.dist // track.lap_len)
            if new_lap > self.lap:
                self.lap = new_lap
                self.banner = t("lap", min(self.lap + 1, track.laps), track.laps)
                self.banner_t = 1.4
                self.score += 100
                self.nos = min(NOS_MAX, self.nos + NOS_LAP)
                if self.mode == MODE_TIME:
                    self.time_left += TA_LAP_BONUS
            if self.dist >= track.laps * track.lap_len:
                self.finish("race")
                return
        elif self.mode == MODE_TIME and self.dist >= self.next_checkpoint_d:
            self.time_left += CHECKPOINT_TIME
            self.score += CHECKPOINT_SCORE
            self.nos = min(NOS_MAX, self.nos + NOS_CHECKPOINT)
            self.banner = t("checkpoint", CHECKPOINT_TIME)
            self.banner_t = 1.2
            self.next_checkpoint_d += CHECKPOINT_GAP

        # --- Таймер режима «На время» ---
        if self.mode == MODE_TIME:
            self.time_left -= dt
            if self.time_left <= 0:
                self.finish("time")
                return
            ctx = self.campaign_ctx
            if ctx and ctx["event"].get("target") \
                    and self.dist >= ctx["event"]["target"]:
                self.finish("race")
                return

        # --- Спавн сущностей ---
        self._spawn_all(track)

        # --- Ушедшие назад декорации (раньше список рос весь заезд — утечка) ---
        if self.decos and self.decos[0]["dist"] < self.dist - 250:
            self.decos = [d for d in self.decos
                          if d["dist"] >= self.dist - 250]

        # --- Трафик ---
        # Плавный поток: не догоняем впереди идущего, держим дистанцию
        ordered = sorted(self.traffic, key=lambda e: -e["dist"])
        leader = None
        for e in ordered:
            if leader is not None:
                gap = leader["dist"] - e["dist"]
                if gap < 90.0:
                    e["speed"] = min(e["speed"], leader["speed"])
                if gap < 55.0:
                    e["dist"] = leader["dist"] - 55.0
            leader = e
        for e in list(self.traffic):
            e["dist"] += e["speed"] * dt
            tx = track.center_x(e["dist"]) + e["lane"] * max(20.0, track.width_at(e["dist"]) / 2 - 30)
            e["x"] += clamp(tx - e["x"], -60 * dt, 60 * dt)
            if e["dist"] < self.dist - 150:
                self.traffic.remove(e)
                continue
            sw = SPRITES[e["sprite"]][0] * 3
            sh = SPRITES[e["sprite"]][1] * 3
            # Коллизия в экранных координатах: y — низ спрайта, как в отрисовке.
            y = HEIGHT - (e["dist"] - self.dist)
            if (y - sh < PLAYER_CY - 4 and y > PLAYER_CY - stats.h + 4
                    and abs(self.player_x - e["x"]) < (stats.w + sw) / 2 - 4):
                self.traffic.remove(e)
                if self.invuln <= 0:
                    self.hits += 1
                    speed_before = self.speed
                    self.health -= DAMAGE_TRAFFIC + min(10.0, self.speed / 40.0)
                    self.invuln = INVULN_TIME
                    self.mult = 1.0
                    self.speed *= 0.55
                    self.shake = 9.0
                    self.hit_src = t("src_car")
                    self.hit_src_t = 1.2
                    spawn_sparks(self, self.player_x, PLAYER_CY, 16)
                    self._maybe_break(speed_before)
                    if self.health <= 0:
                        self.finish("wreck")
                        return

        # --- Соперники ---
        if self.rivals:
            update_rivals(self, dt, 1.0)
            for r in self.rivals:
                ry = HEIGHT - (r.dist - self.dist)
                if self.bump_cd <= 0 and (
                        ry - r.h < PLAYER_CY - 4 and ry > PLAYER_CY - stats.h + 4
                        and abs(self.player_x - r.x) < (stats.w + r.w) / 2 - 4):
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
            py = HEIGHT - (p["dist"] - self.dist)
            if (PLAYER_CY - stats.h - 10 < py < PLAYER_CY + 10
                    and abs(self.player_x - p["x"]) < stats.w / 2 + 12):
                self.pickups.remove(p)
                if p["kind"] == "coin":
                    self.run_coins += 1
                    self.score += 25
                    self.nos = min(NOS_MAX, self.nos + NOS_PICKUP)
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
            oy = HEIGHT - (o["dist"] - self.dist)
            if (self.invuln <= 0 and oy + 8 > PLAYER_CY - stats.h + 4
                    and oy - 8 < PLAYER_CY - 4
                    and abs(self.player_x - o["x"]) < (stats.w + 24) / 2 - 4):
                self.obstacles.remove(o)
                speed_before = self.speed
                self.hits += 1
                self.health -= DAMAGE_OBSTACLE
                self.invuln = INVULN_TIME
                self.mult = 1.0
                self.speed *= 0.75
                self.shake = 6.0
                self.hit_src = t("src_obstacle")
                self.hit_src_t = 1.2
                spawn_sparks(self, self.player_x, PLAYER_CY, 8)
                self._maybe_break(speed_before)
                if self.health <= 0:
                    self.finish("wreck")
                    return

        # --- Вход в пит-зону: время ремонта зависит от тяжести повреждений ---
        if track.laps and self.broken:
            in_zone = (self.dist % track.lap_len) > track.lap_len - PIT_ZONE
            if in_zone:
                self.pitting = True
                severity = (HEALTH_MAX - self.health) / HEALTH_MAX
                self.pit_t = min(PIT_MAX, PIT_MIN + (PIT_MAX - PIT_MIN) * severity)
                self.pit_total = self.pit_t
                self.banner = t("pit_enter")
                self.banner_t = 1.6

    def _maybe_break(self, speed_before):
        """Поломка ТОЛЬКО от сильного удара на скорости выше порога.
        Слабые касания и низкое здоровье машину больше не ломают."""
        if self.broken or self.pitting:
            return
        if speed_before < BREAK_SPEED_HIT:
            return
        if random.random() < BREAK_CHANCE:
            self.broken = random.choice(("radiator", "suspension"))
            self.banner = t("broken_radiator" if self.broken == "radiator"
                            else "broken_suspension")
            self.banner_t = 2.0
            self.shake = max(self.shake, 12.0)
            spawn_sparks(self, self.player_x, PLAYER_CY, 24)

    def _spawn_all(self, track):
        horizon = self.dist + HEIGHT + 200
        while self.next_traffic_d < horizon:
            d = self.next_traffic_d
            lane = random.uniform(-0.7, 0.7)
            self.traffic.append({
                "dist": d, "x": track.center_x(d) + lane * track.width_at(d) / 2 * 0.6,
                "lane": lane,
                "speed": track.traffic_speed * random.uniform(0.9, 1.05),
                "sprite": random.choice(SPR_TRAFFIC),
                "color": random.choice(SPR_COLORS),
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
        from game import campaign
        pos = player_position(self) if self.rivals else None
        # 3.0: доход умереннее, множитель за сложность трассы и бонус за чистую езду
        stars = max(1, self.track.stars)
        coins = (self.run_coins + int(self.score) // 80 + int(self.dist) // 40)
        coins = int(coins * (1.0 + (stars - 1) * 0.3))
        if self.hits == 0:
            coins = int(coins * 1.15)
        if pos:
            coins += RACE_REWARDS.get(pos, 25)
        self.save.data["coins"] += coins
        key = "%s_%s" % (self.mode, self.track.id)
        rows = list(self.save.data["scores"].get(key, []))
        prev_record = rows[0]["score"] if rows else None
        new_record = (not rows) or int(self.score) > rows[0]["score"]
        rows.append({"score": int(self.score), "dist": int(self.dist),
                     "car": self.car.id})
        rows.sort(key=lambda r: -r["score"])
        self.save.data["scores"][key] = rows[:5]
        self.save.save()

        results = {
            "reason": reason,
            "score": int(self.score),
            "coins": coins,
            "dist": int(self.dist),
            "record": new_record,
            "prev_record": prev_record,
            "pos": pos,
            "standings": standings(self) if self.rivals else None,
        }
        # --- Итоги кампании ---
        if self.campaign_ctx:
            ctx = self.campaign_ctx
            ev = ctx["event"]
            won = (reason == "race") and (
                ev["type"] != "race1" or pos == 1)
            clean = self.hits == 0
            results["campaign_reward"] = campaign.complete(
                self.save, ctx["ch"], ctx["ev"], won, clean)
            results["campaign"] = True
            results["hits"] = self.hits
        self.results = results
        self.set_state(ST_OVER)

    # ---------------- Отрисовка ----------------

    def draw(self):
        cv = self.canvas
        cv.begin_frame()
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
        elif st == ST_KEYS:
            screens.draw_keys(self)
        elif st == ST_STORY:
            story_screen.draw_story(self)
        elif st == ST_CUT:
            cutscene.draw_cutscene(self)
        elif st == ST_DIALOG:
            cutscene.draw_dialog(self)
        elif st == ST_TUNE:
            tune_screen.draw_tune(self)
        elif st == ST_GAME:
            self.draw_game()
        elif st == ST_OVER:
            screens.draw_over(self)
        fade_overlay(cv, self.fade)
        cv.end_frame()

    def draw_game(self):
        cv = self.canvas
        sx = int(random.uniform(-1, 1) * self.shake)
        sy = int(random.uniform(-1, 1) * self.shake)
        track = self.track
        stats = self.stats
        pal = self.pal

        # Дорога полосами (чередование газона + покрытие + разметка + погода)
        for y in range(-24, HEIGHT + 24, 24):
            wd = self.dist + (HEIGHT - y - sy)
            grass = pal["g_a"] if int(wd // 24) % 2 == 0 else pal["g_b"]
            cv.create_rectangle(0, y + sy, WIDTH, y + 24 + sy, fill=grass, outline="")
            cx = track.center_x(wd) + sx
            half = track.width_at(wd) / 2
            cv.create_rectangle(int(cx - half), y + sy, int(cx + half), y + 24 + sy,
                                fill=pal["road"], outline="")
            edge_l = int(cx - half)
            edge_r = int(cx + half)
            cv.create_rectangle(edge_l - 3, y + sy, edge_l, y + 24 + sy,
                                fill=pal["edge"], outline="")
            cv.create_rectangle(edge_r, y + sy, edge_r + 3, y + 24 + sy,
                                fill=pal["edge"], outline="")
            # Снег на обочинах
            if self.weather == "snow":
                cv.create_rectangle(edge_l - 9, y + sy, edge_l - 3, y + 24 + sy,
                                    fill="#f4f8ff", outline="")
                cv.create_rectangle(edge_r + 3, y + sy, edge_r + 9, y + 24 + sy,
                                    fill="#f4f8ff", outline="")
            # Лужи в дождь
            if self.weather == "rain" and int(wd // 96) % 4 == 0:
                cv.create_rectangle(int(cx - half * 0.4), y + sy + 6,
                                    int(cx + half * 0.1), y + 18 + sy,
                                    fill="#2a3a55", outline="")
            if int(wd // 48) % 2 == 0:
                cv.create_rectangle(int(cx) - 2, y + sy, int(cx) + 2, y + 24 + sy,
                                    fill=pal["mark"], outline="")

        # Линии кругов и чекпоинтов + пит-зона
        marks = []
        if track.laps:
            k = max(1, int(self.dist // track.lap_len) + 1)
            marks = [k * track.lap_len]
            zone_d = k * track.lap_len - PIT_ZONE
            yz = HEIGHT - (zone_d - self.dist) + sy
            if -10 < yz < HEIGHT + 10:
                cxz = track.center_x(zone_d) + sx
                halfz = track.width_at(zone_d) / 2
                cv.create_rectangle(int(cxz + halfz - 80), int(yz) - 8,
                                    int(cxz + halfz - 6), int(yz) + 8,
                                    fill="#2ce8f5", outline="#0f7f8a")
                txt(cv, cxz + halfz - 43, yz, "PIT", 9, "#0f3f4a")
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

        # Следы шин — строго под всеми объектами
        effects.draw_skids(self)

        # Нижний слой погоды: тонировка и конус фар (не глушит машины)
        if self.wfx:
            self.wfx.draw_under(cv, self.player_x + sx, PLAYER_CY + sy)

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

        # Препятствия, трафик, соперники и игрок — единый проход псевдо-глубины:
        # чем выше элемент на экране (дальше по дистанции), тем раньше рисуется.
        ents = []
        for o in self.obstacles:
            y = HEIGHT - (o["dist"] - self.dist) + sy
            if -20 < y < HEIGHT + 20:
                ents.append((y, "o", o))
        for e in self.traffic:
            y = HEIGHT - (e["dist"] - self.dist) + sy
            if -40 < y < HEIGHT + 40:
                ents.append((y, "t", e))
        for r in self.rivals:
            y = HEIGHT - (r.dist - self.dist) + sy
            if -40 < y < HEIGHT + 40:
                ents.append((y, "r", r))
        blink = self.invuln > 0 and int(self.ui_time * 10) % 2 == 0
        if not blink:
            ents.append((PLAYER_CY + sy, "p", None))
        ents.sort(key=lambda it: it[0])
        for y, kind, obj in ents:
            if kind == "o":
                x = obj["x"] + sx
                cv.create_rectangle(x - 12, y - 8, x + 12, y + 8,
                                    fill="#feae34", outline="#20223a")
                cv.create_rectangle(x - 8, y - 4, x - 2, y + 4,
                                    fill="#20223a", outline="")
                cv.create_rectangle(x + 2, y - 4, x + 8, y + 4,
                                    fill="#20223a", outline="")
            elif kind == "t":
                draw_sprite(cv, obj["x"] + sx, y, SPRITES[obj["sprite"]], 3,
                            obj["color"])
            elif kind == "r":
                cv.create_oval(obj.x + sx - obj.w / 2, y - 4,
                               obj.x + sx + obj.w / 2, y + 4,
                               fill=COL_SHADOW, outline="")
                draw_sprite(cv, obj.x + sx, y, obj.car.sprite, 3, obj.color,
                            stripe=True)
            else:
                px = self.player_x + sx
                cv.create_oval(px - stats.w / 2, PLAYER_CY + sy + 10,
                               px + stats.w / 2, PLAYER_CY + sy + 18,
                               fill=COL_SHADOW, outline="")
                draw_sprite(cv, px, PLAYER_CY + sy, self.car.sprite, 3,
                            self.car.color, stripe=self.car.stripe)
                if self.weather == "night":
                    # Контур-подсветка: игрок читается на любой тёмной палитре
                    cv.create_oval(px - stats.w / 2 - 3, PLAYER_CY + sy - stats.h - 2,
                                   px + stats.w / 2 + 3, PLAYER_CY + sy + 4,
                                   outline="#ffe9a8", width=2)

        # Подпись источника последнего удара
        if self.hit_src_t > 0:
            txt(cv, self.player_x + sx, PLAYER_CY + sy + 34,
                t("hit_source", self.hit_src), 9, COL_DANGER)

        # Пит-стоп: прогресс-бар ремонта и механик-пиксель у боксов
        if self.pitting:
            total = max(0.001, self.pit_total)
            ratio = 1.0 - max(0.0, self.pit_t) / total
            bar(cv, self.player_x + sx - 40, PLAYER_CY + sy - stats.h - 26,
                80, 10, ratio, COL_GOOD)
            mech_x = (track.center_x(self.dist)
                      + track.width_at(self.dist) / 2 - 18 + sx)
            wig = int(self.ui_time * 6) % 2
            my = PLAYER_CY + sy - 6 + wig
            cv.create_rectangle(mech_x - 4, my - 14, mech_x + 4, my - 4,
                                fill="#ffcd75", outline="")
            cv.create_rectangle(mech_x - 5, my - 4, mech_x + 5, my + 8,
                                fill="#2f5fd0", outline="")
            cv.create_rectangle(mech_x - 8 + wig * 2, my - 10,
                                mech_x - 4 + wig * 2, my - 7,
                                fill="#ffcd75", outline="")
            cv.create_rectangle(mech_x + 4 - wig * 2, my - 10,
                                mech_x + 8 - wig * 2, my - 7,
                                fill="#ffcd75", outline="")

        # Линии скорости NOS
        if self.nos_active:
            for i in range(6):
                ly = 120 + (i * 97 + int(self.ui_time * 900)) % 460
                lw = 30 + (i * 13) % 40
                lx = 30 if i % 2 == 0 else WIDTH - 30 - lw
                cv.create_rectangle(lx, ly, lx + lw, ly + 3,
                                    fill="#2ce8f5", outline="")

        # Частицы поверх машин: искры и пыль читаются как источник события
        effects.draw_particles(self, sy, sx)
        if self.wfx:
            self.wfx.draw(cv, self.player_x + sx, PLAYER_CY + sy)

        # HUD — самый верхний слой, ничто его не перекрывает
        screens.draw_hud(self)

        # Баннер события
        if self.banner_t > 0:
            col = COL_ACCENT if int(self.ui_time * 6) % 2 else COL_TEXT
            txt(cv, 240, 200 - int((1.4 - self.banner_t) * 14), self.banner, 20, col)

        # Обратный отсчёт со светофором 3-2-1-GO
        if self.countdown > 0 or self.go_flash > 0:
            from ui.widgets import dim, panel
            dim(cv, "gray25")
            panel(cv, 168, 196, 144, 52)
            if self.countdown > 0:
                lit = max(1, 3 - int(self.countdown))
                txt(cv, 240, 296, str(int(self.countdown) + 1), 48, COL_ACCENT)
                txt(cv, 240, 352, t("get_ready"), 14, COL_TEXT)
            else:
                lit = 3
                if int(self.go_flash * 8) % 2:
                    txt(cv, 240, 296, t("go"), 40, COL_GOOD)
            cols = ("#e43b44", "#ffcd75", "#63c74d")
            for i, c in enumerate(cols):
                on = i < lit
                cv.create_oval(204 + i * 36 - 13, 210, 204 + i * 36 + 13, 236,
                               fill=c if on else "#20284f",
                               outline="#f4f4f4" if on else "#8b93b0")

        if self.paused:
            screens.draw_pause(self)


def tracks_suit(stars):
    """Множители (сцепление, мощность) по звёздам пригодности."""
    from tracks.models import suit_factor
    return suit_factor(stars)


SPR_TRAFFIC = ["hatch", "sedan", "van", "pickup", "muscle"]
SPR_COLORS = ["#7d8aa0", "#9a4f5f", "#4e6e8e", "#7a6a56", "#5b6e5b"]
