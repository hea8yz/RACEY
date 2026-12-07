"""
Ввод RACEY: действия не зависят от раскладки клавиатуры.

Приоритет сопоставления:
  1) пользовательские привязки (keysym или keycode) из сохранения;
  2) наборы keysym (английская и русская раскладки + модификаторы);
  3) физические keycode популярных платформ (Windows VK / X11).

Пользовательская привязка хранится как {"sym": "<keysym>", "code": <keycode>}.
"""

ACTIONS = ("left", "right", "up", "down", "nos")

ACT_KEYS = {
    "act_left": "left", "act_right": "right", "act_up": "up",
    "act_down": "down", "act_nos": "nos",
}

# keysym-наборы (в нижнем регистре)
ACTION_SYMS = {
    "left": {"left", "a", "ф", "kp_left"},
    "right": {"right", "d", "в", "kp_right"},
    "up": {"up", "w", "ц", "kp_up"},
    "down": {"down", "s", "ы", "kp_down"},
    "nos": {"shift_l", "shift_r", "shift", "control_l", "control_r"},
}

# keycode-наборы: Windows (VK) и X11
ACTION_CODES = {
    "left": {37, 113, 100},
    "right": {39, 114, 102},
    "up": {38, 111, 98},
    "down": {40, 116, 104},
    "nos": {16, 17, 50, 62, 37, 109, 105},
}

# keycode из псевдо-русской раскладки Windows: физические W/A/S/D совпадают,
# поэтому отдельный набор не нужен — keysym-набор покрывает русские буквы.


def default_bind(action):
    sym = sorted(ACTION_SYMS[action])[0]
    code = sorted(ACTION_CODES[action])[0]
    return {"sym": sym, "code": code}


def match(action, event, binds):
    """Сопоставляет событие tkinter с действием. True/False."""
    b = binds.get(action)
    if isinstance(b, dict):
        sym = str(b.get("sym", "")).lower()
        if sym and event.keysym.lower() == sym:
            return True
        try:
            if b.get("code") is not None and int(b.get("code")) == int(event.keycode):
                return True
        except (TypeError, ValueError):
            pass
        return False
    if event.keysym.lower() in ACTION_SYMS[action]:
        return True
    return event.keycode in ACTION_CODES[action]


def event_action(event, binds):
    """Canonical action name for the event, or None."""
    for act in ACTIONS:
        if match(act, event, binds):
            return act
    return None


def bind_label(save, action):
    """Читаемое имя привязки действия."""
    b = save.data.get("binds", {}).get(action)
    if isinstance(b, dict) and b.get("sym"):
        label = str(b["sym"]).replace("shift_", "Shift ").replace("_", " ")
        return label.upper() if len(label) <= 3 else label.capitalize()
    syms = sorted(ACTION_SYMS[action])
    pretty = {"shift_l": "Shift", "shift_r": "RShift", "control_l": "Ctrl",
              "control_r": "RCtrl"}
    return pretty.get(syms[0], syms[0].capitalize())


def set_bind(save, action, event):
    binds = save.data.setdefault("binds", {})
    binds[action] = {"sym": event.keysym.lower(), "code": int(event.keycode)}
    save.save()


def reset_binds(save):
    save.data["binds"] = {}
    save.save()
