"""Session keyboard preferences, using native X11 key events instead of modifier-only triggers."""
import json
import os
import re
import subprocess
import time
from pathlib import Path

import apple_keyboard as apple
from backend import Failure, atomic, require, run
import input_migrate as migration

CHOICES = ("right-alt", "right-command", "custom")


def config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kokage/keyboard.json"


def read_config():
    path = config()
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def rwin_available():
    # With swapped Option/Cmd, RWIN is not physical Command; do not remap the wrong key.
    return apple.supported() and apple.read(apple.SWAP) in ("0", "2") and bool(os.getenv("DISPLAY"))


def status():
    enabled = apple.supported()
    saved = read_config()
    choice = saved.get("switch_key", "right-alt")
    if choice not in CHOICES:
        choice = "custom"
    available = rwin_available()
    mapped = False
    if available:
        try:
            code = right_win()
            mapped = keysyms(code)[:1] == ["Hangul"] and not is_mod4(code)
        except (Failure, OSError, subprocess.TimeoutExpired):
            available = False
    return {"apple": enabled, "fnmode": apple.read(apple.FNMODE) if enabled else "",
            "saved_fnmode": apple.saved_mode() if enabled else "", "switch_key": choice,
            "right_command_available": available, "right_command_mapped": mapped}


def right_win():
    """Resolve RWIN via the live XKB keymap, not a guessed hardware keycode."""
    require(rwin_available(), "현재 키 배치에서 오른쪽 Command를 직접 매핑할 수 없습니다.", "UNSUPPORTED")
    mapping = run(["xkbcomp", "-xkb", os.environ["DISPLAY"], "-"])
    match = re.search(r"^\s*<RWIN>\s*=\s*(\d+);", mapping, re.M)
    require(match, "오른쪽 Command 키를 찾지 못했습니다.", "UNSUPPORTED")
    code = int(match[1])
    require(8 <= code <= 255)
    return code


def keysyms(code):
    text = run(["xmodmap", "-pke"])
    match = re.search(r"^keycode\s+" + str(code) + r"\s*=\s*(.*)$", text, re.M)
    require(match, "키 배치를 읽지 못했습니다.", "FAILED")
    return match[1].split()


def is_mod4(code):
    lines = run(["xmodmap", "-pm"]).splitlines()
    return any(re.search(r"\(0x0*" + format(code, "x") + r"\)", line, re.I)
               for line in lines if line.startswith("mod4"))


def map_right_command(wanted):
    code = right_win()
    symbols = keysyms(code)
    primary = symbols[0] if symbols else ""
    if not wanted and primary != "Hangul":
        return  # a custom mapping or an already restored key is not ours to change
    require(primary in ("Super_R", "Hangul") and set(symbols) <= {"Super_R", "Hangul", "NoSymbol"},
            "오른쪽 Command에 이미 사용자 지정 키가 있습니다.", "UNSUPPORTED")
    if wanted:
        if primary == "Super_R":
            if is_mod4(code):
                run(["xmodmap", "-e", "remove mod4 = Super_R"])
            try:
                run(["xmodmap", "-e", f"keycode {code} = Hangul"])
                require(keysyms(code)[0] == "Hangul" and not is_mod4(code), "한/영 키 설정 확인 실패", "FAILED")
            except (Failure, OSError, subprocess.TimeoutExpired):
                run(["xmodmap", "-e", f"keycode {code} = " + " ".join(symbols),
                     "-e", "add mod4 = Super_R"])
                raise
        else:
            require(not is_mod4(code), "Command가 보조키로 남아 있습니다.", "FAILED")
    elif primary == "Hangul":
        run(["xmodmap", "-e", f"keycode {code} = Super_R NoSymbol Super_R", "-e", "add mod4 = Super_R"])
        require(keysyms(code)[0] == "Super_R" and is_mod4(code), "Command 복구 확인 실패", "FAILED")


def ensure_trigger(right_alt=False):
    path = migration.FCITX / "config"
    if not path.is_file():
        raise Failure("Fcitx5 설정을 찾지 못했습니다.", "UNSUPPORTED")
    original = path.read_text(encoding="utf-8")
    data = migration.parse(original)
    section = data.setdefault("Hotkey/TriggerKeys", {})
    changed = False
    if "Hangul" not in section.values():
        next_id = max((int(k) for k in section if k.isdigit()), default=-1) + 1
        section[str(next_id)] = "Hangul"
        changed = True
    if right_alt:
        behavior = data.setdefault("Behavior", {})
        options = [x for x in behavior.get("CustomXkbOption", "").split(",") if x and x != "korean:ralt_hanja"]
        if "korean:ralt_hangul" not in options:
            options.append("korean:ralt_hangul")
        target = ",".join(options)
        if behavior.get("OverrideXkbOption") != "True" or behavior.get("CustomXkbOption") != target:
            behavior["OverrideXkbOption"] = "True"
            behavior["CustomXkbOption"] = target
            changed = True
    if not changed:
        return
    before = path.with_name("config.kokage-keyboard-backup")
    if not before.exists():
        before.write_text(original, encoding="utf-8")
    migration.atomic(path, migration.dump(data))
    try:
        run(["fcitx5-remote", "-r"])
    except Failure:
        # Fcitx5 may not be running yet; it will load the preference at startup.
        pass


def wait_fcitx():
    # Bounded, only when the user explicitly enabled this option: no resident agent.
    for _ in range(20):
        try:
            if run(["fcitx5-remote"], timeout=1) in ("1", "2"):
                return
        except (Failure, OSError, subprocess.TimeoutExpired):
            pass
        time.sleep(.15)


def restore(dry=False):
    if read_config().get("switch_key") != "right-command" or not rwin_available():
        return {"restored": False}
    if dry:
        return {"restored": True, "dry_run": True}
    wait_fcitx()
    ensure_trigger()
    map_right_command(True)
    return {"restored": True}


def set_value(key, value, dry=False):
    if key == "keyboard.fnmode":
        require(apple.supported(), "Apple 기능키 제어를 지원하지 않습니다.", "UNSUPPORTED")
        require(value in apple.MODES)
        if not dry:
            run(["pkexec", "/usr/lib/kokage/keyboard-helper", value], timeout=90)
            require(apple.read(apple.FNMODE) == value and apple.saved_mode() == value,
                    "기능키 모드 저장을 확인하지 못했습니다.", "FAILED")
        return {"setting": key, "value": value, "dry_run": dry}
    require(key == "keyboard.switch_key" and value in CHOICES)
    previous = read_config()
    if value == "right-command":
        require(rwin_available(), "맥북 Command 키 매핑을 지원하지 않습니다.", "UNSUPPORTED")
    if dry:
        return {"setting": key, "value": value, "dry_run": True}
    if value == "right-command":
        ensure_trigger()
        map_right_command(True)
    elif value == "right-alt":
        if rwin_available():
            map_right_command(False)
        ensure_trigger(right_alt=True)
        run(["setxkbmap", "-option", "korean:ralt_hangul"])
    elif rwin_available() and previous.get("switch_key") == "right-command":
        map_right_command(False)
    atomic(config(), {**previous, "switch_key": value})
    return {"setting": key, "value": value}
