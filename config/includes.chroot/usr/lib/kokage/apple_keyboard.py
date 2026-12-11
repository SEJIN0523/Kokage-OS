"""Fixed-path Apple keyboard fnmode controller; usable without a running desktop."""
import os
import re
import tempfile
from pathlib import Path

FNMODE = Path("/sys/module/hid_apple/parameters/fnmode")
SWAP = Path("/sys/module/hid_apple/parameters/swap_opt_cmd")
VENDOR = Path("/sys/class/dmi/id/sys_vendor")
PRODUCT = Path("/sys/class/dmi/id/product_name")
CONF = Path("/etc/modprobe.d/90-kokage-apple-fnmode.conf")
MODES = ("1", "2", "3")


def read(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def supported():
    return read(VENDOR).startswith("Apple") and read(PRODUCT).startswith("MacBook") and FNMODE.is_file()


def saved_mode(conf=CONF):
    match = re.fullmatch(r"options hid_apple fnmode=([123])", read(conf))
    return match[1] if match else ""


def set_mode(path, conf, mode):
    """Persist only validated mode; restore live state on a failed configuration write."""
    if mode not in MODES:
        raise ValueError("unsupported fnmode")
    original = read(path)
    if not original.isdigit():
        raise ValueError("missing fnmode")
    temp = None
    try:
        path.write_text(mode + "\n")
        if read(path) != mode:
            raise OSError("fnmode readback failed")
        with tempfile.NamedTemporaryFile("w", dir=conf.parent, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(f"options hid_apple fnmode={mode}\n")
        os.chmod(temp, 0o644)
        os.replace(temp, conf)
    except (OSError, ValueError):
        path.write_text(original + "\n")
        raise
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def restore(path=FNMODE, conf=CONF):
    mode = saved_mode(conf)
    if mode and path.is_file():
        path.write_text(mode + "\n")
        if read(path) != mode:
            raise OSError("fnmode restore failed")
