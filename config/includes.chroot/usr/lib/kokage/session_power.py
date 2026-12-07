"""Edit only user-selected power-manager keys. Keep lock deadlines and PAM intact."""
import os
from pathlib import Path
import re
import tempfile

from backend import Failure, require, run

LID = {"suspend":4, "lock":-2, "nothing":-1}
BUTTON = {"ask":6, "suspend":4, "poweroff":3}
OFF = "kokageScreenOffSeconds"
SUSPEND = "kokageSuspendSeconds"


def config_path():
    return Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))/"lxqt/lxqt-powermanagement.conf"


def options(text):
    group = ""
    result = {}
    for line in text.splitlines():
        if line.strip().startswith("["): group = line.strip()
        elif group == "[General]" and "=" in line:
            key,value = line.split("=",1)
            result[key.strip()] = value.strip()
    return result


def on_ac():
    supplies = Path("/sys/class/power_supply")
    for path in supplies.glob("*/online"):
        if path.read_text().strip() == "1": return True
    return not any(p.read_text().strip()=="Discharging" for p in supplies.glob("*/status"))


def status():
    settings = {}
    for path in (Path("/etc/xdg/lxqt/lxqt-powermanagement.conf"), config_path()):
        if path.exists(): settings.update(options(path.read_text()))
    lid_key = "lidClosedAcAction" if on_ac() else "lidClosedAction"
    hibernate = run(["busctl","--system","call","org.freedesktop.login1","/org/freedesktop/login1",
                     "org.freedesktop.login1.Manager","CanHibernate"])
    return {"idle_off_s":int(settings.get(OFF,0)), "idle_suspend_s":int(settings.get(SUSPEND,0)),
            "lid":next((k for k,v in LID.items() if str(v)==settings.get(lid_key,"-1")),"custom"),
            "power_button":next((k for k,v in BUTTON.items() if str(v)==settings.get("powerKeyAction","3")),"custom"),
            "hibernate":"supported" if hibernate in ('s "yes"','s "challenge"') else "unsupported"}


def update(original, keys):
    lines = original.splitlines(keepends=True)
    start = next((i for i,line in enumerate(lines) if line.strip()=="[General]"),None)
    if start is None:
        if lines and not lines[-1].endswith("\n"): lines[-1] += "\n"
        start = len(lines)
        lines.append("[General]\n")
    end = next((i for i in range(start+1,len(lines)) if lines[i].startswith("[")), len(lines))
    keep = [line for line in lines[start+1:end] if line.partition("=")[0].strip() not in keys]
    return "".join(lines[:start+1]+[f"{k}={v}\n" for k,v in keys.items()]+keep+lines[end:])


def commit(path, before, after):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        temp = Path(stream.name)
        stream.write(after)
    try:
        require((path.read_bytes() if path.exists() else None)==before,"다른 프로그램이 설정을 바꿨습니다.","BUSY")
        os.replace(temp,path)
    finally: temp.unlink(missing_ok=True)


def power(args, dry):
    if args==["status"]: return status()
    require(len(args)==2 and args[0]=="set" and "=" in args[1])
    key,value = args[1].split("=",1)
    if key in ("idle_off_s","idle_suspend_s"):
        require("+kokage" in run(["dpkg-query","-W","-f=${Version}","lxqt-powermanagement"]),
                "현재 전원 관리자에서 독립 유휴 타이머를 지원하지 않습니다.","UNSUPPORTED")
        choices = (0,60,120,300,600,900,1800) if key=="idle_off_s" else (0,300,600,900,1800,3600)
        require(value in {str(n) for n in choices})
        if key=="idle_suspend_s" and int(value):
            capability = run(["busctl","--system","call","org.freedesktop.login1","/org/freedesktop/login1",
                              "org.freedesktop.login1.Manager","CanSuspend"])
            require(capability == 's "yes"', "현재 세션에서 자동 절전을 사용할 수 없습니다.","UNSUPPORTED")
        keys = {OFF if key=="idle_off_s" else SUSPEND:value}
        expected = int(value)
    elif key=="lid":
        require(value in LID)
        require(any(Path("/proc/acpi/button/lid").glob("*/state")), "덮개 센서가 없습니다.","UNSUPPORTED")
        keys = {"lidClosedAcAction":LID[value], "lidClosedAction":LID[value]}
        expected = value
    else:
        require(key=="power_button" and value in BUTTON)
        keys = {"powerKeyAction":BUTTON[value]}
        expected = value
    if dry: return {"dry_run":True,"key":key,"value":expected}
    path = config_path()
    before = path.read_bytes() if path.exists() else None
    after = update((before or b"").decode(),keys).encode()
    commit(path,before,after)
    try:
        observed = status()
        require(observed[key]==expected,"변경된 전원 설정을 확인하지 못했습니다.","FAILED")
    except (Failure,OSError,ValueError):
        if before is not None: commit(path,after,before)
        elif path.read_bytes()==after: path.unlink()
        raise
    return observed
