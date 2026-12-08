"""Read APT's configured trust policy without refreshing lists or changing state."""
import re
import shlex
import subprocess
from pathlib import Path

ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}
UNSAFE = ("trusted", "allow-insecure", "allow-weak", "allow-downgrade-to-insecure")
APT_UNSAFE = ("allowunauthenticated", "allowinsecurerepositories", "allowweakrepositories",
              "allowdowngradetoinsecurerepositories")
FALSE = frozenset(("no", "n", "false", "off", "disable", "disabled", "without", "0"))
FRESHNESS = ("check-date", "check-valid-until")


def apt_settings(*args):
    return subprocess.run(["/usr/bin/apt-config", *args], env=ENV, check=True, capture_output=True,
                          text=True, timeout=8).stdout


def source_override(content):
    content = "\n".join(line.split("#", 1)[0] for line in content.splitlines())
    for block in re.split(r"\n\s*\n", content):
        if re.search(r"(?im)^enabled:\s*(?:no|false|0)\s*$", block):
            continue
        pattern = rf"(?im)(?:^|[\[\t ])({'|'.join(UNSAFE + FRESHNESS)})\s*[:=]\s*([^\]\s]+)"
        for name, value in re.findall(pattern, block):
            value = value.strip('"\'').lower()
            if (name.lower() in UNSAFE and value not in FALSE) or (name.lower() in FRESHNESS and value in FALSE):
                return True
    return False


def unsafe_options(content):
    options = APT_UNSAFE + FRESHNESS
    for name, value in re.findall(rf'(?im)^[\w:.-]*::({"|".join(options)})\s+"([^"]*)";\s*$', content):
        if (name.lower() in APT_UNSAFE and value.strip().lower() not in FALSE
                or name.lower() in FRESHNESS and value.strip().lower() in FALSE):
            return True
    return False


def settings(*keys):
    return dict(field.split("=", 1) for field in shlex.split(apt_settings("shell", *keys)) if "=" in field)


def apt_trust():
    try:
        if unsafe_options(apt_settings("dump")):
            return "unsafe"
        locations = settings("LIST", "Dir::Etc::sourcelist/f", "PARTS", "Dir::Etc::sourceparts/d")
        if "LIST" not in locations or "PARTS" not in locations:
            return "unknown"
        primary = Path(locations["LIST"])
        fragments = Path(locations["PARTS"])
        files = [primary] if primary.exists() else []
        if fragments.exists():
            files += sorted(f for f in fragments.iterdir() if re.fullmatch(r"[a-zA-Z0-9_.-]+\.(list|sources)", f.name))
        if not files:
            return "unknown"
        if any(source_override(item.read_text(encoding="utf-8")) for item in files):
            return "unsafe"
        return "default-verification"
    except (OSError, ValueError, subprocess.SubprocessError):
        return "unknown"
