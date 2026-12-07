"""kokage-battery — battery charge protection, only where the firmware offers it.

  kokage-battery [status]          {"supported","method","protect","limit","limits","note"}
  kokage-battery set protect=on|off
  kokage-battery set limit=N        (threshold method only; N from "limits")

Methods (first found wins):
  ideapad    Lenovo IdeaPad conservation mode (ideapad_acpi `conservation_mode`). The firmware
             stops charging around a fixed level (about 80% on recent models); the level itself
             cannot be chosen.
  threshold  power_supply `charge_control_end_threshold` (ThinkPad, ASUS, others).
Unsupported machines report supported=false; nothing is emulated in software.

Writes go through Polkit to /usr/lib/kokage/battery-helper, which also records the choice in
/etc/kokage/battery.conf so the one-shot kokage-battery-restore.service can re-apply it at boot
on firmware that forgets it. No resident process.
"""
import json
import os
import subprocess
from pathlib import Path

SYS = Path(os.environ.get("KOKAGE_BATTERY_SYSFS", "/sys"))
LIMITS = (60, 80, 90, 100)
HELPER = "/usr/lib/kokage/battery-helper"


def ideapad():
    return next(iter(sorted((SYS / "bus/platform/drivers/ideapad_acpi").glob("*/conservation_mode"))), None)


def thresholds():
    return sorted((SYS / "class/power_supply").glob("BAT*/charge_control_end_threshold"))


def read_int(path):
    try:
        return int(path.read_text().strip())
    except (OSError, ValueError):
        return None


def status():
    mode = ideapad()
    if mode:
        on = read_int(mode) == 1
        return {"supported": True, "method": "ideapad", "protect": on, "limit": None, "limits": [],
                "note": "Lenovo 배터리 보호 모드: 켜면 펌웨어가 약 80%에서 충전을 멈춥니다(기종에 따라 60%). 단계는 고를 수 없습니다."}
    paths = thresholds()
    if paths:
        limit = read_int(paths[0])
        return {"supported": True, "method": "threshold", "protect": limit is not None and limit < 100,
                "limit": limit, "limits": list(LIMITS),
                "note": "선택한 충전량에서 충전을 멈춥니다. 오래 전원에 꽂아 두는 노트북은 80%를 권장합니다."}
    return {"supported": False, "method": "none", "protect": False, "limit": None, "limits": [],
            "note": "이 기기의 펌웨어는 충전 한도 조절을 제공하지 않습니다."}


def target(args, current):
    """Validate a `set KEY=VALUE` request → the helper argument, or raise ValueError."""
    if len(args) != 2 or args[0] != "set" or "=" not in args[1]:
        raise ValueError
    key, value = args[1].split("=", 1)
    if key == "protect" and value in ("on", "off"):
        if current["method"] == "threshold":
            return f"limit={80 if value == 'on' else 100}"
        return f"protect={value}"
    if key == "limit" and current["method"] == "threshold" and value.isdigit() and int(value) in LIMITS:
        return f"limit={value}"
    raise ValueError


def main(argv):
    args = [a for a in argv if a != "--dry-run"]
    dry = "--dry-run" in argv
    try:
        current = status()
        if args in ([], ["status"]):
            result = current
        else:
            if not current["supported"]:
                print(json.dumps({"error": current["note"], "code": "UNSUPPORTED"}, ensure_ascii=False))
                return 1
            try:
                arg = target(args, current)
            except ValueError:
                print(json.dumps({"error": "지원하지 않는 설정값입니다.", "code": "DENIED"}, ensure_ascii=False))
                return 1
            if dry:
                result = {"dry_run": True, "set": arg}
            else:
                done = subprocess.run(["pkexec", HELPER, arg], capture_output=True, text=True, timeout=60,
                                      env=dict(os.environ, LC_ALL="C"))
                if done.returncode in (126, 127):
                    print(json.dumps({"error": "인증이 취소되어 바꾸지 않았습니다.", "code": "DENIED"}, ensure_ascii=False))
                    return 1
                if done.returncode:
                    print(json.dumps({"error": "충전 보호 설정을 바꾸지 못했습니다.", "code": "FAILED"}, ensure_ascii=False))
                    return 1
                result = status()
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (OSError, subprocess.TimeoutExpired):
        print(json.dumps({"error": "배터리 정보를 읽지 못했습니다.", "code": "FAILED"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
