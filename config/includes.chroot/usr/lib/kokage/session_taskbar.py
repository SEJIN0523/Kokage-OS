"""kokage-taskbar — the single LXQt taskbar's position, size, icon size, spacing and auto-hide.

Contract: native/kokage-control/BACKENDS.md §3 (kokage-taskbar).
Only the first panel of ~/.config/lxqt/panel.conf and its taskbar plugin are edited,
line by line, so pinned apps, start-menu favourites and other panels stay byte-identical.
lxqt-panel does not re-read panel keys while running, so the panel module is restarted
through the LXQt session (no new process stays behind).
"""
import os
import re
import subprocess
import time
from pathlib import Path

from backend import Failure, commit, require

SIZES = {"small": 40, "medium": 48, "large": 56}
SPACING = {"compact": 40, "normal": 44, "wide": 52}
ICONS = (24, 28, 32)
POSITIONS = {"bottom": "Bottom", "top": "Top", "left": "Left", "right": "Right"}
DEFAULTS = {"position": "bottom", "size": "medium", "icon_size": 28, "spacing": "normal", "autohide": False}


def config_path():
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "lxqt/panel.conf"


def sections(text):
    """[section] → {key: value}, keeping the raw keys (QSettings uses backslashes)."""
    result, current = {}, None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = result.setdefault(stripped[1:-1], {})
        elif current is not None and "=" in line and not stripped.startswith(("#", ";")):
            key, value = line.split("=", 1)
            current[key.strip()] = value.strip()
    return result


def layout(text):
    data = sections(text)
    panels = [p.strip() for p in data.get("General", {}).get("panels", "").split(",") if p.strip()]
    panel = panels[0] if panels else None
    require(panel and panel in data, "작업 표시줄 설정을 찾지 못했습니다.", "UNSUPPORTED")
    plugins = [p.strip() for p in data[panel].get("plugins", "").split(",") if p.strip()]
    taskbar = next((p for p in plugins if data.get(p, {}).get("type", p) == "taskbar"), None)
    launcher = next((p for p in plugins if data.get(p, {}).get("type", p) == "quicklaunch"), None)
    return data, panel, taskbar, launcher


def closest(mapping, value, default):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return min(mapping, key=lambda k: abs(mapping[k] - number))


def read_status(text):
    data, panel, taskbar, launcher = layout(text)
    p = data[panel]
    pinned = []
    if launcher:
        q = data.get(launcher, {})
        for index in range(1, int(q.get("apps\\size", "0") or 0) + 1):
            desktop = q.get(f"apps\\{index}\\desktop", "")
            if desktop:
                pinned.append(desktop)
    icon = int(p.get("iconSize", DEFAULTS["icon_size"]) or DEFAULTS["icon_size"])
    return {
        "position": next((k for k, v in POSITIONS.items() if v == p.get("position", "Bottom")), "bottom"),
        "size": closest(SIZES, p.get("panelSize"), DEFAULTS["size"]),
        "icon_size": min(ICONS, key=lambda s: abs(s - icon)),
        "spacing": closest(SPACING, data.get(taskbar, {}).get("buttonWidth") if taskbar else None, DEFAULTS["spacing"]),
        "autohide": p.get("hidable", "false").lower() == "true",
        "pinned": pinned,
    }


def edit(text, section, values):
    """Set keys inside one [section]; everything else stays as it was."""
    lines = text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    start = next((i for i, l in enumerate(lines) if l.strip() == f"[{section}]"), None)
    if start is None:
        lines += ["\n", f"[{section}]\n"] + [f"{k}={v}\n" for k, v in values.items()]
        return "".join(lines)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
    pending = dict(values)
    for i in range(start + 1, end):
        key = lines[i].split("=", 1)[0].strip() if "=" in lines[i] else None
        if key in pending:
            lines[i] = f"{key}={pending.pop(key)}\n"
    insert = end
    while insert > start + 1 and not lines[insert - 1].strip():
        insert -= 1
    lines[insert:insert] = [f"{k}={v}\n" for k, v in pending.items()]
    return "".join(lines)


def change(text, key, value):
    """Return (new_text, expected_status_value)."""
    data, panel, taskbar, _ = layout(text)
    if key == "position":
        require(value in POSITIONS)
        return edit(text, panel, {"position": POSITIONS[value]}), value
    if key == "size":
        require(value in SIZES)
        return edit(text, panel, {"panelSize": SIZES[value]}), value
    if key == "icon_size":
        require(value in {str(s) for s in ICONS})
        return edit(text, panel, {"iconSize": value}), int(value)
    if key == "spacing":
        require(value in SPACING)
        require(taskbar, "작업 표시줄에 창 단추 영역이 없습니다.", "UNSUPPORTED")
        return edit(text, taskbar, {"buttonWidth": SPACING[value]}), value
    require(key == "autohide" and value in ("true", "false"))
    return edit(text, panel, {"hidable": value, "visible-margin": "true"}), value == "true"


def restart_panel():
    """Restart only lxqt-panel through the LXQt session. Outside LXQt the file is still saved."""
    def call(method):
        return subprocess.run(["dbus-send", "--session", "--print-reply", "--dest=org.lxqt.session", "/LXQtSession",
                               f"org.lxqt.session.{method}", "string:lxqt-panel.desktop"],
                              capture_output=True, text=True, timeout=8).returncode == 0
    try:
        if not call("stopModule"):
            return False
        time.sleep(0.4)
        return call("startModule")
    except (OSError, subprocess.TimeoutExpired):
        return False


def taskbar(args, dry):
    path = config_path()
    if args == ["status"]:
        source = path if path.exists() else Path("/etc/xdg/lxqt/panel.conf")
        require(source.exists(), "작업 표시줄 설정을 찾지 못했습니다.", "UNSUPPORTED")
        return read_status(source.read_text(encoding="utf-8"))
    require(len(args) == 2 and args[0] == "set" and "=" in args[1])
    key, value = args[1].split("=", 1)
    require(re.fullmatch(r"[a-z_]+", key) and key in DEFAULTS)
    require(path.exists(), "작업 표시줄 설정 파일이 없습니다. 한 번 로그인한 뒤 다시 시도하세요.", "UNSUPPORTED")
    before = path.read_bytes()
    after, expected = change(before.decode("utf-8"), key, value)
    if dry:
        return {"dry_run": True, "key": key, "value": expected}
    commit(path, before, after.encode("utf-8"))
    observed = read_status(after)
    if observed[key] != expected:
        commit(path, after.encode("utf-8"), before)
        raise Failure("바꾼 작업 표시줄 설정을 확인하지 못했습니다.")
    observed["restarted"] = restart_panel()
    return observed
