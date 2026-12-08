#!/usr/bin/python3 -I
"""Bring an existing account's Fcitx5 setup up to the Kokage defaults once.

/etc/skel only reaches accounts created after an image was built, so accounts
from 1.0.0/1.0.1 kept Fcitx5's own defaults and Right Alt never switched
한/영. This runs at login, changes only values the user has not customised
(missing, or still Fcitx5's stock value), never touches anything else, and
leaves a marker so it runs once.
"""
import os, shutil, subprocess, sys
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
FCITX = CONFIG / "fcitx5"
MARKER = CONFIG / "kokage" / "input-migrated-1"
SKEL = Path("/etc/skel/.config/fcitx5")
STOCK_TRIGGERS = ({}, {"0": "Control+space", "1": "Zenkaku_Hankaku", "2": "Hangul"})
OURS = {"0": "Hangul", "1": "Alt_R", "2": "Control+space"}


def parse(text):
    """Fcitx5 INI → ordered {section: {key: value}}, keeping comments out."""
    sections, current = {"": {}}, ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections.setdefault(current, {})
        elif "=" in line:
            key, value = line.split("=", 1)
            sections.setdefault(current, {})[key] = value
    return sections


def dump(sections):
    out = []
    for name, values in sections.items():
        if not name and not values:
            continue
        if name:
            out.append(f"[{name}]")
        out += [f"{key}={value}" for key, value in values.items()]
        out.append("")
    return "\n".join(out)


def atomic(path, text):
    tmp = path.with_name(path.name + ".kokage-tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def migrate():
    changed = []
    FCITX.mkdir(parents=True, exist_ok=True)
    for name in ("config", "profile"):
        target = FCITX / name
        if not target.exists() and (SKEL / name).exists():
            shutil.copyfile(SKEL / name, target)
            changed.append(name)
    config_path = FCITX / "config"
    if "config" not in changed and config_path.exists():
        original = config_path.read_text(encoding="utf-8")
        data = parse(original)
        if data.get("Hotkey/TriggerKeys", {}) in STOCK_TRIGGERS:
            data["Hotkey/TriggerKeys"] = dict(OURS)
            data.setdefault("Hotkey", {}).setdefault("EnumerateWithTriggerKeys", "True")
        behavior = data.setdefault("Behavior", {})
        # Right Alt → Hangul only helps when Hangul is a trigger key.
        if not behavior.get("CustomXkbOption") and "Hangul" in data["Hotkey/TriggerKeys"].values() if "Hotkey/TriggerKeys" in data else False:
            behavior["OverrideXkbOption"] = "True"
            behavior["CustomXkbOption"] = "korean:ralt_hangul,korean:rctrl_hanja"
        text = dump(data)
        if parse(text) != parse(original):
            shutil.copyfile(config_path, config_path.with_name("config.kokage-backup"))
            atomic(config_path, text)
            changed.append("config")
    profile_path = FCITX / "profile"
    if "profile" not in changed and profile_path.exists():
        original = profile_path.read_text(encoding="utf-8")
        data = parse(original)
        items = [k for k in data if k.startswith("Groups/0/Items/")]
        if data.get("Groups/0") and not any(data[k].get("Name") == "hangul" for k in items):
            data[f"Groups/0/Items/{len(items)}"] = {"Name": "hangul", "Layout": ""}
            shutil.copyfile(profile_path, profile_path.with_name("profile.kokage-backup"))
            atomic(profile_path, dump(data))
            changed.append("profile")
    return changed


def main():
    if MARKER.exists():
        return 0
    try:
        changed = migrate()
    except (OSError, UnicodeDecodeError) as error:
        print(f"kokage-input: Fcitx5 설정 이전 실패: {error}", file=sys.stderr)
        return 0
    if changed and shutil.which("fcitx5-remote"):
        subprocess.run(["fcitx5-remote", "-r"], check=False, timeout=5,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    MARKER.parent.mkdir(parents=True, exist_ok=True)
    MARKER.write_text(",".join(changed) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
