"""Kokage online update — shared, side-effect-free parts.

Used by the user command (kokage_update.py) and the root helper (update-helper).
Everything here only reads files or parses APT output so it can be unit-tested
without APT (scripts/test-v1-system.py).

Model (BACKENDS.md §3 kokage-update):
- Kokage stays a Debian system. An update is an APT upgrade of the configured,
  signed repositories: Debian stable/updates/security and, once the user enables
  it, the Kokage repository (package `kokage-release` carries the Kokage version).
- No resident service. Background list refresh is Debian's own apt-daily.timer;
  installs run as one transient root unit started through Polkit.
- Rollback keeps the previous .deb of every upgraded package from the last
  update, so the exact previous package set can be reinstalled.
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

STATE_DIR = Path(os.environ.get("KOKAGE_UPDATE_STATE", "/var/lib/kokage-update"))
STATE = STATE_DIR / "state.json"
HISTORY = STATE_DIR / "history.json"
ROLLBACK = STATE_DIR / "rollback"
MANIFEST = ROLLBACK / "manifest.json"
APT_CACHE = Path(os.environ.get("KOKAGE_APT_CACHE", "/var/cache/apt/archives"))
RELEASE = Path(os.environ.get("KOKAGE_RELEASE_JSON", "/usr/share/kokage/release.json"))
CHANGELOG = Path(os.environ.get("KOKAGE_CHANGELOG_JSON", "/usr/share/kokage/changelog.json"))
BUSY = ("checking", "downloading", "installing")
# Packages whose new version only takes effect after a restart.
REBOOT = re.compile(r"^(linux-image-|linux-modules-|linux-headers-|libc6$|libc-bin$|systemd($|-)|libsystemd|dbus($|-)|"
                    r"kwin|xserver-xorg-core|lxqt-session|lightdm|mesa-|libgl1-mesa|firmware-|amd64-microcode|intel-microcode|"
                    r"kokage-)")
MIN_BATTERY = 30


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def release():
    data = read_json(RELEASE, {})
    return {"version": str(data.get("version") or "1.0.0"), "channel": str(data.get("channel") or "개인 안정")}


def parse_simulation(text):
    """`apt-get -s upgrade --with-new-pkgs` → upgrades, new packages, removals."""
    upgrades, new, removed = [], [], []
    for line in text.splitlines():
        m = re.match(r"^Inst (\S+) \[([^\]]+)\] \((\S+) (.+?)\)", line)
        if m:
            upgrades.append({"name": m[1], "old": m[2], "new": m[3], "security": "-security" in m[4]})
            continue
        m = re.match(r"^Inst (\S+) \((\S+) (.+?)\)", line)
        if m:
            new.append({"name": m[1], "new": m[2], "security": "-security" in m[3]})
            continue
        m = re.match(r"^Remv (\S+)", line)
        if m:
            removed.append(m[1])
    return {"upgrades": upgrades, "new": new, "removed": removed}


def parse_uris(text):
    """`apt-get --print-uris -qq …` → total download bytes."""
    total = 0
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].startswith("'") and parts[2].isdigit():
            total += int(parts[2])
    return total


def parse_status_fd(line):
    """APT::Status-Fd line → (phase, percent) or None.
    dlstatus = downloading (0–100), pmstatus = dpkg working (0–100)."""
    parts = line.rstrip("\n").split(":", 3)
    if len(parts) < 3 or parts[0] not in ("dlstatus", "pmstatus"):
        return None
    try:
        percent = max(0, min(100, int(float(parts[2]))))
    except ValueError:
        return None
    return ("downloading" if parts[0] == "dlstatus" else "installing", percent)


def cached_deb(name, version):
    """The .deb of exactly this installed version, if APT still has it in its cache.

    Debian removes superseded versions from the archive index, so `apt-get download pkg=old`
    usually fails for Debian packages; the copy APT downloaded for the previous update does not.
    File names follow APT: `name_version_arch.deb`, with ':' (epoch) written as '%3a'."""
    base = name.split(":", 1)[0]
    stem = f"{base}_{version.replace(':', '%3a')}_"
    found = sorted(p for p in APT_CACHE.glob(stem + "*.deb") if p.name[len(stem):-4] in ("amd64", "all", "i386"))
    return found[0] if found else None


def needs_reboot(names):
    return any(REBOOT.match(n) for n in names)


def label(plan, kokage_candidate=None):
    """What the GUI shows as the 'latest version'. A Kokage release wins;
    otherwise the number of pending Debian updates (never a fake version)."""
    if kokage_candidate:
        return kokage_candidate
    count = len(plan["upgrades"]) + len(plan["new"])
    return f"업데이트 {count}개" if count else None


def changes(plan, today, limit=8):
    rows = plan["upgrades"] + plan["new"]
    if not rows:
        return []
    security = sum(1 for r in rows if r["security"])
    items = []
    if security:
        items.append(f"보안 업데이트 {security}개")
    for r in sorted(rows, key=lambda r: (not r["security"], r["name"]))[:limit]:
        items.append(f"{r['name']} {r.get('old', '새로 설치')} → {r['new']}")
    if len(rows) > limit:
        items.append(f"외 {len(rows) - limit}개")
    return [{"version": f"업데이트 {len(rows)}개", "date": today, "items": items}]


def history():
    rows = read_json(HISTORY, [])
    return rows if isinstance(rows, list) else []


def rollback_info():
    manifest = read_json(MANIFEST, None)
    if not manifest:
        return {"available": False, "reason": "아직 되돌릴 이전 업데이트가 없습니다"}
    entries = manifest.get("packages", [])
    if len(entries) != 1 or entries[0].get("name") != "kokage-desktop" or not entries[0].get("sha256"):
        return {"available": False, "reason": "서명된 색인으로 검증 가능한 Kokage 복구 파일이 없습니다"}
    path = ROLLBACK / entries[0].get("deb", "-")
    if path.parent != ROLLBACK or path.is_symlink() or not path.is_file():
        return {"available": False, "reason": "이전 버전 파일을 확인할 수 없습니다"}
    return {"available": True, "version": manifest.get("label", "이전 상태"),
            "reason": f"{manifest.get('date', '')} 업데이트 이전 상태"}


def job_running():
    for unit in ("kokage-update-job", "kokage-update-rollback"):
        try:
            out = subprocess.run(["systemctl", "is-active", unit], capture_output=True, text=True, timeout=5).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return True          # cannot tell: keep the old behaviour
        if out in ("active", "activating", "reloading"):
            return True
    return False


def boot_id():
    try:
        return Path(os.environ.get("KOKAGE_BOOT_ID", "/proc/sys/kernel/random/boot_id")).read_text().strip()
    except OSError:
        return ""


def boot_time():
    for line in Path(os.environ.get("KOKAGE_PROC_STAT", "/proc/stat")).read_text().splitlines():
        if line.startswith("btime "):
            return int(line.split()[1])
    return 0


def reboot_pending(data):
    """reboot_required holds only until the next boot.

    It is kept in /var/lib (it must survive the GUI), so without this the flag outlived
    the restart it asked for: the Updates page kept saying "다시 시작하면 적용" and hid the
    Install button for every later update (1.0.3 laptop, 2026-12-09). New entries carry the
    boot they were set in; entries written before that count only if the last install or
    rollback happened after this boot."""
    if not data.get("reboot_required"):
        return False
    if data.get("reboot_boot_id"):
        return data["reboot_boot_id"] == boot_id()
    finished = [row.get("date", "") for row in history() if isinstance(row, dict)
                and row.get("result") in ("success", "rolled-back")]
    try:
        last = max(time.mktime(time.strptime(d, "%Y-%m-%d %H:%M")) for d in finished)
    except (ValueError, OverflowError):
        return False
    return last + 60 >= boot_time()


def state():
    data = read_json(STATE, {})
    data["reboot_required"] = reboot_pending(data)
    current = data.get("state", "idle")
    # A job that died without writing its end state must not keep the GUI spinning.
    age = time.time() - float(data.get("updated", 0))
    # The job runs as the kokage-update-job / -rollback unit. If neither is running a
    # minute after the last progress write, the job is gone (1.0.0 left "checking"
    # behind when its unit never started): report it instead of spinning for hours.
    if current in BUSY and age > 60 and not job_running():
        current = "failed"
        data["error"] = "이전 업데이트 작업이 시작되지 못하고 멈췄습니다. 업데이트 확인을 다시 눌러 주세요."
    if current in BUSY and age > 3 * 3600:
        current = "failed"
        data["error"] = "업데이트 작업이 끝나지 않고 멈췄습니다. 다시 확인을 눌러 보세요."
    data["state"] = current
    return data


def battery_ok(root=Path("/sys/class/power_supply")):
    """(ok, reason). Never block a desktop without a battery."""
    on_ac = any(p.read_text().strip() == "1" for p in root.glob("*/online"))
    levels = []
    for supply in root.glob("*"):
        if (supply / "type").is_file() and (supply / "type").read_text().strip() == "Battery":
            try:
                levels.append(int((supply / "capacity").read_text()))
            except (OSError, ValueError):
                pass
    if on_ac or not levels or max(levels) >= MIN_BATTERY:
        return True, ""
    return False, f"배터리가 {max(levels)}%입니다. 전원을 연결하거나 {MIN_BATTERY}% 이상 충전한 뒤 다시 시도하세요."
