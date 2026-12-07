"""Common command boundary for the nonresident Control Center backends."""
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

class Failure(Exception):
    def __init__(self, message, code="FAILED"):
        super().__init__(message)
        self.code = code

def require(ok, message="지원하지 않는 설정값입니다.", code="DENIED"):
    if not ok:
        raise Failure(message, code)

def number(value, low, high, decimal=False):
    require(re.fullmatch(r"-?\d+(?:\.\d+)?" if decimal else r"\d+", value))
    result = float(value) if decimal else int(value)
    require(low <= result <= high)
    return result

def run(argv, timeout=6):
    result = subprocess.run(argv, text=True, capture_output=True, timeout=timeout,
                            env=dict(os.environ, LC_ALL="C", PATH="/usr/bin:/bin:/usr/sbin:/sbin"))
    if result.returncode:
        message = result.stderr.lower()
        if any(word in message for word in ("access denied", "permission denied", "not authorized")):
            raise Failure("현재 세션에 이 설정을 바꿀 권한이 없습니다.", "PERMISSION")
        if result.returncode in (126, 127) or "cancelled" in message:
            raise Failure("작업이 취소되었거나 실행할 수 없습니다.", "DENIED")
        raise Failure(f"{Path(argv[0]).name} 작업에 실패했습니다.")
    return result.stdout.strip()

def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf8") as stream:
        temp = Path(stream.name)
        json.dump(value, stream)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def commit(path, before, after):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        temp = Path(stream.name)
        stream.write(after)
    try:
        require((path.read_bytes() if path.exists() else None)==before,"다른 프로그램이 설정을 바꿨습니다.","BUSY")
        os.replace(temp,path)
    finally: temp.unlink(missing_ok=True)


def main():
    from session_devices import audio, display, inputs
    from session_power import power
    from desktop_services import apps, network, bluetooth, updates
    from session_taskbar import taskbar
    commands = dict(display=display, audio=audio, input=inputs, power=power, network=network,
                    bluetooth=bluetooth, updates=updates, taskbar=taskbar)
    commands["default-apps"] = apps
    name, *args = sys.argv[1:]
    dry = "--dry-run" in args
    if dry: args.remove("--dry-run")
    args = args or ["status"]
    try:
        require(name in commands)
        if args != ["status"]:
            require(os.geteuid() != 0, "데스크톱 사용자 계정에서 실행하세요.", "PERMISSION")
        if args == ["status"] or dry:
            result = commands[name](args, dry)
        else:
            runtime = Path(os.environ["XDG_RUNTIME_DIR"])
            require(runtime.stat().st_uid == os.getuid(), "사용자 세션을 확인할 수 없습니다.", "PERMISSION")
            with (runtime / ("kokage-" + name + ".lock")).open("a") as lock:
                # The scheduled display recovery must survive overlapping user actions.
                rollback = name == "display" and args[0] == "revert" and len(args) == 2
                fcntl.flock(lock, fcntl.LOCK_EX if rollback else fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = commands[name](args, dry)
        print(json.dumps(result, ensure_ascii=False))
    except (Failure, OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired) as error:
        code = getattr(error, "code", "FAILED")
        if isinstance(error, FileNotFoundError): code = "UNSUPPORTED"
        if isinstance(error, BlockingIOError): code = "BUSY"
        if isinstance(error, PermissionError): code = "PERMISSION"
        message = str(error) if isinstance(error, Failure) else "현재 세션에서 작업을 완료하지 못했습니다."
        print(json.dumps({"error": message, "code": code}, ensure_ascii=False))
        sys.exit(1)

if __name__ == "__main__":
    # Imports in command modules share this module's exception type.
    sys.modules["backend"] = sys.modules[__name__]
    main()
