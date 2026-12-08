"""kokage-zram — compressed swap in RAM (zram), off unless the user turns it on.

  kokage-zram [status]     JSON: installed, enabled, active, recommended, size, algorithm,
                           stored / compressed / RAM used / saved (MiB), ratio, swap use
  kokage-zram on | off     through Polkit (org.kokage.zram) to /usr/lib/kokage/zram-helper

The choice is the file /etc/systemd/zram-generator.conf.d/kokage-zram.conf: present = on.
It masks Kokage's default of the same name in /usr/lib (zram-size = 0, off), so it is read by
systemd-zram-generator at every boot. Turning it off first checks that everything now kept
in zram fits back in free memory; otherwise nothing changes. No resident process.
"""
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(os.environ.get("KOKAGE_ZRAM_ROOT", "/"))
GENERATOR = ROOT / "usr/lib/systemd/system-generators/zram-generator"
CHOICE = ROOT / "etc/systemd/zram-generator.conf.d/kokage-zram.conf"
DEVICE = ROOT / "sys/block/zram0"
HELPER = "/usr/lib/kokage/zram-helper"
RECOMMEND_MIB = 8192          # MemTotal at or below this: suggest turning it on
SAFETY_MIB = 256              # free memory that must remain after moving zram contents back
ENABLED_TEXT = """# Kokage: zram turned on by the user (Control Center or `kokage-zram on`).
# Remove this file (or run `kokage-zram off`) to turn it off again.
[zram0]
host-memory-limit = none
zram-size = min(ram / 2, 4096)
compression-algorithm = zstd
swap-priority = 100
"""


def meminfo():
    out = {}
    for line in (ROOT / "proc/meminfo").read_text().splitlines():
        key, _, rest = line.partition(":")
        if rest.strip():
            out[key] = int(rest.split()[0])
    return out


def swap_used_kib(name="/dev/zram0"):
    """Used KiB of a swap device from /proc/swaps, or None when it is not swapped on."""
    for line in (ROOT / "proc/swaps").read_text().splitlines()[1:]:
        fields = line.split()
        if fields and fields[0] == name:
            return int(fields[3])
    return None


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def status():
    m = meminfo()
    total_mib = m["MemTotal"] // 1024
    used = swap_used_kib()
    data = {"installed": GENERATOR.exists(), "enabled": CHOICE.exists(), "active": used is not None,
            "recommended": total_mib <= RECOMMEND_MIB, "mem_total_mib": total_mib,
            "size_mib": None, "algorithm": None, "swap_used_mib": round(used / 1024, 1) if used is not None else 0,
            "stored_mib": 0, "compressed_mib": 0, "ram_used_mib": 0, "saved_mib": 0, "ratio": None}
    if data["active"]:
        size = read(DEVICE / "disksize")
        data["size_mib"] = int(size) // 1048576 if size.isdigit() else None
        algorithm = read(DEVICE / "comp_algorithm")
        data["algorithm"] = next((a.strip("[]") for a in algorithm.split() if a.startswith("[")), algorithm or None)
        stat = read(DEVICE / "mm_stat").split()
        if len(stat) >= 3:
            stored, compressed, ram = (int(x) for x in stat[:3])
            data.update(stored_mib=round(stored / 1048576, 1), compressed_mib=round(compressed / 1048576, 1),
                        ram_used_mib=round(ram / 1048576, 1), saved_mib=round(max(0, stored - ram) / 1048576, 1),
                        ratio=round(stored / compressed, 2) if compressed else None)
    if not data["installed"]:
        data["note"] = "zram 구성 요소(systemd-zram-generator)가 설치되어 있지 않습니다. 업데이트로 설치됩니다."
    elif data["recommended"]:
        data["note"] = ("메모리가 8GB 이하인 기기입니다. 켜면 메모리가 모자랄 때 쓰지 않는 내용을 압축해 RAM에 보관해서 "
                        "앱이 강제로 종료되는 일을 줄여 줍니다. 압축에 CPU를 조금 씁니다.")
    else:
        data["note"] = ("메모리가 충분한 기기라 꼭 필요하지는 않습니다. 메모리를 많이 쓰는 작업이 잦을 때만 켜세요. "
                        "켜도 평소에는 거의 비어 있어 추가 비용이 작습니다.")
    return data


def off_check(m=None, used_kib=None):
    """None if zram can be turned off now, else the reason (contents must fit back in RAM)."""
    m = m or meminfo()
    used_kib = swap_used_kib() if used_kib is None else used_kib
    if not used_kib:
        return None
    need = used_kib + max(SAFETY_MIB * 1024, m["MemTotal"] // 20)
    if m["MemAvailable"] < need:
        return (f"지금 zram에 {used_kib // 1024} MiB가 보관돼 있어 끄면 메모리가 부족해질 수 있습니다. "
                "앱을 몇 개 닫은 뒤 다시 시도하세요. 설정은 그대로입니다.")
    return None


def main(argv):
    args = [a for a in argv if a != "--dry-run"]
    try:
        current = status()
        if args in ([], ["status"]):
            print(json.dumps(current, ensure_ascii=False))
            return 0
        if args not in (["on"], ["off"]):
            print(json.dumps({"error": "on 또는 off만 쓸 수 있습니다.", "code": "DENIED"}, ensure_ascii=False))
            return 1
        if not current["installed"]:
            print(json.dumps({"error": current["note"], "code": "UNSUPPORTED"}, ensure_ascii=False))
            return 1
        if args == ["off"]:
            reason = off_check()
            if reason:
                print(json.dumps({"error": reason, "code": "LOW_MEMORY"}, ensure_ascii=False))
                return 1
        if "--dry-run" in argv:
            print(json.dumps({"dry_run": True, "set": args[0]}))
            return 0
        done = subprocess.run(["pkexec", HELPER, args[0]], capture_output=True, text=True, timeout=120,
                              env=dict(os.environ, LC_ALL="C"))
        if done.returncode in (126, 127):
            print(json.dumps({"error": "인증이 취소되어 바꾸지 않았습니다.", "code": "DENIED"}, ensure_ascii=False))
            return 1
        if done.returncode:
            try:
                error = json.loads(done.stdout)
            except ValueError:
                error = {"error": "zram 설정을 바꾸지 못했습니다.", "code": "FAILED"}
            print(json.dumps(error, ensure_ascii=False))
            return 1
        print(json.dumps(status(), ensure_ascii=False))
        return 0
    except (OSError, KeyError, subprocess.TimeoutExpired):
        print(json.dumps({"error": "메모리 정보를 읽지 못했습니다.", "code": "FAILED"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
