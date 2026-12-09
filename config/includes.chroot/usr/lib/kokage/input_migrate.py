#!/usr/bin/python3 -I
"""Bring an existing account's Fcitx5 setup up to the Kokage defaults once.

/etc/skel only reaches accounts created after an image was built, so accounts
from 1.0.0/1.0.1 kept Fcitx5's own defaults and Right Alt never switched
한/영. This runs at login, changes only values the user has not customised
(missing, or still Fcitx5's stock value), never touches anything else, and
leaves a marker so it runs once.
"""
import os, shutil, subprocess, sys, time
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
FCITX = CONFIG / "fcitx5"
# Bumped when a migration is added or widened; every step only changes values the user
# has not customised, so running them again on an account is harmless.
# 4 (1.0.7): the top bar also recognises moved / trimmed 1.0.0–1.0.3 bars.
# 5 (1.0.8): Windows key (Super_L) opens the start menu, Alt+F4 → kokage-close; shortcut
#   edits stop lxqt-globalkeysd through lxqt-session so it is not restarted mid-edit.
# 6 (1.0.9): compare with the packaged defaults copy, not the install-time /etc/skel, so 5's keys arrive.
MARKER = CONFIG / "kokage" / "input-migrated-6"
SKEL = Path("/etc/skel/.config/fcitx5")
OURS = ("Hangul", "Alt_R", "Control+space")
SHORTCUTS = CONFIG / "lxqt" / "globalkeyshortcuts.conf"
# The package copy follows updates; /etc/skel keeps whatever the install image had.
SKEL_SHORTCUTS = next((p for p in (Path("/usr/share/kokage/defaults/globalkeyshortcuts.conf"),
                                   Path("/etc/skel/.config/lxqt/globalkeyshortcuts.conf")) if p.exists()),
                      Path("/etc/skel/.config/lxqt/globalkeyshortcuts.conf"))
# Keys whose stock LXQt action may be replaced by Kokage's (screenshots).
REPLACEABLE = ("screengrab", "lximage-qt")
KOKAGE_KEYS = ("Print", "Alt%2BPrint", "Shift%2BPrint", "Meta%2BShift%2BS", "Meta%2BZ", "Meta%2BI", "Super_L", "Alt%2BF4")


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
        # Add Kokage's switch keys next to the user's own (Shift+Space etc. stay).
        keys = list(data.get("Hotkey/TriggerKeys", {}).values())
        merged = keys + [key for key in OURS if key not in keys]
        if merged != keys:
            data["Hotkey/TriggerKeys"] = {str(i): key for i, key in enumerate(merged)}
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
    if migrate_cursor():
        changed.append("cursor")
    if migrate_folder_handler():
        changed.append("mimeapps")
    if migrate_top_bar():
        changed.append("topbar")
    if migrate_files_tools():
        changed.append("files")
    if migrate_terminal():
        changed.append("terminal")
    if migrate_shortcuts():
        changed.append("shortcuts")
    return changed


def set_if_missing(path, section, key, value):
    """Add key=value to an INI section unless the user already has that key."""
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    data = parse(text)
    if data.get(section, {}).get(key):
        return False
    lines, inside, done = text.splitlines(), False, False
    out = []
    for line in lines:
        if inside and line.strip().startswith("[") and not done:
            blanks = 0
            while out and out[-1].strip() == "":
                out.pop(); blanks += 1
            out.append(f"{key}={value}"); out.extend([""] * blanks); done = True
        out.append(line)
        if line.strip() == f"[{section}]":
            inside = True
    if not done:
        if not inside:
            if out and out[-1] != "":
                out.append("")
            out.append(f"[{section}]")
        out.append(f"{key}={value}")
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic(path, "\n".join(out) + "\n")
    return True


def migrate_cursor():
    """Breeze cursors (Windows-like resize arrows) unless the user picked a cursor."""
    if not Path("/usr/share/icons/breeze_cursors/cursors").is_dir():
        return False
    changed = False
    for path, section, key in ((CONFIG / "lxqt/lxqt.conf", "Mouse", "cursor_theme"),
                               (CONFIG / "kcminputrc", "Mouse", "cursorTheme"),
                               (CONFIG / "gtk-3.0/settings.ini", "Settings", "gtk-cursor-theme-name")):
        changed |= set_if_missing(path, section, key, "breeze_cursors")
    return changed


def migrate_folder_handler():
    """Folders open in Kokage 파일 (a browser had taken inode/directory)."""
    path = CONFIG / "mimeapps.list"
    data = parse(path.read_text(encoding="utf-8")) if path.exists() else {}
    current = data.get("Default Applications", {}).get("inode/directory", "")
    if current and "firefox" not in current and "chrom" not in current:
        return False
    if current:
        text = path.read_text(encoding="utf-8").replace(f"inode/directory={current}", "inode/directory=kokage-files.desktop", 1)
        atomic(path, text)
        return True
    return set_if_missing(path, "Default Applications", "inode/directory", "kokage-files.desktop")


def replace_or_add(path, section, key, value, broken):
    """Set key=value when it is missing or names a program that is not installed."""
    data = parse(path.read_text(encoding="utf-8")) if path.exists() else {}
    current = data.get(section, {}).get(key, "")
    if current and (current not in broken or shutil.which(current.split()[0])):
        return False
    if current:
        text = path.read_text(encoding="utf-8").replace(f"{key}={current}", f"{key}={value}", 1)
        atomic(path, text)
        return True
    return set_if_missing(path, section, key, value)


def migrate_top_bar():
    """1.0.4: the 1.0.0–1.0.3 Kokage taskbar becomes the text top bar (and the
    window decoration, desktop label colours follow). Re-applies the user's own
    theme and mode through kokage-azure; any customised panel is left alone."""
    panel = CONFIG / "lxqt/panel.conf"
    if not panel.exists() or not shutil.which("kokage-azure"):
        return False
    data = parse(panel.read_text(encoding="utf-8"))
    if data.get("General", {}).get("panels", "").replace(" ", "") != "panel1":
        return False
    # Same test as azure.old_single_bar: the old bar, possibly moved (Top) or with items
    # dropped, but holding nothing that is not Kokage's. 'battery' = already the new bar.
    old = {"fancymenu", "quicklaunch", "desktopswitch", "taskbar", "statusnotifier", "tray", "bluetooth",
           "mount", "volume", "worldclock", "showdesktop"}
    plugins = {p.strip() for p in data.get("panel1", {}).get("plugins", "").split(",") if p.strip()}
    if not ({"fancymenu", "taskbar"} <= plugins <= old):
        return False
    try:
        import json
        variant = json.loads((CONFIG / "kokage/azure.json").read_text()).get("variant", "light")
    except (OSError, ValueError):
        variant = "light"
    if variant not in ("light", "dark"):
        variant = "light"
    return subprocess.run(["kokage-azure", variant], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          timeout=60).returncode == 0


def migrate_files_tools():
    """Files: open terminals in QTerminal (not the absent xterm) and extract with
    LXQt Archiver (pcmanfm-qt's default file-roller is not installed, so its
    '압축 풀기' items never appeared)."""
    path = CONFIG / "pcmanfm-qt/lxqt/settings.conf"
    changed = False
    if shutil.which("qterminal"):
        changed |= replace_or_add(path, "System", "Terminal", "qterminal", ("xterm", "x-terminal-emulator"))
    if shutil.which("lxqt-archiver"):
        changed |= replace_or_add(path, "System", "Archiver", "lxqt-archiver", ("file-roller", "xarchiver", "engrampa", "ark"))
    return changed


def migrate_terminal():
    """1.0.3: the terminal body is dark in light mode too (Kokage schemes only)."""
    path = CONFIG / "qterminal.org" / "qterminal.ini"
    if not path.exists():
        return False
    lines = path.read_text(encoding="utf-8").splitlines()
    out, changed = [], False
    for line in lines:
        if line.startswith("colorScheme=Kokage") and line.endswith("Light"):
            line = line[:-len("Light")] + "Dark"
            changed = True
        out.append(line)
    if changed:
        atomic(path, "\n".join(out) + "\n")
    return changed


def blocks(text):
    """globalkeyshortcuts.conf → [(header, body_lines)] keeping everything verbatim."""
    out, header, body = [], None, []
    for line in text.splitlines():
        if line.startswith("[") and line.rstrip().endswith("]"):
            out.append((header, body))
            header, body = line.strip(), []
        else:
            body.append(line)
    out.append((header, body))
    return out


def migrate_shortcuts():
    """Print → Kokage 캡처 (and the other Kokage keys) for accounts made before them."""
    if not SKEL_SHORTCUTS.exists():
        return False
    SHORTCUTS.parent.mkdir(parents=True, exist_ok=True)
    if not SHORTCUTS.exists():
        shutil.copyfile(SKEL_SHORTCUTS, SHORTCUTS)
        return True
    mine = blocks(SHORTCUTS.read_text(encoding="utf-8"))
    ours = {h: b for h, b in blocks(SKEL_SHORTCUTS.read_text(encoding="utf-8")) if h}
    key_of = lambda header: header[1:-1].rsplit(".", 1)[0]
    used = {key_of(h): (h, b) for h, b in mine if h}
    result, changed = list(mine), False
    for header, body in ours.items():
        key = key_of(header)
        if key not in KOKAGE_KEYS:
            continue
        if key in used:
            _, old = used[key]
            exec_line = next((l for l in old if l.startswith("Exec=")), "")
            if "kokage" in exec_line or not any(name in exec_line for name in REPLACEABLE):
                continue                      # already ours, or the user's own action
            result = [(h, b) for h, b in result if h != used[key][0]]
        result.append((header, body if body and body[-1] == "" else body + [""]))
        changed = True
    if changed:
        # lxqt-globalkeysd reads the file at start and writes it back on exit, so
        # stop it before writing and start it again afterwards.
        running = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "lxqt-globalkeys"], stdout=subprocess.DEVNULL).returncode == 0
        via_session = False
        if running:
            # lxqt-session restarts a killed module at once; that copy read the old file and
            # wrote it back at logout, losing Print / Win+I (laptop, 2026-12-09). Ask the
            # session to stop the module instead, and to start it again afterwards.
            via_session = session_module("stopModule")
            for _ in range(30):
                if subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "lxqt-globalkeys"], stdout=subprocess.DEVNULL).returncode:
                    break
                time.sleep(0.1)
            else:
                via_session = False
            if not via_session:
                subprocess.run(["pkill", "-u", str(os.getuid()), "-x", "lxqt-globalkeys"], check=False)
            for _ in range(30):
                if subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "lxqt-globalkeys"], stdout=subprocess.DEVNULL).returncode:
                    break
                time.sleep(0.1)
            mine = blocks(SHORTCUTS.read_text(encoding="utf-8"))
            names = {h for h, _ in result if h}
            result = [(h, b) for h, b in mine if not h or h in names or key_of(h) not in KOKAGE_KEYS] + \
                     [(h, b) for h, b in result if h and h not in {x for x, _ in mine}]
        shutil.copyfile(SHORTCUTS, SHORTCUTS.with_name(SHORTCUTS.name + ".kokage-backup"))
        lines = []
        for h, b in result:
            if h:
                if lines and lines[-1] != "":
                    lines.append("")
                lines.append(h)
            lines.extend(b)
        atomic(SHORTCUTS, "\n".join(lines).rstrip("\n") + "\n")
        if running and not (via_session and session_module("startModule")):
            subprocess.Popen(["lxqt-globalkeysd"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
    return changed


def session_module(method, name="lxqt-globalkeyshortcuts.desktop"):
    """lxqt-session's stopModule / startModule over D-Bus; False if that is not possible."""
    try:
        return subprocess.run(["dbus-send", "--session", "--print-reply", "--dest=org.lxqt.session", "/LXQtSession",
                               f"org.lxqt.session.{method}", f"string:{name}"], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


SHORTCUTS_MARKER = CONFIG / "kokage" / "shortcuts-migrated-6"


def main():
    if sys.argv[1:] == ["--shortcuts"]:
        # Called from Xsession.d before lxqt-globalkeysd starts: the file can simply be
        # written. Restarting a running daemon instead dropped the shortcuts that apps
        # register at run time (Alt+F2 runner) until the next login (CI, 2026-12-09).
        if MARKER.exists() or SHORTCUTS_MARKER.exists():
            return 0
        try:
            changed = migrate_shortcuts()
        except (OSError, UnicodeDecodeError) as error:
            print(f"kokage-input: 단축키 이전 실패: {error}", file=sys.stderr)
            return 0
        SHORTCUTS_MARKER.parent.mkdir(parents=True, exist_ok=True)
        SHORTCUTS_MARKER.write_text("shortcuts\n" if changed else "\n", encoding="utf-8")
        return 0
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
