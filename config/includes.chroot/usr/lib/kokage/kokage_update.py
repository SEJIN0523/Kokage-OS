"""kokage-update — the user-side command of the Kokage online update.

  kokage-update [status]   JSON for Control Center (BACKENDS.md §3). Read-only, no root.
  kokage-update check      refresh package lists (Polkit, no password for the active user)
  kokage-update install    start the update in a transient root unit (Polkit, password once)
  kokage-update rollback   reinstall the package set from before the last update (Polkit)
  kokage-update reboot     restart through logind (GUI asks first)
  kokage-update watch      internal: waits for the job, then sends one desktop notification
  kokage-update notify     internal (daily user timer): one notification when updates are pending

Failures print {"error","code"} and exit 1, like the other Control Center backends.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/usr/lib/kokage")
import update_core as core  # noqa: E402

HELPER = "/usr/lib/kokage/update-helper"
# Runs as the desktop user only; the root side (update-helper) fixes its own PATH.
ENV = dict(os.environ, LC_ALL="C", PATH=os.environ.get("KOKAGE_UPDATE_TEST_PATH", "/usr/bin:/bin:/usr/sbin:/sbin"))
NOTIFIED = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "kokage/update-notified"


class Failure(Exception):
    def __init__(self, message, code="FAILED"):
        super().__init__(message)
        self.code = code


def run(argv, timeout=30):
    result = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, env=ENV)
    return result.returncode, result.stdout, result.stderr


def plan():
    code, out, err = run(["apt-get", "-s", "-o", "Debug::NoLocking=1", "upgrade", "--with-new-pkgs"], timeout=60)
    if code:
        raise Failure("설치할 업데이트를 계산하지 못했습니다.", "FAILED")
    return core.parse_simulation(out)


PACKAGE = "kokage-desktop"


def installed_version(fallback):
    """The installed kokage-desktop version (the Kokage release), else release.json."""
    code, out, _ = run(["dpkg-query", "-W", "-f=${Version}", PACKAGE], timeout=10)
    return out.strip() if code == 0 and out.strip() else fallback


def kokage_candidate(installed):
    """Newer kokage-desktop offered by the signed Kokage repository: (version, change items) or (None, [])."""
    code, out, _ = run(["apt-cache", "policy", PACKAGE], timeout=15)
    if code:
        return None, []
    cand = next((line.split(":", 1)[1].strip() for line in out.splitlines() if line.strip().startswith("Candidate:")), "")
    if not cand or cand == "(none)" or cand == installed:
        return None, []
    code, _, _ = run(["dpkg", "--compare-versions", cand, "gt", installed])
    if code:
        return None, []
    code, out, _ = run(["apt-cache", "show", f"{PACKAGE}={cand}"], timeout=15)
    items = [line[3:].strip() for line in out.splitlines() if line.startswith(" - ")] if code == 0 else []
    return cand, items


def lists_checked_at():
    stamps = [p.stat().st_mtime for p in Path("/var/lib/apt/lists").glob("*_InRelease")]
    return int(max(stamps)) if stamps else None


def status():
    rel = core.release()
    rel["version"] = installed_version(rel["version"])
    job = core.state()
    today = time.strftime("%Y-%m-%d")
    try:
        p = plan() if job["state"] not in core.BUSY else {"upgrades": [], "new": [], "removed": []}
    except (Failure, OSError, subprocess.TimeoutExpired):
        p = {"upgrades": [], "new": [], "removed": []}
    candidate, items = kokage_candidate(rel["version"])
    log = [{"version": candidate, "date": "", "items": items}] if candidate else []
    log += core.changes(p, today)
    for entry in core.read_json(core.CHANGELOG, []):
        if isinstance(entry, dict) and entry.get("version"):
            log.append({"version": str(entry["version"]), "date": str(entry.get("date", "")),
                        "items": [str(i) for i in entry.get("items", [])]})
    return {"kokage": {
        "installed": rel["version"], "channel": rel["channel"],
        "latest": core.label(p, candidate) or rel["version"],
        "checked_at": job.get("checked_at") or lists_checked_at(),
        "state": job["state"], "progress": job.get("progress") if job["state"] in core.BUSY else None,
        "error": job.get("error", "") if job["state"] == "failed" else "",
        "reboot_required": bool(job.get("reboot_required")),
        "pending": len(p["upgrades"]) + len(p["new"]),
        "changelog": log[:6], "history": core.history()[:10], "rollback": core.rollback_info(),
    }}


def privileged(action, timeout):
    code, out, err = run(["pkexec", HELPER, action], timeout=timeout)
    if code == 0:
        return
    if code in (126, 127):
        raise Failure("인증이 취소되어 아무것도 바꾸지 않았습니다.", "DENIED")
    try:
        detail = json.loads(out.strip().splitlines()[-1])
        raise Failure(detail.get("error", "업데이트 작업에 실패했습니다."), detail.get("code", "FAILED"))
    except (ValueError, IndexError):
        raise Failure("업데이트 작업에 실패했습니다.", "FAILED")


def start_watch():
    # One transient user unit that ends by itself; failure only loses the notification.
    run(["systemd-run", "--user", "--collect", "--quiet", "--unit=kokage-update-watch",
         "/usr/bin/kokage-update", "watch"], timeout=10)


def notify(title, body):
    run(["busctl", "--user", "call", "org.freedesktop.Notifications", "/org/freedesktop/Notifications",
         "org.freedesktop.Notifications", "Notify", "susssasa{sv}i",
         "Kokage 업데이트", "0", "system-software-update", title, body, "0", "0", "-1"], timeout=10)


def watch():
    start = time.time()
    seen_busy = False
    while time.time() - start < 3 * 3600:
        if core.state()["state"] in core.BUSY:
            seen_busy = True
        elif seen_busy or time.time() - start > 20:   # the job may finish before we look
            break
        time.sleep(3)
    job = core.state()
    if job["state"] == "failed":
        notify("업데이트하지 못했습니다", job.get("error") or "시스템은 바뀌지 않았습니다.")
    elif job.get("reboot_required"):
        notify("업데이트 완료", "다시 시작하면 적용됩니다.")
    else:
        notify("업데이트 완료", "바로 적용되었습니다.")
    return {"done": True}


def notify_pending():
    """Daily: Debian's apt-daily.timer refreshes the lists; tell the user once per new set."""
    if core.state()["state"] in core.BUSY:
        return {"notified": False}
    p = plan()
    names = sorted(r["name"] + "=" + r["new"] for r in p["upgrades"] + p["new"])
    if not names:
        return {"notified": False}
    key = hashlib.sha256("\n".join(names).encode()).hexdigest()[:16]
    try:
        if NOTIFIED.read_text() == key:
            return {"notified": False}
    except OSError:
        pass
    security = sum(1 for r in p["upgrades"] + p["new"] if r["security"])
    body = f"업데이트 {len(names)}개" + (f" (보안 {security}개)" if security else "") + " · 설정 → 업데이트에서 설치하세요."
    notify("업데이트가 있습니다", body)
    NOTIFIED.parent.mkdir(parents=True, exist_ok=True)
    NOTIFIED.write_text(key)
    return {"notified": True}


def main(argv):
    args = [a for a in argv if a != "--dry-run"]
    dry = "--dry-run" in argv
    action = args[0] if args else "status"
    try:
        if action == "status":
            result = status()
        elif action not in ("check", "install", "rollback", "reboot", "watch", "notify"):
            raise Failure("지원하지 않는 명령입니다.", "DENIED")
        elif os.geteuid() == 0:
            raise Failure("데스크톱 사용자 계정에서 실행하세요.", "PERMISSION")
        elif dry:
            result = {"dry_run": True, "action": action}
        elif action == "check":
            privileged("refresh", 150)
            result = status()
        elif action == "install":
            if core.state()["state"] in core.BUSY:
                raise Failure("이미 업데이트 작업이 진행 중입니다.", "BUSY")
            ok, reason = core.battery_ok()
            if not ok:
                raise Failure(reason, "DENIED")
            privileged("install", 300)
            start_watch()
            result = status()
        elif action == "rollback":
            if not core.rollback_info()["available"]:
                raise Failure("되돌릴 수 있는 이전 업데이트가 없습니다.", "UNSUPPORTED")
            privileged("rollback", 300)
            start_watch()
            result = status()
        elif action == "reboot":
            code, _, _ = run(["systemctl", "reboot"], timeout=20)
            if code:
                raise Failure("다시 시작하지 못했습니다.", "PERMISSION")
            result = {"rebooting": True}
        elif action == "watch":
            result = watch()
        else:
            result = notify_pending()
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (Failure, OSError, subprocess.TimeoutExpired) as error:
        code = getattr(error, "code", "FAILED")
        message = str(error) if isinstance(error, Failure) else "업데이트 정보를 읽지 못했습니다."
        print(json.dumps({"error": message, "code": code}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
