"""JSON-сохранение: устойчиво к порче файла, с миграцией формата до v1.0."""

import json
import os

from cars import CAR_IDS
from game.utils import clamp
from tracks import TRACKS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PATH = os.path.join(ROOT, "racey_save.json")

# Миграция имён машин из формата до v1.0
OLD_CAR_MAP = {
    "sedan": "pico", "compact": "vektor", "van": "travian", "pickup": "bison",
    "muscle": "vulkan", "buggy": "bulldog", "sport": "kvarts", "f1": "apex_f1",
}


class SaveManager:
    def __init__(self, path=None):
        self.path = path or os.environ.get("RACEY_SAVE") or DEFAULT_PATH
        self.data = self._load()

    def _default(self):
        return {
            "version": "1.0",
            "coins": 0,
            "owned": ["pico"],
            "selected_car": "pico",
            "selected_track": 0,
            "selected_mode": "classic",
            "sensitivity": 1.0,
            "weathers": {},
            "scores": {},
        }

    def _load(self):
        data = self._default()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            return data
        if not isinstance(raw, dict):
            return data

        # --- Миграция старого формата (имена машин и отсутствие версии) ---
        if "version" not in raw:
            owned = raw.get("owned")
            if isinstance(owned, list):
                raw["owned"] = [OLD_CAR_MAP.get(c, c) for c in owned if isinstance(c, str)]
            sel = raw.get("selected_car")
            if isinstance(sel, str):
                raw["selected_car"] = OLD_CAR_MAP.get(sel, sel)
            raw["version"] = "1.0"

        coins = raw.get("coins", 0)
        data["coins"] = coins if isinstance(coins, int) and coins >= 0 else 0
        owned = raw.get("owned", [])
        if isinstance(owned, list):
            owned = [c for c in owned if isinstance(c, str) and c in CAR_IDS]
        data["owned"] = owned or ["pico"]
        sel = raw.get("selected_car")
        data["selected_car"] = sel if sel in data["owned"] else data["owned"][0]
        st = raw.get("selected_track", 0)
        data["selected_track"] = st if isinstance(st, int) and 0 <= st < len(TRACKS) else 0
        mode = raw.get("selected_mode")
        data["selected_mode"] = mode if mode in ("classic", "time", "race") else "classic"
        sens = raw.get("sensitivity", 1.0)
        try:
            data["sensitivity"] = clamp(float(sens), 0.5, 2.0)
        except (TypeError, ValueError):
            data["sensitivity"] = 1.0

        weathers = raw.get("weathers", {})
        clean_w = {}
        if isinstance(weathers, dict):
            for key, wid in weathers.items():
                if isinstance(key, str) and isinstance(wid, str) and wid in WEATHERS:
                    clean_w[key] = wid
        data["weathers"] = clean_w

        scores = raw.get("scores", {})
        clean = {}
        if isinstance(scores, dict):
            for key, lst in scores.items():
                if isinstance(key, str) and isinstance(lst, list):
                    rows = [r for r in lst if isinstance(r, dict)
                            and isinstance(r.get("score"), int)]
                    rows.sort(key=lambda r: -r["score"])
                    clean[key] = rows[:5]
        data["scores"] = clean
        return data

    def save(self):
        """Атомарная запись через временный файл; ошибка не ломает игру."""
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    def best(self, key):
        rows = self.data["scores"].get(key)
        return rows[0]["score"] if rows else 0
