"""JSON-сохранение: устойчиво к порче файла, с миграцией формата до v2.0."""

import json
import os

from cars import CAR_IDS
from game.constants import TUNE_LEVELS
from game.inputs import ACTIONS
from game.utils import clamp
from tracks import TRACKS, WEATHERS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PATH = os.path.join(ROOT, "racey_save.json")

# Миграция имён машин из формата до v1.0
OLD_CAR_MAP = {
    "sedan": "pico", "compact": "vektor", "van": "travian", "pickup": "bison",
    "muscle": "vulkan", "buggy": "bulldog", "sport": "kvarts", "f1": "apex_f1",
}

# Миграция id машин v1.0 -> v2.0 (реальные модели)
OLD_MAP_2 = {
    "pico": "golf", "vektor": "clio", "travian": "defender",
    "bison": "wrangler", "kruzer": "landcruiser", "retro": "camaro",
    "golden": "camry", "bulldog": "niva", "vulkan": "mustang",
    "reaptor": "camaro", "kvarts": "supra", "neuro": "p911",
    "zenith": "nissanz", "phantom": "huracan", "kometa": "f488",
    "apex_f1": "mclaren",
}


def _migrate_car(cid):
    cid = OLD_CAR_MAP.get(cid, cid)
    return OLD_MAP_2.get(cid, cid)


class SaveManager:
    def __init__(self, path=None):
        self.path = path or os.environ.get("RACEY_SAVE") or DEFAULT_PATH
        self.data = self._load()

    def _default(self):
        return {
            "version": "2.0",
            "coins": 0,
            "templates": 0,
            "owned": ["golf"],
            "selected_car": "golf",
            "selected_track": 0,
            "selected_mode": "classic",
            "sensitivity": 1.0,
            "lang": "ru",
            "binds": {},
            "weathers": {},
            "scores": {},
            "upgrades": {},
            "campaign": {"ch": 0, "ev": 0, "done": False},
            "migrated_from": None,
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

        # --- Миграция: до v1.0 (нет версии) и v1.0 -> v2.0 ---
        ver = str(raw.get("version", ""))
        migrated = None
        if ver not in ("2.0",):
            migrated = "1.0"
            owned = raw.get("owned")
            if isinstance(owned, list):
                raw["owned"] = [_migrate_car(c) for c in owned if isinstance(c, str)]
            sel = raw.get("selected_car")
            if isinstance(sel, str):
                raw["selected_car"] = _migrate_car(sel)

        coins = raw.get("coins", 0)
        data["coins"] = coins if isinstance(coins, int) and coins >= 0 else 0
        tpl = raw.get("templates", 0)
        data["templates"] = tpl if isinstance(tpl, int) and tpl >= 0 else 0
        owned = raw.get("owned", [])
        if isinstance(owned, list):
            owned = [c for c in owned if isinstance(c, str) and c in CAR_IDS]
        data["owned"] = owned or ["golf"]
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
        lang = raw.get("lang")
        data["lang"] = lang if lang in ("ru", "en") else "ru"

        binds = {}
        if isinstance(raw.get("binds"), dict):
            for act, b in raw["binds"].items():
                if act in ACTIONS and isinstance(b, dict):
                    binds[act] = {"sym": str(b.get("sym", "")),
                                  "code": b.get("code")}
        data["binds"] = binds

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

        upgrades = {}
        if isinstance(raw.get("upgrades"), dict):
            for cid, parts in raw["upgrades"].items():
                if cid not in CAR_IDS or not isinstance(parts, dict):
                    continue
                row = {}
                for part, lvl in parts.items():
                    try:
                        lv = int(lvl)
                    except (TypeError, ValueError):
                        continue
                    if 0 <= lv <= TUNE_LEVELS:
                        row[part] = lv
                if row:
                    upgrades[cid] = row
        data["upgrades"] = upgrades

        camp = raw.get("campaign")
        if isinstance(camp, dict):
            try:
                ch = max(0, int(camp.get("ch", 0)))
                ev = max(0, int(camp.get("ev", 0)))
            except (TypeError, ValueError):
                ch, ev = 0, 0
            data["campaign"] = {"ch": ch, "ev": ev,
                                "done": bool(camp.get("done"))}
        data["migrated_from"] = migrated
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
