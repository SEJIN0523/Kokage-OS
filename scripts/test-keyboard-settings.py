"""Regression fixtures for keyboard preferences, stale shortcut markers and root-side fnmode."""
import os
from pathlib import Path
import sys
import tempfile
import shutil
import subprocess
from unittest.mock import patch
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/kokage"
sys.path.insert(0, str(LIB))
import apple_keyboard as apple
import keyboard_settings as keys
import input_migrate as migration
from backend import Failure


def test_fnmode():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        path, conf = root / "fnmode", root / "modprobe.conf"
        path.write_text("3\n")
        apple.set_mode(path, conf, "2")
        assert apple.read(path) == "2" and apple.saved_mode(conf) == "2"
        path.write_text("3\n")
        apple.restore(path, conf)
        assert apple.read(path) == "2"
        try:
            apple.set_mode(path, conf, "0")
            raise AssertionError("unsupported value accepted")
        except ValueError:
            pass
        try:
            apple.set_mode(path, root / "missing" / "conf", "1")
            raise AssertionError("missing directory accepted")
        except OSError:
            assert apple.read(path) == "2"
        with patch.object(apple, "VENDOR", root / "vendor"), patch.object(apple, "PRODUCT", root / "product"), patch.object(apple, "FNMODE", path):
            (root / "vendor").write_text("Apple Inc.\n")
            (root / "product").write_text("MacBookPro12,1\n")
            assert apple.supported()
            (root / "product").write_text("Other computer")
            assert not apple.supported()
    print("PASS: Apple-only detection, validated function key mode, boot restore, rollback")


def test_mapping():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = root / "keyboard.json"
        fcitx = root / "fcitx5"
        fcitx.mkdir()
        (fcitx / "config").write_text("[Hotkey/TriggerKeys]\n0=Control+space\n1=Hangul\n2=Alt_R\n")
        state = {"symbol": "Super_R", "mod4": True}
        def run(argv, timeout=6):
            if argv[0] == "xkbcomp":
                return "    <RWIN> = 134;\n"
            if argv == ["xmodmap", "-pke"]:
                return f'keycode 134 = {state["symbol"]}\n'
            if argv == ["xmodmap", "-pm"]:
                return "mod4 Super_L (0x85)" + (", Super_R (0x86)" if state["mod4"] else "")
            if argv[0] == "xmodmap":
                for command in argv[2::2]:
                    if command.startswith("remove mod4"):
                        state["mod4"] = False
                    if command.startswith("keycode 134 ="):
                        state["symbol"] = command.split("=")[1].strip().split()[0]
                    if command.startswith("add mod4"):
                        state["mod4"] = True
                return ""
            if argv == ["fcitx5-remote"]:
                return "1"
            raise AssertionError(argv)
        with patch.object(keys, "config", return_value=cfg), patch.object(keys, "rwin_available", return_value=True), patch.object(keys, "run", side_effect=run), patch.object(migration, "FCITX", fcitx), patch.dict(os.environ, {"DISPLAY": ":test"}):
            keys.set_value("keyboard.switch_key", "right-command")
            assert state == {"symbol": "Hangul", "mod4": False}
            assert keys.read_config()["switch_key"] == "right-command"
            state.update(symbol="Super_R", mod4=True)  # a fresh X session
            assert keys.restore()["restored"]
            assert state == {"symbol": "Hangul", "mod4": False}
            keys.set_value("keyboard.switch_key", "custom")
            assert state == {"symbol": "Super_R", "mod4": True}
            assert not keys.restore()["restored"]
            state.update(symbol="Alt_R", mod4=False) # customized key must not be replaced
            try:
                keys.set_value("keyboard.switch_key", "right-command")
                raise AssertionError("custom key overwritten")
            except Failure:
                assert state["symbol"] == "Alt_R"
    print("PASS: right Command maps to non-modifier Hangul; fresh session restore and user opt-out")


def test_real_x11():
    if not all(shutil.which(x) for x in ("Xvfb", "xkbcomp", "xmodmap", "setxkbmap")):
        print("SKIP: real X11 map (Xvfb/xkb utilities unavailable)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        # Xvfb selects a free screen and writes its display number to a pipe.
        read_fd, write_fd = os.pipe()
        proc = subprocess.Popen(["Xvfb", "-displayfd", str(write_fd), "-screen", "0", "640x480x24",
                                 "-nolisten", "tcp"], pass_fds=(write_fd,), stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        os.close(write_fd)
        try:
            import select
            assert select.select([read_fd], [], [], 10)[0], "Xvfb startup"
            display = ":" + os.read(read_fd, 32).decode().strip()
            with patch.dict(os.environ, {"DISPLAY": display}), patch.object(keys, "rwin_available", return_value=True):
                keys.run(["setxkbmap", "-layout", "us", "-option", "korean:ralt_hangul"])
                code = keys.right_win()
                assert keys.keysyms(code)[0] == "Super_R" and keys.is_mod4(code)
                keys.map_right_command(True)
                assert keys.keysyms(code)[0] == "Hangul" and not keys.is_mod4(code)
                keys.map_right_command(False)
                assert keys.keysyms(code)[0] == "Super_R" and keys.is_mod4(code)
        finally:
            os.close(read_fd)
            proc.terminate()
            proc.wait(timeout=5)
    print("PASS: real X11 XKB mapping and modifier-map restoration")


def test_shortcut_repair():
    default = ROOT / "config/includes.chroot/etc/skel/.config/lxqt/globalkeyshortcuts.conf"
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp)
        dest = cfg / "globalkeyshortcuts.conf"
        marker = cfg / "input-migrated-6"
        marker.write_text("config\n")
        old_marker = cfg / "shortcuts-migrated-6"
        old_marker.write_text("\n")
        dest.write_text("[Meta%2BI.84]\nEnabled=false\nExec=kokage-control\n\n[Control%2BQ.99]\nEnabled=true\nExec=some-user-tool\n")
        with patch.object(migration, "SHORTCUTS", dest), patch.object(migration, "SKEL_SHORTCUTS", default), patch.object(migration, "MARKER", marker), patch.object(migration.subprocess, "run", return_value=SimpleNamespace(returncode=1)), patch.object(sys, "argv", ["input_migrate.py", "--shortcuts"]):
            assert migration.main() == 0
            first = dest.read_text()
            assert "[Alt%2BF4.86]" in first and "Exec=kokage-close" in first
            assert "[Meta%2BI.84]\nEnabled=false\nExec=kokage-control" in first
            assert "Exec=some-user-tool" in first
            assert not migration.migrate_shortcuts()
            assert first == dest.read_text()
            dest.write_text("[Control%2BF4.98]\nEnabled=true\nExec=kokage-close\n")
            migration.migrate_shortcuts()
            assert "[Alt%2BF4.86]" not in dest.read_text()
            dest.write_text("[Alt%2BF4.79]\nEnabled=true\nExec=user-close\n")
            migration.migrate_shortcuts()
            assert "Exec=user-close" in dest.read_text()
            assert "Exec=kokage-close" not in dest.read_text()
            with patch.object(migration.subprocess, "run", return_value=SimpleNamespace(returncode=0)):
                dest.write_text("[Other.1]\nExec=foo\n")
                assert not migration.migrate_shortcuts()
                assert "Alt%2BF4" not in dest.read_text()
    print("PASS: stale-marker repair, idempotence, preserve custom/disabled shortcuts, active-session protection")


if __name__ == "__main__":
    test_fnmode()
    test_mapping()
    test_real_x11()
    test_shortcut_repair()
