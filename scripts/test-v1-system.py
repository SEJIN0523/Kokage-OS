"""Unit tests for the v1 system pieces (feat/v1-system). No root, no APT, no network.

  python3 scripts/test-v1-system.py
"""
import configparser
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "config/includes.chroot/usr/lib/kokage"
sys.path.insert(0, str(LIB))


def check(cond, message):
    if not cond:
        raise SystemExit("FAIL: " + message)


def test_input():
    cfg = configparser.ConfigParser(interpolation=None, strict=True)
    cfg.optionxform = str
    cfg.read(ROOT / "config/includes.chroot/etc/skel/.config/fcitx5/config", encoding="utf-8")
    keys = set(cfg["Hotkey/TriggerKeys"].values())
    check({"Hangul", "Alt_R"} <= keys, "Hangul and right Alt must both toggle Korean")
    check(cfg["Behavior"]["OverrideXkbOption"] == "True", "fcitx5 must keep the XKB option")
    check("korean:ralt_hangul" in cfg["Behavior"]["CustomXkbOption"].split(","), "right Alt must map to Hangul")
    print("PASS: right Alt / Hangul key / Ctrl+Space toggle Korean input")


SIM = """NOTE: This is only a simulation!
Inst libssl3t64 [3.5.1-1] (3.5.1-1+deb13u1 Debian-Security:13/stable-security [amd64])
Inst firefox-esr [140.4.0esr-1~deb13u1] (140.5.0esr-1~deb13u1 Debian-Security:13/stable-security [amd64])
Inst linux-image-6.12.57+deb13-amd64 (6.12.57-1 Debian:13.2/stable [amd64])
Inst tzdata [2025b-4] (2025b-4+deb13u1 Debian:13.2/stable [all])
Conf libssl3t64 (3.5.1-1+deb13u1 Debian-Security:13/stable-security [amd64])
"""


def test_update_core():
    import update_core as core
    plan = core.parse_simulation(SIM)
    check([u["name"] for u in plan["upgrades"]] == ["libssl3t64", "firefox-esr", "tzdata"], "upgrades parsed")
    check(plan["upgrades"][0] == {"name": "libssl3t64", "old": "3.5.1-1", "new": "3.5.1-1+deb13u1", "security": True}, "fields")
    check(plan["new"][0]["name"].startswith("linux-image-") and not plan["removed"], "new kernel, no removal")
    check(core.parse_simulation("Remv foo [1]\n")["removed"] == ["foo"], "removal parsed")
    check(core.parse_uris("'http://x/a.deb' a.deb 1200 SHA256:1\n'http://x/b.deb' b.deb 300 SHA256:2\n") == 1500, "uri sizes")
    check(core.parse_status_fd("dlstatus:1:42.5:Downloading") == ("downloading", 42), "dlstatus")
    check(core.parse_status_fd("pmstatus:tzdata:100:Installed") == ("installing", 100), "pmstatus")
    check(core.parse_status_fd("garbage") is None and core.parse_status_fd("pmstatus:x:y:z") is None, "bad status lines")
    check(core.needs_reboot(["linux-image-6.12.57+deb13-amd64"]) and core.needs_reboot(["libc6"]), "kernel/libc need reboot")
    check(not core.needs_reboot(["tzdata", "firefox-esr"]), "apps apply at once")
    check(core.label(plan) == "업데이트 4개" and core.label(plan, "1.0.1") == "1.0.1", "label")
    check(core.label({"upgrades": [], "new": [], "removed": []}) is None, "no updates → no fake version")
    log = core.changes(plan, "2026-12-08")
    check(log[0]["items"][0] == "보안 업데이트 2개" and len(log[0]["items"]) == 5, "changelog summary")
    with tempfile.TemporaryDirectory() as tmp:
        sysfs = Path(tmp)
        (sysfs / "BAT0").mkdir()
        (sysfs / "BAT0/type").write_text("Battery\n")
        (sysfs / "BAT0/capacity").write_text("18\n")
        (sysfs / "ADP0").mkdir()
        (sysfs / "ADP0/online").write_text("0\n")
        ok, reason = core.battery_ok(sysfs)
        check(not ok and "18%" in reason, "low battery on DC refuses")
        (sysfs / "ADP0/online").write_text("1\n")
        check(core.battery_ok(sysfs)[0], "AC allows")
        check(core.battery_ok(Path(tmp) / "none")[0], "desktop without battery allows")
    print("PASS: update plan, sizes, progress, reboot need, labels, changelog, battery guard")


def run_cli(env, *args):
    out = subprocess.run([sys.executable, str(LIB / "kokage_update.py"), *args], env=env,
                         capture_output=True, text=True, timeout=30)
    return out.returncode, json.loads(out.stdout.strip().splitlines()[-1])


def test_cli():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "apt-get").write_text("#!/bin/sh\ncat \"$FAKE_SIM\"\n")
        (bin_dir / "apt-cache").write_text("#!/bin/sh\nprintf 'kokage-desktop:\\n  Installed: (none)\\n  Candidate: (none)\\n'\n")
        for f in bin_dir.iterdir():
            f.chmod(0o755)
        sim = tmp / "sim.txt"
        sim.write_text(SIM)
        state = tmp / "state"
        state.mkdir()
        (tmp / "release.json").write_text('{"version": "1.0.0", "channel": "개인 안정"}')
        (tmp / "changelog.json").write_text('[{"version": "1.0.0", "date": "2026-12-08", "items": ["첫 버전"]}]')
        env = dict(os.environ, KOKAGE_UPDATE_TEST_PATH=f"{bin_dir}:/usr/bin:/bin", FAKE_SIM=str(sim), KOKAGE_UPDATE_STATE=str(state),
                   KOKAGE_RELEASE_JSON=str(tmp / "release.json"), KOKAGE_CHANGELOG_JSON=str(tmp / "changelog.json"),
                   HOME=str(tmp))
        # update_core reads its paths at import; the CLI inserts /usr/lib/kokage first, so point it at the source tree.
        env["PYTHONPATH"] = str(LIB)
        code, data = run_cli(env, "status")
        k = data["kokage"]
        check(code == 0 and k["installed"] == "1.0.0" and k["latest"] == "업데이트 4개", "status labels pending updates")
        check(k["state"] == "idle" and k["progress"] is None and not k["reboot_required"], "idle status")
        check(k["rollback"]["available"] is False and k["changelog"][-1]["version"] == "1.0.0", "rollback + changelog")
        check(set(k) >= {"installed", "channel", "latest", "checked_at", "state", "progress", "error",
                          "reboot_required", "changelog", "history", "rollback"}, "BACKENDS.md fields present")
        # A stuck job must not spin forever.
        (state / "state.json").write_text(json.dumps({"state": "installing", "updated": 0}))
        code, data = run_cli(env, "status")
        check(data["kokage"]["state"] == "failed" and data["kokage"]["error"], "stale job reported as failed")
        # Rollback is offered only when every previous package file is kept.
        (state / "state.json").write_text(json.dumps({"state": "idle", "updated": 0}))
        rb = state / "rollback"
        rb.mkdir()
        (rb / "manifest.json").write_text(json.dumps({"label": "12월 08일 업데이트 이전", "date": "2026-12-08",
                                                      "packages": [{"name": "tzdata", "deb": "tzdata_2025b-4_all.deb"}]}))
        code, data = run_cli(env, "status")
        check(not data["kokage"]["rollback"]["available"], "missing .deb → no rollback")
        (rb / "tzdata_2025b-4_all.deb").write_bytes(b"x")
        code, data = run_cli(env, "status")
        check(not data["kokage"]["rollback"]["available"], "old Debian .deb does not enable rollback")
        (rb / "manifest.json").write_text(json.dumps({"label": "이전 Kokage", "packages": [
            {"name": "kokage-desktop", "deb": "kokage-desktop_1.0_amd64.deb", "sha256": "a" * 64}]}))
        (rb / "kokage-desktop_1.0_amd64.deb").write_bytes(b"fixture")
        code, data = run_cli(env, "status")
        check(data["kokage"]["rollback"]["available"], "Kokage snapshot can offer authenticated recovery")
        code, data = run_cli(env, "install", "--dry-run")
        check(code == 0 and data == {"dry_run": True, "action": "install"} or os.geteuid() == 0, "dry-run touches nothing")
        code, data = run_cli(env, "frobnicate")
        check(code == 1 and data["code"] == "DENIED", "unknown action refused")
    print("PASS: kokage-update status JSON, stale job, rollback availability, dry-run, unknown action")


def test_policy():
    import xml.etree.ElementTree as ET
    tree = ET.parse(ROOT / "config/includes.chroot/usr/share/polkit-1/actions/org.kokage.update.policy")
    actions = {a.get("id"): a for a in tree.getroot().iter("action")}
    check(set(actions) == {"org.kokage.update.refresh", "org.kokage.update.install", "org.kokage.update.rollback"}, "actions")
    for ident, action in actions.items():
        notes = {n.get("key"): n.text for n in action.iter("annotate")}
        check(notes["org.freedesktop.policykit.exec.path"] == "/usr/lib/kokage/update-helper", ident + " path")
        check(notes["org.freedesktop.policykit.exec.argv1"] == ident.rsplit(".", 1)[1], ident + " argv1 pinned")
        active = action.find("defaults/allow_active").text
        check(active == ("yes" if ident.endswith("refresh") else "auth_admin_keep"), ident + " needs admin")
    helper = (ROOT / "config/includes.chroot/usr/lib/kokage/update-helper").read_text()
    check('"PKEXEC_UID" not in os.environ' in helper, "jobs cannot be started through pkexec")
    print("PASS: Polkit: refresh without password, install/rollback admin, helper path and first argument pinned")


FAKE_APT = r"""#!/bin/bash
fd=""; mode=install
for a in "$@"; do
  case "$a" in APT::Status-Fd=*) fd=${a#APT::Status-Fd=} ;; -s) mode=sim ;; --print-uris) mode=uris ;;
    download) mode=download ;; -d) mode=dl ;; --allow-downgrades) mode=rollback ;; esac
done
echo "$mode $*" >> "$FAKE_LOG"
case $mode in
  sim) cat "$FAKE_SIM" ;;
  uris) echo "'http://x/a.deb' a.deb 1000 SHA256:1" ;;
  download) spec=${@: -1}; touch "${spec%%=*}_${spec#*=}_amd64.deb" ;;
  dl) for p in 10 60 100; do echo "dlstatus:1:$p:x" >&"$fd"; done ;;
  install|rollback) for p in 20 100; do echo "pmstatus:x:$p:y" >&"$fd"; done; exit "${FAKE_FAIL:-0}" ;;
esac
"""


def test_helper_jobs():
    from importlib.machinery import SourceFileLoader
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        os.environ["KOKAGE_UPDATE_STATE"] = str(tmp / "state")
        import importlib
        import update_core
        importlib.reload(update_core)
        helper = SourceFileLoader("helper", str(LIB / "update-helper")).load_module()
        helper.core = update_core
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "apt-get").write_text(FAKE_APT)
        (bin_dir / "apt-get").chmod(0o755)
        (bin_dir / "dpkg").write_text("#!/bin/sh\nexit 0\n")
        (bin_dir / "dpkg").chmod(0o755)
        (tmp / "sim").write_text(SIM)
        log = tmp / "log"
        helper.APT_ENV.update(PATH=f"{bin_dir}:/usr/bin:/bin", FAKE_SIM=str(tmp / "sim"), FAKE_LOG=str(log))
        helper.job_install()
        st = update_core.state()
        check(st["state"] == "idle" and st["reboot_required"], "install finished; new kernel needs reboot")
        check(update_core.history()[0]["result"] == "success", "history success")
        info = update_core.rollback_info()
        check(not info["available"], "Debian security packages cannot be rolled back via the GUI")
        kept = sorted(p.name for p in update_core.ROLLBACK.glob("*.deb"))
        check(not kept, "Debian packages are not preserved for downgrade")
        modes = [line.split()[0] for line in log.read_text().splitlines()]
        check(modes.index("dl") < modes.index("install"), "download completes before dpkg runs")
        check("--force-confold" in log.read_text(), "local config files kept")
        try:
            helper.job_rollback()
        except helper.Failure as error:
            check(error.code == "DENIED", "denies rollback without an authenticated Kokage package")
        else:
            raise AssertionError("rollback unexpectedly proceeded")
        helper.APT_ENV["FAKE_FAIL"] = "1"
        helper.job_install()
        st = update_core.state()
        check(st["state"] == "failed" and st["error"] and update_core.history()[0]["result"] == "failed", "failed install reported")
    print("PASS: update job: download before install, conffiles kept, Debian rollback denied, failure reported")


PANEL = """[General]
panels=panel1

[panel1]
plugins=fancymenu,quicklaunch,taskbar,statusnotifier,tray,volume,worldclock,showdesktop
position=Bottom
panelSize=48
iconSize=28
hidable=false

[quicklaunch]
type=quicklaunch
apps\\1\\desktop=/usr/share/applications/kokage-files.desktop
apps\\2\\desktop=/usr/share/applications/firefox-esr.desktop
apps\\size=2

[taskbar]
type=taskbar
buttonWidth=44
"""


def test_taskbar():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        conf = tmp / "cfg/lxqt/panel.conf"
        conf.parent.mkdir(parents=True)
        conf.write_text(PANEL)
        runtime = tmp / "run"
        runtime.mkdir(mode=0o700)
        env = dict(os.environ, XDG_CONFIG_HOME=str(tmp / "cfg"), XDG_RUNTIME_DIR=str(runtime), PATH="/usr/bin:/bin")
        # The backend refuses to write as root; run as an unprivileged user when the test itself is root.
        prefix = []
        if os.geteuid() == 0:
            prefix = ["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups"]
            tmp.chmod(0o755)
            for path in [tmp, *tmp.rglob("*")]:
                os.chown(path, 65534, 65534)

        def call(*args):
            out = subprocess.run([*prefix, sys.executable, str(LIB / "backend.py"), "taskbar", *args], env=env,
                                 capture_output=True, text=True, timeout=20)
            return out.returncode, json.loads(out.stdout)
        code, st = call("status")
        check(code == 0 and st == {"position": "bottom", "size": "medium", "icon_size": 28, "spacing": "normal",
                                   "autohide": False, "pinned": ["/usr/share/applications/kokage-files.desktop",
                                                                  "/usr/share/applications/firefox-esr.desktop"]}, f"status {st}")
        quick = PANEL[PANEL.index("[quicklaunch]"):PANEL.index("[taskbar]")]
        for arg, key, value in (("size=large", "size", "large"), ("icon_size=32", "icon_size", 32),
                                ("spacing=wide", "spacing", "wide"), ("autohide=true", "autohide", True),
                                ("position=left", "position", "left")):
            code, st = call("set", arg)
            check(code == 0 and st[key] == value, f"set {arg}: {st}")
        text = conf.read_text()
        check("panelSize=56" in text and "iconSize=32" in text and "buttonWidth=52" in text and "hidable=true" in text
              and "visible-margin=true" in text and "position=Left" in text, "keys written")
        check(quick in text, "pinned apps untouched byte for byte")
        check(st["restarted"] is False, "outside LXQt the file is saved without restarting anything")
        before = conf.read_bytes()
        for bad in ("size=huge", "icon_size=27", "position=middle", "pinned=x", "autohide=yes", "../x=1"):
            code, st = call("set", bad)
            check(code == 1 and st["code"] == "DENIED", f"refused {bad}")
        code, st = call("set", "size=small", "--dry-run")
        check(code == 0 and st["dry_run"] and conf.read_bytes() == before, "dry-run and refusals change nothing")
    print("PASS: kokage-taskbar status, five settings, pinned apps preserved, invalid values refused, dry-run")


def test_boot_menus():
    hook = ROOT / "config/hooks/live/0210-kokage-boot-menu.hook.binary"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "boot/grub").mkdir(parents=True)
        (tmp / "isolinux").mkdir()
        (tmp / "boot/grub/grub.cfg").write_text(
            'menuentry "Live system (amd64)" --hotkey=l {\n}\nmenuentry "Live system (amd64 fail-safe mode)" {\n}\n'
            'menuentry "Start installer" --hotkey=i {\n}\nmenuentry "Start installer with speech synthesis" {\n}\n')
        (tmp / "boot/grub/config.cfg").write_text("set default=0\nset timeout=3\n")
        (tmp / "isolinux/isolinux.cfg").write_text("timeout 30\n")
        (tmp / "isolinux/live.cfg").write_text("label live-amd64\n\tmenu label ^Live system (amd64)\n")
        subprocess.run(["sh", str(hook)], cwd=tmp, check=True)
        grub = (tmp / "boot/grub/grub.cfg").read_text()
        check('"Kokage OS - Try without installing"' in grub and "(safe graphics)" in grub, "live entries renamed")
        check('"Install Kokage OS"' in grub and "Start installer with speech synthesis" in grub, "installer renamed, others kept")
        check(grub.isascii(), "GRUB fonts are ASCII-only")
        check((tmp / "boot/grub/config.cfg").read_text().count("set timeout=") == 1 and "set timeout=10" in
              (tmp / "boot/grub/config.cfg").read_text(), "GRUB waits 10 s")
        check("timeout 100" in (tmp / "isolinux/isolinux.cfg").read_text(), "ISOLINUX waits 10 s")
        check("^Kokage OS - Try without installing" in (tmp / "isolinux/live.cfg").read_text(), "BIOS menu renamed")

    script = ROOT / "config/includes.chroot/etc/grub.d/35_kokage_other_efi"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        esp = tmp / "esp-hiyori/EFI"
        for d, f in (("fedora", "shimx64.efi"), ("BOOT", "BOOTX64.EFI"), ("Microsoft", "bootmgfw.efi"), ("bad name", "shimx64.efi")):
            (esp / d).mkdir(parents=True)
            (esp / d / f).write_text("x")
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        fakes = {
            "lsblk": "printf '/dev/nvme0n1p1 C12A7328-F81F-11D2-BA4B-00A0C93EC93B\\n/dev/nvme1n1p1 c12a7328-f81f-11d2-ba4b-00a0c93ec93b\\n/dev/nvme1n1p2 0fc63daf-8483-4772-8e79-3d69d8477de4\\n'",
            "findmnt": "echo /dev/nvme0n1p1",
            "blkid": "echo ABCD-1234",
            "mount": f'cp -r {tmp}/esp-hiyori/EFI "${{@: -1}}/"',
            "umount": "exit 0",
        }
        for name, body in fakes.items():
            (bin_dir / name).write_text("#!/bin/bash\n" + body + "\n")
            (bin_dir / name).chmod(0o755)
        efi = Path("/sys/firmware/efi")
        text = (script.read_text().replace("[ -d /sys/firmware/efi ] || exit 0", "")
                if not efi.is_dir() else script.read_text())
        out = subprocess.run(["sh", "-c", text], env=dict(os.environ, PATH=f"{bin_dir}:/usr/bin:/bin"),
                             capture_output=True, text=True, timeout=20).stdout
        check(out.count("menuentry") == 1, "one entry (own ESP, Windows, BOOT and unsafe names skipped): " + out)
        check("menuentry 'Hiyori OS / Fedora (other disk)'" in out and "--fs-uuid --set=root ABCD-1234" in out
              and "chainloader /EFI/fedora/shimx64.efi" in out, "Hiyori chainloads its own shim")
    print("PASS: Live USB menu names and 10 s timeout; installed GRUB lists Hiyori from its own ESP")


def test_battery():
    from importlib.machinery import SourceFileLoader
    import importlib
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        os.environ["KOKAGE_BATTERY_SYSFS"] = str(tmp)
        os.environ["KOKAGE_BATTERY_CONF"] = str(tmp / "etc/battery.conf")
        import battery_care as care
        importlib.reload(care)
        check(care.status()["supported"] is False, "no interface → unsupported, nothing emulated")
        mode = tmp / "bus/platform/drivers/ideapad_acpi/VPC2004:00/conservation_mode"
        mode.parent.mkdir(parents=True)
        mode.write_text("0\n")
        st = care.status()
        check(st["method"] == "ideapad" and st["protect"] is False and st["limits"] == [], "Lenovo conservation mode")
        check(care.target(["set", "protect=on"], st) == "protect=on", "protect on")
        for bad in (["set", "limit=80"], ["set", "protect=maybe"], ["set", "x"], ["protect=on"]):
            try:
                care.target(bad, st)
                check(False, f"refused {bad}")
            except ValueError:
                pass
        helper = SourceFileLoader("battery_helper", str(LIB / "battery-helper")).load_module()
        helper.care = care
        check(helper.apply("protect=on") and mode.read_text() == "1", "helper writes conservation_mode")
        helper.remember("protect=on")
        mode.write_text("0")   # firmware forgot it
        check(helper.apply(helper.CONF.read_text().strip()) and mode.read_text() == "1", "restore re-applies the choice")
        import shutil
        shutil.rmtree(tmp / "bus")
        bat = tmp / "class/power_supply/BAT0"
        bat.mkdir(parents=True)
        (bat / "charge_control_end_threshold").write_text("100\n")
        st = care.status()
        check(st["method"] == "threshold" and st["limits"] == [60, 80, 90, 100] and not st["protect"], "threshold method")
        check(care.target(["set", "protect=on"], st) == "limit=80" and care.target(["set", "limit=60"], st) == "limit=60", "threshold args")
        try:
            care.target(["set", "limit=55"], st)
            check(False, "limit 55 refused")
        except ValueError:
            pass
        check(helper.apply("limit=80") and care.status()["limit"] == 80 and care.status()["protect"], "threshold written")
        try:
            helper.apply("limit=1;reboot")
            check(False, "injection refused")
        except ValueError:
            pass
    print("PASS: battery protection: Lenovo conservation and thresholds, strict values, boot restore, unsupported reported")


FAKE_NMCLI = r"""#!/bin/bash
echo "ARGV $*" >> "$NM_LOG"
for a in "$@"; do case "$a" in --passwd-file) next=1 ;; *) if [ -n "${next:-}" ]; then cat "$a" >> "$NM_LOG"; echo "FILE $a" >> "$NM_LOG"; next=; fi ;; esac; done
case "$*" in
  *"radio wifi"*) echo enabled ;;
  *"WIFI-HW general"*) echo enabled ;;
  *"connection show"*) cat "$NM_SAVED" 2>/dev/null; true ;;
  *"dev wifi list"*) printf 'yes:80:WPA2:Home\\:5G\nno:40:WPA2:Cafe\nno:30:WPA2:Cafe\nno:20::Open\n' ;;
  *"dev wifi connect"*) echo "Home\\:5G:802-11-wireless" > "$NM_SAVED" ;;
  *"device"*) printf 'wlp1s0:wifi:connected\n' ;;
esac
"""


def test_network():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "nmcli").write_text(FAKE_NMCLI)
        (bin_dir / "nmcli").chmod(0o755)
        runtime = tmp / "run"
        runtime.mkdir(mode=0o700)
        log = tmp / "nm.log"
        env = dict(os.environ, NM_LOG=str(log), NM_SAVED=str(tmp / "saved"), XDG_RUNTIME_DIR=str(runtime))
        prefix = []
        if os.geteuid() == 0:
            prefix = ["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups"]
            tmp.chmod(0o755)
            for path in [tmp, *tmp.rglob("*")]:
                os.chown(path, 65534, 65534)
        code = (f"import sys; sys.path.insert(0, {str(LIB)!r}); import backend; sys.modules['backend'] = backend;"
                f"from pathlib import Path; fake = Path({str(bin_dir)!r}); real = backend.run;"
                "backend.run = lambda argv, timeout=6: real([str(fake / argv[0]) if (fake / argv[0]).exists() else argv[0], *argv[1:]], timeout);"
                "sys.argv = ['backend.py', 'network', *sys.argv[1:]]; backend.main()")

        def call(*args, stdin=""):
            out = subprocess.run([*prefix, sys.executable, "-c", code, *args], env=env, input=stdin,
                                 capture_output=True, text=True, timeout=20)
            return out.returncode, json.loads(out.stdout.strip().splitlines()[-1])
        code_, st = call("status")
        nets = st["wifi"]["networks"]
        check(code_ == 0 and [n["ssid"] for n in nets] == ["Home:5G", "Cafe", "Open"], f"one row per SSID, escapes undone: {nets}")
        check(not nets[2]["secure"] and nets[0]["active"], "open network and active flags")
        code_, res = call("connect", "Home:5G", "--password-stdin", stdin="correct horse 99\n")
        text = log.read_text()
        argv_lines = [l for l in text.splitlines() if l.startswith("ARGV")]
        check(code_ == 0 and res["action"] == "connect", f"connect ok {res}")
        check(not any("correct horse" in l for l in argv_lines), "password never on a command line")
        check("802-11-wireless-security.psk:correct horse 99" in text, "password handed over in the private file")
        leftover = [p for p in runtime.iterdir() if p.name.startswith("kokage-wifi-")]
        check(not leftover, "secret file removed")
        code_, res = call("connect", "Cafe", "--password-stdin", stdin="short\n")
        check(code_ == 1 and res["code"] == "DENIED", "too-short WPA password refused before nmcli")
        code_, res = call("connect", "-bad")
        check(code_ == 1, "option-like SSID refused")
        code_, st = call("status")
        check(st["wifi"]["networks"][0]["saved"], "saved flag after connecting")
    print("PASS: Wi-Fi list deduplicated, password via private file only, removed afterwards, invalid input refused")


def test_review_fixes():
    """Regressions found in the 2026-12-08 review (fix/v1-review)."""
    from importlib.machinery import SourceFileLoader
    import importlib
    import shutil
    import threading
    import time
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        os.environ["KOKAGE_UPDATE_STATE"] = str(tmp / "state")
        os.environ["KOKAGE_APT_CACHE"] = str(tmp / "cache")
        (tmp / "cache").mkdir()
        import update_core
        importlib.reload(update_core)
        helper = SourceFileLoader("helper_review", str(LIB / "update-helper")).load_module()
        helper.core = update_core
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "apt-get").write_text(FAKE_APT)
        (bin_dir / "dpkg").write_text("#!/bin/sh\nexit 0\n")
        for f in bin_dir.iterdir():
            f.chmod(0o755)
        (tmp / "sim").write_text(SIM)
        log = tmp / "log"
        helper.APT_ENV.update(PATH=f"{bin_dir}:/usr/bin:/bin", FAKE_SIM=str(tmp / "sim"), FAKE_LOG=str(log))
        helper.preflight = lambda: None

        # 1. The Install / Undo buttons go through action_*: they must not block on their own state.
        real_run = subprocess.run
        started = []

        def fake_run(argv, *a, **k):
            if argv and argv[0] in ("systemctl", "systemd-run"):
                started.append(argv)
                return subprocess.CompletedProcess(argv, 0, "", "")
            return real_run(argv, *a, **k)
        subprocess.run = fake_run
        try:
            check(helper.action_install() == {"started": True}, "install request starts the job")
            check(any(a[0] == "systemd-run" and a[-1] == "run-install" for a in started), "job unit started")
            check(update_core.state()["state"] == "checking", "state busy while the job runs")
            try:
                helper.action_install()
                check(False, "second install while busy refused")
            except helper.Failure as error:
                check(error.code == "BUSY", "second install → BUSY")
            update_core.STATE.write_text(json.dumps({"state": "idle", "updated": time.time()}))
            update_core.ROLLBACK.mkdir(parents=True, exist_ok=True)
            (update_core.ROLLBACK / "kokage-desktop_1.0_amd64.deb").write_text("x")
            update_core.MANIFEST.write_text(json.dumps({"label": "x", "packages": [{"name": "kokage-desktop",
                "deb": "kokage-desktop_1.0_amd64.deb", "sha256": "a" * 64}]}))
            started.clear()
            check(helper.action_rollback() == {"started": True} and started[-1][-1] == "run-rollback", "rollback request starts")
        finally:
            subprocess.run = real_run

        # 2. A large upgrade prints far more than a pipe buffer; progress reading must not deadlock.
        noisy = tmp / "noisy"
        noisy.mkdir()
        (noisy / "apt-get").write_text(
            "#!/bin/bash\nfor a in \"$@\"; do case \"$a\" in APT::Status-Fd=*) fd=${a#APT::Status-Fd=} ;; esac; done\n"
            "head -c 3000000 /dev/zero | tr '\\0' 'x'\necho 'pmstatus:x:100:y' >&\"$fd\"\n")
        (noisy / "apt-get").chmod(0o755)
        saved_path = helper.APT_ENV["PATH"]
        helper.APT_ENV["PATH"] = f"{noisy}:/usr/bin:/bin"
        seen, box = [], {}
        worker = threading.Thread(target=lambda: box.setdefault("r", helper.apt(["install"], timeout=60,
                                                                                 progress=lambda *p: seen.append(p))))
        worker.daemon = True
        worker.start()
        worker.join(45)
        helper.APT_ENV["PATH"] = saved_path
        check(not worker.is_alive(), "apt with 3 MB of output finishes (no pipe deadlock)")
        check(box["r"].returncode == 0 and seen == [("installing", 100)] and len(box["r"].stdout) >= 3000000,
              "progress and full log kept")

        # 3. Previous versions come from the APT cache first (Debian drops them from its index).
        (tmp / "cache/tzdata_2025b-4_all.deb").write_text("cached")
        (tmp / "cache/foo_1%3a2.0-1_amd64.deb").write_text("cached")
        check(update_core.cached_deb("foo:amd64", "1:2.0-1").name == "foo_1%3a2.0-1_amd64.deb", "epoch file name")
        check(update_core.cached_deb("foo", "2.0-1") is None, "other version not taken")
        update_core.STATE.write_text(json.dumps({"state": "idle"}))
        log.write_text("")
        helper.job_install()
        downloads = [line for line in log.read_text().splitlines() if line.startswith("download")]
        check(not downloads, "Debian package versions not downloaded for downgrade")
        check(not (update_core.ROLLBACK / "tzdata_2025b-4_all.deb").exists(), "cached Debian copy not kept for rollback")
        check(not update_core.rollback_info()["available"], "Debian rollback not offered")

    # 4. A wrong Wi-Fi password must not leave a saved profile behind.
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "nmcli").write_text(r"""#!/bin/bash
echo "ARGV $*" >> "$NM_LOG"
case "$*" in
  *"connection show"*) cat "$NM_SAVED" 2>/dev/null; true ;;
  *"dev wifi connect"*) echo "Cafe:802-11-wireless" > "$NM_SAVED"; echo "Error: Secrets were required" >&2; exit 4 ;;
  *"connection up"*) echo "Error: Secrets were required" >&2; exit 4 ;;
  *"connection delete"*) rm -f "$NM_SAVED" ;;
  *"dev wifi list"*) printf 'no:40:WPA2:Cafe\n' ;;
esac
""")
        (bin_dir / "nmcli").chmod(0o755)
        runtime = tmp / "run"
        runtime.mkdir(mode=0o700)
        nm_log = tmp / "nm.log"
        env = dict(os.environ, NM_LOG=str(nm_log), NM_SAVED=str(tmp / "saved"), XDG_RUNTIME_DIR=str(runtime))
        prefix = []
        if os.geteuid() == 0:
            prefix = ["setpriv", "--reuid=65534", "--regid=65534", "--clear-groups"]
            tmp.chmod(0o755)
            for path in [tmp, *tmp.rglob("*")]:
                os.chown(path, 65534, 65534)
        code = (f"import sys; sys.path.insert(0, {str(LIB)!r}); import backend; sys.modules['backend'] = backend;"
                f"from pathlib import Path; fake = Path({str(bin_dir)!r}); real = backend.run;"
                "backend.run = lambda argv, timeout=6: real([str(fake / argv[0]) if (fake / argv[0]).exists() else argv[0], *argv[1:]], timeout);"
                "sys.argv = ['backend.py', 'network', *sys.argv[1:]]; backend.main()")
        out = subprocess.run([*prefix, sys.executable, "-c", code, "connect", "Cafe", "--password-stdin"], env=env,
                             input="wrong password\n", capture_output=True, text=True, timeout=20)
        res = json.loads(out.stdout.strip().splitlines()[-1])
        check(out.returncode == 1 and "암호" in res["error"], f"wrong password reported: {res}")
        check(not (tmp / "saved").exists() and "connection delete id Cafe" in nm_log.read_text(),
              "profile created by the failed attempt removed")

    # 5. GRUB: Hiyori on Kokage's own (shared) ESP is listed, read in place without a second mount.
    script = (ROOT / "config/includes.chroot/etc/grub.d/35_kokage_other_efi").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for d, f in (("fedora", "shimx64.efi"), ("debian", "shimx64.efi"), ("Microsoft", "bootmgfw.efi")):
            (tmp / "own/EFI" / d).mkdir(parents=True)
            (tmp / "own/EFI" / d / f).write_text("x")
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        for name, body in {"lsblk": "printf '/dev/nvme0n1p1 c12a7328-f81f-11d2-ba4b-00a0c93ec93b\\n'",
                           "findmnt": "echo /dev/nvme0n1p1", "blkid": "echo WIN-ESP1",
                           "mount": f"touch {tmp}/mounted; exit 32", "umount": "exit 0"}.items():
            (bin_dir / name).write_text("#!/bin/bash\n" + body + "\n")
            (bin_dir / name).chmod(0o755)
        text = script.replace("[ -d /sys/firmware/efi ] || exit 0", "").replace("own_root=/boot/efi", f"own_root={tmp}/own")
        out = subprocess.run(["sh", "-c", text], env=dict(os.environ, PATH=f"{bin_dir}:/usr/bin:/bin"),
                             capture_output=True, text=True, timeout=20).stdout
        check(out.count("menuentry") == 1 and "menuentry 'Hiyori OS / Fedora' " in out and "WIN-ESP1" in out
              and "chainloader /EFI/fedora/shimx64.efi" in out, "Hiyori on the shared ESP listed: " + out)
        check(not (tmp / "mounted").exists(), "own ESP not mounted a second time")

    # 6. Battery restore waits for ideapad_acpi, which udev may load after the unit starts.
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        os.environ["KOKAGE_BATTERY_SYSFS"] = str(tmp)
        os.environ["KOKAGE_BATTERY_CONF"] = str(tmp / "battery.conf")
        import battery_care as care
        importlib.reload(care)
        bhelper = SourceFileLoader("battery_helper_review", str(LIB / "battery-helper")).load_module()
        bhelper.care = care
        bhelper.CONF.write_text("protect=on\n")
        mode = tmp / "bus/platform/drivers/ideapad_acpi/VPC2004:00/conservation_mode"

        def driver_loads():
            time.sleep(1.5)
            mode.parent.mkdir(parents=True)
            mode.write_text("0")
        threading.Thread(target=driver_loads, daemon=True).start()
        real_euid, real_argv = os.geteuid, sys.argv
        os.geteuid, sys.argv = (lambda: 0), ["battery-helper", "restore"]
        try:
            rc = bhelper.main()
        finally:
            os.geteuid, sys.argv = real_euid, real_argv
        check(rc == 0 and mode.read_text() == "1", "restore applied once the driver appeared")
    print("PASS: review fixes: install/undo requests start, big upgrade output, APT cache rollback copies, "
          "failed Wi-Fi profile removed, shared-ESP Hiyori entry, battery restore waits for the driver")


def test_top_bar_migration():
    """1.0.7: moved or trimmed 1.0.0–1.0.3 bars still move to the 1.0.4 top bar; custom bars do not."""
    import azure
    import importlib
    cases = {
        "fancymenu, taskbar, statusnotifier, tray, bluetooth, volume, worldclock, showdesktop": True,   # laptop 2026-12-09
        "fancymenu,quicklaunch,taskbar,statusnotifier,tray,bluetooth,volume,worldclock,showdesktop": True,
        "fancymenu,desktopswitch,taskbar,statusnotifier,tray,mount,volume,worldclock,showdesktop": True,  # ISO skel
        azure.TOP_BAR_PLUGINS: False,                                                                 # already new
        "fancymenu,taskbar,cpuload,tray": False,                                                      # user's own plugin
        "taskbar,tray": False,
    }
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        panel = home / ".config/lxqt/panel.conf"
        panel.parent.mkdir(parents=True)
        bin_dir = home / "bin"
        bin_dir.mkdir()
        (bin_dir / "kokage-azure").write_text("#!/bin/sh\nexit 0\n")
        (bin_dir / "kokage-azure").chmod(0o755)
        old_env = dict(os.environ)
        os.environ.update(XDG_CONFIG_HOME=str(home / ".config"), PATH=f"{bin_dir}:{os.environ['PATH']}")
        try:
            import input_migrate
            importlib.reload(input_migrate)
            for plugins, expected in cases.items():
                panel.write_text(f"[General]\npanels=panel1\n\n[panel1]\nplugins={plugins}\nposition=Top\n")
                check(azure.old_single_bar(panel) == expected, f"azure.old_single_bar({plugins!r})")
                (home / "azure.log").unlink(missing_ok=True)
                check(input_migrate.migrate_top_bar() == expected, f"migrate_top_bar({plugins!r})")
            panel.write_text("[General]\npanels=panel1,panel2\n\n[panel1]\nplugins=fancymenu,taskbar\n")
            check(not azure.old_single_bar(panel), "two-panel layouts are not the single bar")
            check(input_migrate.MARKER.name == "input-migrated-6", "marker bumped so skipped accounts retry once")
        finally:
            os.environ.clear()
            os.environ.update(old_env)
    print("PASS: top bar migration: moved/trimmed old bars recognised, new and custom bars left alone, marker 4")


def test_reboot_flag_expires():
    """The restart notice must end with the restart (it hid every later update, 2026-12-09)."""
    import importlib
    import time
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        os.environ["KOKAGE_UPDATE_STATE"] = str(tmp / "state")
        (tmp / "state").mkdir()
        (tmp / "boot_id").write_text("boot-B\n")
        os.environ["KOKAGE_BOOT_ID"] = str(tmp / "boot_id")
        boot = int(time.time()) - 3600
        (tmp / "stat").write_text(f"cpu  1 2 3\nbtime {boot}\n")
        os.environ["KOKAGE_PROC_STAT"] = str(tmp / "stat")
        import update_core as core
        importlib.reload(core)

        def put(state, history):
            core.STATE.write_text(json.dumps(state))
            core.HISTORY.write_text(json.dumps(history))
        stamp = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t))
        put({"state": "idle", "reboot_required": True, "reboot_boot_id": "boot-A"}, [])
        check(not core.state()["reboot_required"], "flag from an earlier boot expires")
        put({"state": "idle", "reboot_required": True, "reboot_boot_id": "boot-B"}, [])
        check(core.state()["reboot_required"], "flag from this boot holds")
        # Written by 1.0.0-1.0.6 (no boot id): judged by the last install time.
        put({"state": "idle", "reboot_required": True},
            [{"version": "업데이트 2개", "date": stamp(boot - 86400), "result": "success"}])
        check(not core.state()["reboot_required"], "legacy flag: install before this boot → expired")
        put({"state": "idle", "reboot_required": True},
            [{"version": "업데이트 2개", "date": stamp(boot + 600), "result": "success"}])
        check(core.state()["reboot_required"], "legacy flag: install after this boot → still needed")
        put({"state": "idle", "reboot_required": False}, [])
        check(not core.state()["reboot_required"], "no flag")
        for key in ("KOKAGE_BOOT_ID", "KOKAGE_PROC_STAT"):
            os.environ.pop(key)
    print("PASS: restart notice ends with the restart (boot id; legacy entries by install time)")


def test_shortcuts_1_0_8():
    """Alt+F4 handed from KWin to kokage-close; desktop/no window → leave dialog."""
    import shutil
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        conf = tmp / "kglobalshortcutsrc"
        env = dict(os.environ, XDG_CONFIG_HOME=str(tmp))
        script = ROOT / "config/includes.chroot/usr/lib/kokage/kwin_shortcuts.py"
        subprocess.run([sys.executable, str(script)], env=env, check=True)
        check("[kwin]\nWindow Close=none,Alt+F4,Close Window" in conf.read_text(), "new file: Alt+F4 cleared")
        conf.write_text("[kwin]\nExpose=Ctrl+F9,Ctrl+F9,Toggle\nWindow Close=Alt+F4,Alt+F4,Close Window\n\n[other]\nx=1\n")
        subprocess.run([sys.executable, str(script)], env=env, check=True)
        text = conf.read_text()
        check("Window Close=none,Alt+F4,Close Window" in text and "Expose=Ctrl+F9" in text and "[other]" in text, text)
        conf.write_text("[kwin]\nWindow Close=Ctrl+Q,Alt+F4,Close Window\n")
        subprocess.run([sys.executable, str(script)], env=env, check=True)
        check("Window Close=Ctrl+Q" in conf.read_text(), "user's own binding kept")
        skel = (ROOT / "config/includes.chroot/etc/skel/.config/lxqt/globalkeyshortcuts.conf").read_text()
        check("[Alt%2BF4.86]" in skel and "Exec=kokage-close" in skel and "[Super_L.85]" in skel, "skel keys")
        if shutil.which("Xvfb"):
            bin_dir = tmp / "bin"
            bin_dir.mkdir()
            (bin_dir / "lxqt-leave").write_text(f"#!/bin/sh\ntouch {tmp}/left\n")
            (bin_dir / "lxqt-leave").chmod(0o755)
            xvfb = subprocess.Popen(["Xvfb", ":78", "-screen", "0", "640x480x24"], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
            try:
                time.sleep(1.5)
                subprocess.run([sys.executable, str(ROOT / "config/includes.chroot/usr/bin/kokage-close")],
                               env=dict(env, DISPLAY=":78", PATH=f"{bin_dir}:{os.environ['PATH']}"), timeout=20)
                check((tmp / "left").exists(), "no active window → leave dialog")
            finally:
                xvfb.terminate()
    print("PASS: 1.0.8 shortcuts: KWin Alt+F4 handed over (user bindings kept), kokage-close opens leave on desktop")


if __name__ == "__main__":
    test_input()
    test_update_core()
    test_cli()
    test_policy()
    test_helper_jobs()
    test_taskbar()
    test_boot_menus()
    test_battery()
    test_network()
    test_review_fixes()
    test_top_bar_migration()
    test_reboot_flag_expires()
    test_shortcuts_1_0_8()
