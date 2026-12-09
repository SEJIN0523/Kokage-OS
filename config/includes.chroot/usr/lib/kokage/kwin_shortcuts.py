#!/usr/bin/python3 -I
"""Hand Alt+F4 from KWin to Kokage (kokage-close) before kglobalacceld starts.

Only the stock value is changed: if the user rebound "Window Close" themselves, it stays.
kglobalshortcutsrc lines are "current,default,description".
"""
import os
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kglobalshortcutsrc"
KEY = "Window Close"
VALUE = "none,Alt+F4,Close Window"


def main():
    lines = CONFIG.read_text(encoding="utf-8").splitlines() if CONFIG.exists() else []
    out, section, done, seen_kwin = [], None, False, False
    for line in lines:
        if line.startswith("[") and line.endswith("]"):
            if section == "kwin" and not done:
                out.append(f"{KEY}={VALUE}")
                done = True
            section = line[1:-1]
            seen_kwin |= section == "kwin"
        elif section == "kwin" and line.split("=", 1)[0] == KEY:
            current = line.split("=", 1)[1].split(",", 1)[0]
            done = True
            if current not in ("Alt+F4", ""):
                out.append(line)              # the user's own binding
                continue
            line = f"{KEY}={VALUE}"
        out.append(line)
    if section == "kwin" and not done:
        out.append(f"{KEY}={VALUE}")
    elif not seen_kwin:
        out += ([""] if out else []) + ["[kwin]", f"{KEY}={VALUE}"]
    text = "\n".join(out) + "\n"
    if not CONFIG.exists() or CONFIG.read_text(encoding="utf-8") != text:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG.with_name(CONFIG.name + ".kokage-tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, CONFIG)


if __name__ == "__main__":
    main()
