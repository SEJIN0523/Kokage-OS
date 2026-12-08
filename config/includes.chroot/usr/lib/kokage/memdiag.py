#!/usr/bin/env python3
"""kokage-memdiag — memory, GPU, CPU and power diagnostics for a real Kokage machine.

Reads only (/proc, /sys, dmesg, xrandr, D-Bus); the one exception is `rate`, which
switches the display refresh rate for the test and always restores it. Results are
JSON so two runs can be compared under the same conditions.

    kokage-memdiag snapshot [-o FILE] [--seconds N]   one breakdown (asks sudo once)
    kokage-memdiag compare A.json B.json               differences between two snapshots
    kokage-memdiag soak [--minutes N] [--interval S]   long-run samples (CSV)
    kokage-memdiag cycle [--rounds N] [APP ...]        open/close apps, watch resident processes
    kokage-memdiag suspend [--rounds N]                suspend/resume (rtcwake), same watch
    kokage-memdiag rate [--rates 60,165] [--minutes N] idle power/CPU/GPU per refresh rate
    kokage-memdiag launch [--rounds N] [APP ...]       app start time (until its window is mapped) and PSS
    kokage-memdiag bench [-o FILE]                     snapshot + launch in one file, for THP or setting A/B

THP A/B (same machine, same apps, battery, after 2 minutes idle): boot once each with
transparent_hugepage=always / madvise / never added in GRUB (press e), run `bench`,
then `compare`. Nothing is changed permanently.
"""
import argparse
import csv
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

MiB = 1024.0
RESIDENT = ("kwin_x11", "Xorg", "pcmanfm-qt", "lxqt-panel", "fcitx5", "nm-tray", "lxqt-session",
            "lxqt-runner", "lxqt-notificati", "lxqt-powermanag", "lxqt-globalkeys", "lxqt-policykit-")


def read(path, default=""):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return default


def run(argv, timeout=10):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def meminfo():
    out = {}
    for line in read("/proc/meminfo").splitlines():
        key, _, rest = line.partition(":")
        if rest.strip():
            out[key] = int(rest.split()[0])
    return out


def zone_reserve_kib(text=None):
    """totalreserve_pages as the kernel computes it: per zone max(protection) + high, capped by managed."""
    text = read("/proc/zoneinfo") if text is None else text
    total, zone = 0, None
    for line in text.splitlines() + ["Node end"]:
        words = line.split()
        if line.startswith("Node "):
            if zone:
                total += min(zone.get("high", 0) + zone.get("prot", 0), zone.get("managed", 0))
            zone = {}
        elif zone is not None and len(words) == 2 and words[0] in ("high", "managed"):
            zone[words[0]] = int(words[1])
        elif zone is not None and words[:1] == ["protection:"]:
            zone["prot"] = max(int(w) for w in re.findall(r"\d+", line))
    return total * 4


def breakdown(m, reserve_kib):
    """Split MemTotal-MemAvailable ('used' in free(1) 4.x) into what it consists of (KiB)."""
    used = m["MemTotal"] - m["MemAvailable"]
    cache = m.get("Cached", 0) - m.get("Shmem", 0) + m.get("Buffers", 0) + m.get("SReclaimable", 0)
    cache_counted = m["MemAvailable"] - m["MemFree"] + reserve_kib
    parts = {
        "process_anon": m.get("AnonPages", 0),
        "shmem_tmpfs": m.get("Shmem", 0),
        "cache_not_counted_available": max(0, cache - cache_counted),
        "watermark_reserve_free_pages": reserve_kib,
        "slab_unreclaimable": m.get("SUnreclaim", 0),
        "vmalloc_modules_firmware": m.get("VmallocUsed", 0),
        "kernel_stack_pagetables_percpu": m.get("KernelStack", 0) + m.get("PageTables", 0)
        + m.get("SecPageTables", 0) + m.get("Percpu", 0),
    }
    parts["unaccounted_driver_pages"] = used - sum(parts.values())
    return {
        "used_total_minus_available": used,
        "used_classic_procps3": m["MemTotal"] - m["MemFree"] - m.get("Buffers", 0) - m.get("Cached", 0)
        - m.get("SReclaimable", 0),
        "parts": parts,
        "anon_hugepages": m.get("AnonHugePages", 0),
    }


def processes(only_user=False):
    """PSS per process with its split (KiB). Unreadable processes are skipped."""
    rows, me = [], os.getpid()
    for d in glob.glob("/proc/[0-9]*"):
        pid = int(d[6:])
        if pid == me:
            continue
        if only_user and os.stat(d).st_uid != os.getuid():
            continue
        text = read(d + "/smaps_rollup")
        if not text:
            continue
        f = {k: int(v) for k, v in re.findall(r"^(\w+):\s+(\d+) kB", text, re.M)}
        rows.append({"pid": pid, "name": read(d + "/comm").strip(), "pss": f.get("Pss", 0),
                     "anon": f.get("Pss_Anon", 0), "file": f.get("Pss_File", 0), "shmem": f.get("Pss_Shmem", 0),
                     "thp": f.get("AnonHugePages", 0), "swap": f.get("SwapPss", 0)})
    rows.sort(key=lambda r: -r["pss"])
    return rows


def gpu():
    out = []
    for dev in sorted(glob.glob("/sys/class/drm/card[0-9]/device")):
        info = {"driver": os.path.basename(os.path.realpath(dev + "/driver"))}
        for key in ("mem_info_vram_total", "mem_info_vram_used", "mem_info_vis_vram_used",
                    "mem_info_gtt_total", "mem_info_gtt_used", "gpu_busy_percent"):
            value = read(f"{dev}/{key}").strip()
            if value.isdigit():
                info[key] = int(value) // (1024 * 1024) if key.startswith("mem_") else int(value)
        out.append(info)
    return out


def gpu_clients():
    """Per-process GPU memory from DRM fdinfo (KiB), one entry per DRM client."""
    clients = {}
    for fd in glob.glob("/proc/[0-9]*/fdinfo/*"):
        text = read(fd)
        if "drm-client-id" not in text:
            continue
        cid = re.search(r"drm-client-id:\s+(\d+)", text).group(1)
        pid = fd.split("/")[2]
        mem = {k: int(v) * (1024 if u == "MiB" else 1) for k, v, u in
               re.findall(r"drm-(?:memory|resident)-(\w+):\s+(\d+) (KiB|MiB)", text)}
        clients[cid] = {"name": read(f"/proc/{pid}/comm").strip(), **mem}
    merged = {}
    for c in clients.values():
        row = merged.setdefault(c["name"], {})
        for k, v in c.items():
            if k != "name":
                row[k] = row.get(k, 0) + v
    return merged


def root_part():
    m = meminfo()
    pool = re.search(r"total\s*:\s*(\d+)", read("/sys/kernel/debug/ttm/page_pool"))
    dmesg = run(["dmesg"])
    return {
        "processes": processes(),
        "gpu_clients": gpu_clients(),
        "ttm_pool_kib": int(pool.group(1)) * 4 if pool else None,
        "nvme_hmb_mib": sum(int(x) for x in re.findall(r"allocated (\d+) MiB host memory buffer", dmesg)),
        "boot_memory_line": next(iter(re.findall(r"Memory: \d+K/\d+K available.*", dmesg)), ""),
        "buffers_kib": m.get("Buffers", 0),
    }


def root_data():
    if os.geteuid() == 0:
        return root_part(), True
    print("관리자 권한 항목(모든 프로세스 PSS, GPU 클라이언트, dmesg)을 위해 sudo 암호를 물을 수 있습니다.", file=sys.stderr)
    out = subprocess.run(["sudo", sys.executable, os.path.abspath(__file__), "_root"], capture_output=True, text=True)
    try:
        return json.loads(out.stdout), True
    except ValueError:
        return {"processes": processes(only_user=True), "gpu_clients": {}}, False


def cpu_times():
    fields = [int(x) for x in read("/proc/stat").split("\n", 1)[0].split()[1:]]
    return sum(fields), fields[3] + fields[4]


def irq_total():
    total = 0
    for line in read("/proc/interrupts").splitlines()[1:]:
        total += sum(int(x) for x in line.split()[1:] if x.isdigit())
    return total


def battery():
    for bat in glob.glob("/sys/class/power_supply/BAT*"):
        status = read(bat + "/status").strip()
        power = read(bat + "/power_now").strip()
        if not power.isdigit():
            cur, volt = read(bat + "/current_now").strip(), read(bat + "/voltage_now").strip()
            power = str(int(cur) * int(volt) // 1000000) if cur.isdigit() and volt.isdigit() else ""
        return status, (int(power) / 1e6 if power else None)
    return "none", None


def proc_cpu(pids):
    out = {}
    for pid in pids:
        parts = read(f"/proc/{pid}/stat").rsplit(")", 1)[-1].split()
        if len(parts) > 13:
            out[pid] = int(parts[11]) + int(parts[12])
    return out


def activity(seconds):
    """CPU busy %, interrupts/s, top CPU processes, mean battery power and GPU busy over a window."""
    pids = [int(d[6:]) for d in glob.glob("/proc/[0-9]*")]
    t0, irq0, p0 = cpu_times(), irq_total(), proc_cpu(pids)
    powers, busy = [], []
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        time.sleep(1)
        status, watts = battery()
        if watts is not None and status == "Discharging":
            powers.append(watts)
        g = gpu()
        if g and "gpu_busy_percent" in g[0]:
            busy.append(g[0]["gpu_busy_percent"])
    t1, irq1, p1 = cpu_times(), irq_total(), proc_cpu(pids)
    total, idle = t1[0] - t0[0], t1[1] - t0[1]
    hz = os.sysconf("SC_CLK_TCK")
    top = sorted(((p1[p] - p0.get(p, p1[p])) / hz / seconds * 100, read(f"/proc/{p}/comm").strip())
                 for p in p1)[-5:]
    return {"seconds": seconds, "cpu_busy_percent": round(100 * (total - idle) / total, 3) if total else None,
            "interrupts_per_second": round((irq1 - irq0) / seconds, 1),
            "top_cpu": [{"name": n, "percent": round(c, 3)} for c, n in reversed(top) if c > 0],
            "battery_watts_mean": round(sum(powers) / len(powers), 3) if powers else None,
            "battery_samples": len(powers), "gpu_busy_mean": round(sum(busy) / len(busy), 2) if busy else None}


def display():
    out = {"xrandr": None, "qt_scale": os.environ.get("QT_SCALE_FACTOR"), "gdk_scale": os.environ.get("GDK_SCALE")}
    text = run(["xrandr", "--current"])
    for line in text.splitlines():
        if " connected" in line:
            out["output"] = line.split()[0]
        if "*" in line:
            out["mode"] = line.split()[0]
            out["rate"] = float(re.search(r"([\d.]+)\*", line).group(1))
            break
    lxqt = read(Path.home() / ".config/lxqt/session.conf")
    scale = re.search(r"QT_SCALE_FACTOR=([\d.]+)", lxqt)
    out["lxqt_scale"] = scale.group(1) if scale else None
    return out


def kwin():
    def call(path, *args):
        return run(["dbus-send", "--session", "--print-reply", "--dest=org.kde.KWin", path, *args])
    effects = re.findall(r'string "([^"]+)"', call("/Effects", "org.freedesktop.DBus.Properties.Get",
                                                    "string:org.kde.kwin.Effects", "string:loadedEffects"))
    info = call("/KWin", "org.kde.KWin.supportInformation")
    pick = {}
    for key in ("Compositing Type", "OpenGL renderer string", "OpenGL version string", "Driver",
                "Mesa", "OpenGL shading language version string", "Animation speed", "latencyPolicy",
                "glPreferBufferSwap", "hiddenPreviews"):
        found = re.search(rf"{re.escape(key)}:\s*(.+)", info)
        if found:
            pick[key] = found.group(1).strip()[:120]
    return {"loaded_effects": effects, "settings": pick}


def services():
    def count(*scope):
        return len([l for l in run(["systemctl", *scope, "list-units", "--type=service", "--state=running",
                                    "--no-legend", "--plain"]).splitlines() if l.strip()])
    return {"system": count(), "user": count("--user")}


def snapshot(seconds):
    m = meminfo()
    root, complete = root_data()
    if complete and "buffers_kib" in root:
        m.setdefault("Buffers", root["buffers_kib"])
    procs = root.get("processes", [])
    data = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kernel": os.uname().release,
        "release": read("/usr/share/kokage/release.json").strip(),
        "complete": complete,
        "meminfo_kib": m,
        "breakdown_kib": breakdown(m, zone_reserve_kib()),
        "thp": {"enabled": read("/sys/kernel/mm/transparent_hugepage/enabled").strip(),
                "defrag": read("/sys/kernel/mm/transparent_hugepage/defrag").strip()},
        "swap": read("/proc/swaps").strip().splitlines()[1:],
        "pss_total_kib": sum(p["pss"] for p in procs),
        "pss_split_kib": {k: sum(p[k] for p in procs) for k in ("anon", "file", "shmem", "thp")},
        "processes": procs[:40],
        "gpu": gpu(), "gpu_clients": root.get("gpu_clients", {}),
        "ttm_pool_kib": root.get("ttm_pool_kib"), "nvme_hmb_mib": root.get("nvme_hmb_mib"),
        "boot_memory_line": root.get("boot_memory_line"),
        "display": display(), "kwin": kwin(), "services": services(),
        "modules": len(read("/proc/modules").splitlines()),
        "journal_kib": {p: sum(f.stat().st_size for f in Path(p).rglob("*") if f.is_file()) // 1024
                        for p in ("/run/log/journal", "/var/log/journal") if os.access(p, os.R_OK)},
        "activity": activity(seconds),
    }
    return data


def pad(text, width):
    """Left-align for a terminal: Hangul and other wide characters take two columns."""
    import unicodedata
    used = sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)
    return text + " " * max(0, width - used)


def mib(kib):
    return f"{kib / MiB:8.1f} MiB" if isinstance(kib, (int, float)) else "       -"


LABELS = {
    "process_anon": "프로세스 익명 메모리", "shmem_tmpfs": "공유 메모리·tmpfs",
    "cache_not_counted_available": "가용으로 치지 않는 캐시", "watermark_reserve_free_pages": "커널 여유분(실제로 빈 페이지)",
    "slab_unreclaimable": "커널 슬랩(회수 불가)", "vmalloc_modules_firmware": "vmalloc(모듈·펌웨어·드라이버)",
    "kernel_stack_pagetables_percpu": "커널 스택·페이지 테이블·per-CPU", "unaccounted_driver_pages": "드라이버 직접 할당(GTT·NVMe HMB 등)",
}


def report(d):
    b, m = d["breakdown_kib"], d["meminfo_kib"]
    print(f"== Kokage 메모리 진단 {d['time']}  커널 {d['kernel']}")
    print(f"총계 {mib(m['MemTotal'])}   사용(총계-가용) {mib(b['used_total_minus_available'])}   "
          f"예전 방식 사용 {mib(b['used_classic_procps3'])}")
    for key, value in b["parts"].items():
        print(f"  {pad(LABELS[key], 40)}{mib(value)}")
    print(f"  (그중 대형 페이지 THP {mib(b['anon_hugepages'])}, THP 설정: {d['thp']['enabled']})")
    if d.get("nvme_hmb_mib"):
        print(f"  NVMe HMB {d['nvme_hmb_mib']} MiB · GPU TTM 풀 {mib(d.get('ttm_pool_kib'))}")
    s = d["pss_split_kib"]
    print(f"PSS 합계 {mib(d['pss_total_kib'])} = 익명 {mib(s['anon']).strip()} + 파일 {mib(s['file']).strip()} "
          f"+ 공유 {mib(s['shmem']).strip()}" + ("" if d["complete"] else "  (사용자 프로세스만)"))
    for p in d["processes"][:12]:
        print(f"  {p['name']:<16}{mib(p['pss'])}  익명 {mib(p['anon']).strip():>10}  THP {mib(p['thp']).strip()}")
    for g in d["gpu"]:
        print(f"GPU {g.get('driver')}: VRAM {g.get('mem_info_vram_used')}/{g.get('mem_info_vram_total')} MiB, "
              f"GTT {g.get('mem_info_gtt_used')} MiB, 사용률 {g.get('gpu_busy_percent')}%")
    for name, row in sorted(d["gpu_clients"].items()):
        print(f"  {name:<16}" + "  ".join(f"{k} {v / MiB:.1f}" for k, v in sorted(row.items())) + " MiB")
    disp, a = d["display"], d["activity"]
    print(f"화면 {disp.get('output')} {disp.get('mode')} @ {disp.get('rate')} Hz, 배율 {disp.get('lxqt_scale') or disp.get('qt_scale')}")
    print(f"KWin: {d['kwin']['settings'].get('Compositing Type', '?')}, 효과 {len(d['kwin']['loaded_effects'])}개")
    print(f"{a['seconds']}초: CPU {a['cpu_busy_percent']}%, 인터럽트 {a['interrupts_per_second']}/s, "
          f"GPU {a['gpu_busy_mean']}%, 배터리 {a['battery_watts_mean']} W ({a['battery_samples']}표본)")
    print(f"서비스 시스템 {d['services']['system']} · 사용자 {d['services']['user']}, 모듈 {d['modules']}개, swap {d['swap'] or '없음'}")


def flat(d, prefix=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, f"{prefix}{k}."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[prefix + k] = v
    return out


def compare(a, b):
    fa, fb = flat(a), flat(b)
    print(f"A: {a.get('time')} THP {a.get('thp', {}).get('enabled')}   B: {b.get('time')} THP {b.get('thp', {}).get('enabled')}")
    keys = [k for k in fa if k in fb and (k.startswith(("breakdown", "pss", "activity", "ttm", "services"))
                                           or k.startswith("launch.") and k.endswith(("median_ms", "first_ms", "pss_kib_median"))
                                           or k.startswith("meminfo_kib.") and k.split(".")[1] in
                                           ("AnonPages", "AnonHugePages", "SUnreclaim", "VmallocUsed", "Shmem"))]
    procs = {p["name"]: p["pss"] for p in a.get("processes", [])}
    print(f"{pad('항목', 58)}{'A':>12}{'B':>12}{'B-A':>12}")
    for k in keys:
        unit = 1024.0 if "kib" in k or k.startswith(("meminfo", "pss")) else 1.0
        if fa[k] is None or fb[k] is None:
            continue
        print(f"{k:<58}{fa[k] / unit:12.2f}{fb[k] / unit:12.2f}{(fb[k] - fa[k]) / unit:12.2f}")
    print("프로세스 PSS (MiB)")
    for p in b.get("processes", [])[:15]:
        if p["name"] in procs:
            print(f"  {p['name']:<56}{procs[p['name']] / 1024:12.2f}{p['pss'] / 1024:12.2f}"
                  f"{(p['pss'] - procs[p['name']]) / 1024:12.2f}")


def resident_sample():
    m = meminfo()
    procs = {p["name"]: p for p in processes(only_user=os.geteuid() != 0)}
    g = gpu()
    row = {"t": time.strftime("%H:%M:%S"), "used_mib": round((m["MemTotal"] - m["MemAvailable"]) / MiB, 1),
           "anon_mib": round(m.get("AnonPages", 0) / MiB, 1), "slab_unrec_mib": round(m.get("SUnreclaim", 0) / MiB, 1),
           "gtt_mib": g[0].get("mem_info_gtt_used") if g else None, "vram_mib": g[0].get("mem_info_vram_used") if g else None}
    for name in RESIDENT:
        if name in procs:
            row[name] = round(procs[name]["pss"] / MiB, 1)
    return row


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def growth(rows):
    first, last = rows[0], rows[-1]
    print(f"{pad('항목', 20)}{'처음':>8}{'끝':>9}{'증가':>8}  (MiB)")
    for k, v in last.items():
        if isinstance(v, (int, float)) and isinstance(first.get(k), (int, float)):
            print(f"{k:<20}{first[k]:10.1f}{v:10.1f}{v - first[k]:10.1f}")


def cmd_soak(args):
    rows, end = [], time.time() + args.minutes * 60
    while True:
        rows.append(resident_sample())
        write_csv(args.output, rows)
        print(rows[-1], flush=True)
        if time.time() >= end:
            break
        time.sleep(args.interval)
    growth(rows)


def settle(seconds=8):
    time.sleep(seconds)
    return resident_sample()


def cmd_cycle(args):
    apps = args.apps or [a for a in ("qterminal", "kokage-notes", "qpdfview", "lximage-qt", "kokage-control",
                                     "featherpad") if shutil.which(a)][:4]
    rows = [settle(3)]
    for n in range(1, args.rounds + 1):
        for app in apps:
            proc = subprocess.Popen([app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            time.sleep(args.wait)
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                os.killpg(proc.pid, signal.SIGKILL)
        rows.append(settle())
        print(f"{n}회차", rows[-1], flush=True)
    write_csv(args.output, rows)
    growth(rows)


def cmd_suspend(args):
    if not shutil.which("rtcwake"):
        sys.exit("rtcwake가 없습니다 (util-linux).")
    rows = [settle(3)]
    for n in range(1, args.rounds + 1):
        print(f"{n}회차: {args.seconds}초 절전 후 자동 복귀 (sudo)", flush=True)
        subprocess.run(["sudo", "rtcwake", "-m", "mem", "-s", str(args.seconds)], check=True)
        rows.append(settle(15))
        print(rows[-1], flush=True)
    write_csv(args.output, rows)
    growth(rows)
    print("화면 잠금이 걸렸다면 해제하세요.")


def modes(output):
    out, current = {}, None
    for line in run(["xrandr", "--current"]).splitlines():
        if line.startswith(output + " "):
            current = True
            continue
        if current and line.startswith("   "):
            words = line.split()
            out[words[0]] = [float(r.rstrip("*+")) for r in words[1:] if re.match(r"[\d.]+", r)]
        elif current:
            break
    return out


def cmd_rate(args):
    disp = display()
    output, mode, original = disp.get("output"), disp.get("mode"), disp.get("rate")
    if not output or not original:
        sys.exit("xrandr로 현재 화면을 읽지 못했습니다 (X 세션 안에서 실행하세요).")
    status, _ = battery()
    if status != "Discharging":
        print("※ 전원 어댑터 연결 중: 배터리 소비전력은 측정되지 않습니다. 어댑터를 뽑고 실행하세요.")
    available = modes(output).get(mode, [])
    results = []
    try:
        for target in [float(r) for r in args.rates.split(",")]:
            rate = min(available, key=lambda r: abs(r - target)) if available else target
            subprocess.run(["xrandr", "--output", output, "--mode", mode, "--rate", f"{rate:.2f}"], check=True)
            print(f"{rate:.2f} Hz: {args.settle}초 안정화 후 {args.minutes}분 측정 — 손대지 마세요.", flush=True)
            time.sleep(args.settle)
            a = activity(int(args.minutes * 60))
            r = resident_sample()
            results.append({"rate": rate, **a, "used_mib": r["used_mib"], "gtt_mib": r["gtt_mib"],
                            "vram_mib": r["vram_mib"], "kwin_pss_mib": r.get("kwin_x11")})
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
    finally:
        subprocess.run(["xrandr", "--output", output, "--mode", mode, "--rate", f"{original:.2f}"])
        print(f"원래 주사율 {original} Hz로 되돌렸습니다.")
    Path(args.output).write_text(json.dumps({"display": disp, "results": results}, ensure_ascii=False, indent=1))
    print(f"{'Hz':>8}{'W':>9}{'CPU%':>8}{'GPU%':>7}{'IRQ/s':>9}{'사용MiB':>9}{'KWin':>8}")
    for r in results:
        print(f"{r['rate']:8.2f}{r['battery_watts_mean'] or 0:9.3f}{r['cpu_busy_percent']:8.3f}"
              f"{r['gpu_busy_mean'] or 0:7.2f}{r['interrupts_per_second']:9.1f}{r['used_mib']:9.1f}{r['kwin_pss_mib'] or 0:8.1f}")


class X11:
    """Minimal libX11 access (ctypes) to see when a process maps its first top-level window."""
    def __init__(self):
        import ctypes
        self.c = ctypes
        lib = self.lib = ctypes.cdll.LoadLibrary("libX11.so.6")
        lib.XOpenDisplay.restype = ctypes.c_void_p
        lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        lib.XDefaultRootWindow.restype = ctypes.c_ulong
        lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        lib.XInternAtom.restype = ctypes.c_ulong
        lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.XGetWindowProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long,
                                           ctypes.c_long, ctypes.c_int, ctypes.c_ulong,
                                           ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
                                           ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                                           ctypes.POINTER(ctypes.c_void_p)]
        lib.XFree.argtypes = [ctypes.c_void_p]
        # Windows come and go while we look; the default handler would exit on BadWindow.
        handler = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
        self._ignore = handler(lambda display, event: 0)
        lib.XSetErrorHandler.argtypes = [handler]
        lib.XSetErrorHandler(self._ignore)
        self.d = lib.XOpenDisplay(None)
        if not self.d:
            raise RuntimeError("X 화면에 연결하지 못했습니다 (X 세션 안에서 실행하세요).")
        self.root = lib.XDefaultRootWindow(self.d)
        self.clients = lib.XInternAtom(self.d, b"_NET_CLIENT_LIST", 0)
        self.pid_atom = lib.XInternAtom(self.d, b"_NET_WM_PID", 0)

    def _prop(self, window, atom):
        c = self.c
        kind, fmt, n, after, data = c.c_ulong(), c.c_int(), c.c_ulong(), c.c_ulong(), c.c_void_p()
        if self.lib.XGetWindowProperty(self.d, window, atom, 0, 4096, 0, 0, c.byref(kind), c.byref(fmt),
                                       c.byref(n), c.byref(after), c.byref(data)) != 0 or not data.value:
            return []
        values = list(c.cast(data, c.POINTER(c.c_ulong))[:n.value])
        self.lib.XFree(data)
        return values

    def pids(self):
        return {pid for w in self._prop(self.root, self.clients) for pid in self._prop(w, self.pid_atom)[:1]}


def launch_once(x, app, timeout=20):
    start = time.monotonic()
    proc = subprocess.Popen([app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    shown = None
    while time.monotonic() - start < timeout and proc.poll() is None:
        if proc.pid in x.pids():
            shown = (time.monotonic() - start) * 1000
            break
        time.sleep(0.01)
    time.sleep(1.5)
    rollup = read(f"/proc/{proc.pid}/smaps_rollup")
    pss = re.search(r"^Pss:\s+(\d+)", rollup, re.M)
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    time.sleep(1)
    return shown, int(pss.group(1)) if pss else None


def launch(apps, rounds):
    x = X11()
    apps = apps or [a for a in ("qterminal", "kokage-control", "kokage-notes", "qpdfview", "lximage-qt")
                    if shutil.which(a)]
    out = {}
    for app in apps:
        times, pss = [], []
        for _ in range(rounds):
            ms, kib = launch_once(x, app)
            if ms is not None:
                times.append(round(ms, 1))
            if kib:
                pss.append(kib)
        ordered = sorted(times)
        out[app] = {"first_ms": times[0] if times else None,
                    "median_ms": ordered[len(ordered) // 2] if ordered else None,
                    "max_ms": ordered[-1] if ordered else None, "runs_ms": times,
                    "pss_kib_median": sorted(pss)[len(pss) // 2] if pss else None}
        print(f"  {app:<16} 첫 실행 {out[app]['first_ms']} ms, 중앙값 {out[app]['median_ms']} ms, "
              f"PSS {mib(out[app]['pss_kib_median']).strip()}", flush=True)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="kokage-memdiag", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("snapshot")
    s.add_argument("-o", "--output", default=f"kokage-memdiag-{time.strftime('%Y%m%d-%H%M%S')}.json")
    s.add_argument("--seconds", type=int, default=30, help="CPU·전력 측정 시간 (기본 30)")
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    so = sub.add_parser("soak")
    so.add_argument("--minutes", type=float, default=240)
    so.add_argument("--interval", type=int, default=300)
    so.add_argument("-o", "--output", default="kokage-soak.csv")
    cy = sub.add_parser("cycle")
    cy.add_argument("--rounds", type=int, default=20)
    cy.add_argument("--wait", type=float, default=4)
    cy.add_argument("-o", "--output", default="kokage-cycle.csv")
    cy.add_argument("apps", nargs="*")
    su = sub.add_parser("suspend")
    su.add_argument("--rounds", type=int, default=5)
    su.add_argument("--seconds", type=int, default=20)
    su.add_argument("-o", "--output", default="kokage-suspend.csv")
    ra = sub.add_parser("rate")
    ra.add_argument("--rates", default="60,165")
    ra.add_argument("--minutes", type=float, default=5)
    ra.add_argument("--settle", type=int, default=60)
    ra.add_argument("-o", "--output", default="kokage-rate.json")
    la = sub.add_parser("launch")
    la.add_argument("--rounds", type=int, default=5)
    la.add_argument("-o", "--output", default="kokage-launch.json")
    la.add_argument("apps", nargs="*")
    be = sub.add_parser("bench")
    be.add_argument("--rounds", type=int, default=5)
    be.add_argument("--seconds", type=int, default=120)
    be.add_argument("-o", "--output", default=None)
    sub.add_parser("_root")
    args = p.parse_args(argv)
    if args.cmd == "_root":
        print(json.dumps(root_part()))
    elif args.cmd == "snapshot":
        data = snapshot(args.seconds)
        Path(args.output).write_text(json.dumps(data, ensure_ascii=False, indent=1))
        report(data)
        print(f"저장: {args.output}")
    elif args.cmd == "compare":
        compare(json.loads(Path(args.a).read_text()), json.loads(Path(args.b).read_text()))
    elif args.cmd == "launch":
        data = launch(args.apps, args.rounds)
        Path(args.output).write_text(json.dumps(data, ensure_ascii=False, indent=1))
    elif args.cmd == "bench":
        thp = re.search(r"\[(\w+)\]", read("/sys/kernel/mm/transparent_hugepage/enabled"))
        output = args.output or f"kokage-bench-thp-{thp.group(1) if thp else 'unknown'}-{time.strftime('%H%M')}.json"
        print(f"1/2 유휴 {args.seconds}초 측정 — 손대지 마세요.", flush=True)
        data = snapshot(args.seconds)
        report(data)
        print("2/2 앱 실행 시간", flush=True)
        data["launch"] = launch([], args.rounds)
        Path(output).write_text(json.dumps(data, ensure_ascii=False, indent=1))
        print(f"저장: {output}")
    elif args.cmd == "soak":
        cmd_soak(args)
    elif args.cmd == "cycle":
        cmd_cycle(args)
    elif args.cmd == "suspend":
        cmd_suspend(args)
    elif args.cmd == "rate":
        cmd_rate(args)
    else:
        p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
