"""Session-owned PipeWire, logind backlight, XRandR and libinput adapters."""
import json
import os
import subprocess
from pathlib import Path
import re
import secrets
import time

from backend import Failure, atomic, number, require, run


def audio_state():
    devices = {"outputs": [], "inputs": []}
    defaults = {}
    for item in json.loads(run(["pw-dump"])):
        if item.get("type") == "PipeWire:Interface:Metadata":
            for prop in item.get("metadata", []):
                value = prop.get("value")
                if isinstance(value, dict) and prop.get("subject") == 0:
                    defaults[prop.get("key")] = value.get("name")
        props = (item.get("info") or {}).get("props", {})
        media = props.get("media.class")
        if media not in ("Audio/Sink", "Audio/Source"): continue
        group = "outputs" if media == "Audio/Sink" else "inputs"
        observed = run(["wpctl", "get-volume", str(item["id"])])
        match = re.search(r"Volume:\s*([\d.]+)", observed)
        require(match, "장치 음량을 읽지 못했습니다.", "FAILED")
        label = props.get("node.description") or ("오디오 출력" if group == "outputs" else "오디오 입력")
        label = re.sub(r"(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}", "Bluetooth", label, flags=re.I)
        devices[group].append(dict(id=item["id"], name=label, volume=round(float(match[1])*100),
                                   muted="[MUTED]" in observed, node=props.get("node.name")))
    for group, rows in devices.items():
        key = "default.audio." + ("sink" if group == "outputs" else "source")
        for row in rows: row["default"] = row.pop("node") == defaults.get(key)
    return devices


def audio(args, dry):
    state = audio_state()
    if args == ["status"]: return state
    op = args[0]
    require((op in ("set-volume","mute") and len(args)==3) or (op=="default" and len(args)==2))
    ident = number(args[1], 1, 0x7fffffff)
    def find(data):
        for row in data["outputs"] + data["inputs"]:
            if row["id"] == ident: return row
        raise Failure("오디오 장치가 연결되어 있지 않습니다.", "UNSUPPORTED")
    find(state)
    if op == "set-volume":
        field, expected = "volume", number(args[2], 0, 100)
        command = ["set-volume", str(ident), f"{expected}%"]
    elif op == "mute":
        require(args[2] in ("on","off"))
        field, expected = "muted", args[2] == "on"
        command = ["set-mute", str(ident), str(int(expected))]
    else:
        field, expected = "default", True
        command = ["set-default", str(ident)]
    if dry: return {"dry_run": True, "id": ident, field: expected}
    run(["wpctl", *command])
    for _ in range(4):
        current = audio_state()
        if find(current)[field] == expected: return current
        time.sleep(.12)
    raise Failure("오디오 서버에서 변경 결과를 확인하지 못했습니다.")


def backlight():
    entries = sorted(Path("/sys/class/backlight").glob("*"),
                     key=lambda p: ({"raw": 0, "platform": 1}.get((p/"type").read_text().strip(), 2), p.name))
    return next((p for p in entries if int((p/"max_brightness").read_text()) > 0), None)


def brightness(device):
    if device is None: return {}
    maximum = int((device/"max_brightness").read_text())
    current = int((device/"brightness").read_text())
    return dict(device=device.name, percent=round(100*current/maximum), writable=bool(os.getenv("XDG_SESSION_ID")))


def outputs():
    result = {}
    current = None
    for line in run(["xrandr","--query"]).splitlines():
        if not line.startswith(" "):
            match = re.match(r"^(\S+) connected(?:\s|$)", line)
            current = None
            if match:
                rotation = re.search(r"\d+x\d+[+-]\d+[+-]\d+\s+(normal|left|right|inverted)\b", line)
                current = {"name":match[1], "primary":" connected primary " in line, "modes":[], "current":{}}
                result[match[1]] = current
                direction = rotation[1] if rotation else "normal"
        elif current is not None:
            mode = re.match(r"^\s+(\d+)x(\d+)\s+(.*)$", line)
            if not mode: continue
            for rate in mode[3].split():
                if rate == "+" and current["modes"]:          # "165.00 +": preferred mark after a space
                    current["modes"][-1]["preferred"] = True
                    continue
                period = re.fullmatch(r"(\d+(?:\.\d+)?)([*+]*)",rate)
                if not period: continue
                item = dict(w=int(mode[1]), h=int(mode[2]), hz=float(period[1]), preferred="+" in period[2])
                current["modes"].append(item)
                if "*" in period[2]: current["current"] = dict(item, rotation=direction)
    return result


def set_mode(name, mode):
    run(["xrandr","--output",name,"--mode",f"{mode['w']}x{mode['h']}","--rate",str(mode["hz"]),"--rotate",mode["rotation"]])
    actual = outputs().get(name, {}).get("current", {})
    require(all(actual.get(k)==mode[k] for k in ("w","h","rotation")) and
            abs(actual.get("hz",0)-mode["hz"])<.11, "디스플레이 변경을 확인하지 못했습니다.", "FAILED")


def display(args, dry):
    device = backlight()
    if args == ["status"]: return {"brightness":brightness(device),"outputs":list(outputs().values())}
    if len(args)==2 and args[0]=="brightness":
        percent = number(args[1], 1, 100)
        require(device, "밝기 장치가 없습니다.", "UNSUPPORTED")
        maximum = int((device/"max_brightness").read_text())
        target = max(1,round(maximum*percent/100))
        if dry: return {"dry_run":True,"brightness":percent}
        run(["busctl","--system","call","org.freedesktop.login1","/org/freedesktop/login1/session/auto",
             "org.freedesktop.login1.Session","SetBrightness","ssu","backlight",device.name,str(target)])
        for _ in range(5):
            if int((device/"brightness").read_text())==target: return {"brightness":brightness(device)}
            time.sleep(.08)
        raise Failure("밝기 장치에서 변경을 확인하지 못했습니다.")
    pending = Path(os.environ["XDG_RUNTIME_DIR"])/"kokage-display-preview.json"
    # The mode the user kept, re-applied at login (X11 forgets xrandr changes).
    kept = Path(os.environ.get("XDG_CONFIG_HOME", Path.home()/".config"))/"kokage/display.json"
    if args == ["restore-session"]:
        saved = json.loads(kept.read_bytes()) if kept.exists() else {}
        applied = []
        for name, mode in saved.items():
            screen = outputs().get(name)
            if not screen or not screen["current"]: continue
            if any((m["w"],m["h"])==(mode["w"],mode["h"]) and abs(m["hz"]-mode["hz"])<.01 for m in screen["modes"]):
                now = screen["current"]
                if all(now.get(k)==mode.get(k) for k in ("w","h","rotation")) and abs(now["hz"]-mode["hz"])<.01: continue
                if dry: applied.append(name); continue
                try:
                    set_mode(name, mode); applied.append(name)
                except Failure: pass
        return {"restored":applied}
    if args[0] in ("confirm", "revert"):
        require(len(args) in (1,2) and (args[0]=="revert" or len(args)==1))
        if not pending.exists(): return {"pending":False}
        saved = json.loads(pending.read_bytes())
        if len(args)==2 and args[1]!=saved["token"]: return {"pending":True}
        if dry: return {"dry_run":True, "action":args[0]}
        if args[0]=="revert":
            now = outputs().get(saved["output"],{}).get("current",{})
            if all(now.get(k)==saved["preview"].get(k) for k in ("w","h","hz","rotation")):
                set_mode(saved["output"],saved["original"])
        else:
            data = json.loads(kept.read_bytes()) if kept.exists() else {}
            data[saved["output"]] = {k: saved["preview"][k] for k in ("w","h","hz","rotation")}
            atomic(kept, data)
        pending.unlink()
        return {"pending":False}
    require(args[0]=="set" and len(args) in (3,4))
    name = args[1]
    screen = outputs().get(name)
    require(screen and screen["current"], "활성 출력만 변경할 수 있습니다.", "UNSUPPORTED")
    rotation = args[3] if len(args)==4 else screen["current"]["rotation"]
    require(rotation in ("normal","left","right","inverted"))
    spec = re.fullmatch(r"(\d+)x(\d+)@(\d+(?:\.\d+)?)",args[2])
    require(spec)
    target = next((m for m in screen["modes"] if (m["w"],m["h"])==(int(spec[1]),int(spec[2]))
                   and abs(m["hz"]-float(spec[3]))<.01),None)
    require(target,"출력이 제공하지 않는 모드입니다.","UNSUPPORTED")
    target = dict(target,rotation=rotation)
    require(not pending.exists(),"먼저 이전 화면 변경을 확인하거나 복원하세요.","BUSY")
    if dry: return {"dry_run":True,"mode":target}
    token = secrets.token_hex(12)
    atomic(pending, {"output":name,"original":screen["current"],"token":token,"preview":target})
    try:
        env = ["--setenv="+k+"="+os.environ[k] for k in ("DISPLAY","XAUTHORITY") if k in os.environ]
        run(["systemd-run","--user","--collect","--on-active=15s","--timer-property=AccuracySec=100ms",
             *env,"/usr/bin/kokage-display","revert",token])
        set_mode(name,target)
    except (Failure,OSError,subprocess.TimeoutExpired):
        try: set_mode(name,screen["current"])
        finally: pending.unlink(missing_ok=True)
        raise
    return {"pending":True,"confirm_seconds":15}


PROPERTIES = {"pointer.speed":"libinput Accel Speed", "pointer.left_handed":"libinput Left Handed Enabled",
              "touchpad.tap":"libinput Tapping Enabled", "touchpad.natural_scroll":"libinput Natural Scrolling Enabled"}


def xdevices():
    devices = []
    for ident in re.findall(r"id=(\d+)\s+\[slave\s+pointer",run(["xinput","--list","--short"])):
        props = {}
        for line in run(["xinput","list-props",ident]).splitlines():
            prop = re.match(r"^\s*(.+?) \(\d+\):\s*(-?[\d.]+)\s*$",line)
            if prop: props[prop[1]] = float(prop[2])
        if props: devices.append((ident,props))
    return devices


def inputs(args, dry):
    import keyboard_settings
    if args == ["keyboard-restore"]:
        return keyboard_settings.restore(dry)
    if len(args) == 2 and args[0] == "set" and "=" in args[1]:
        key, value = args[1].split("=", 1)
        if key in ("keyboard.fnmode", "keyboard.switch_key"):
            return keyboard_settings.set_value(key, value, dry)
    repeat = re.search(r"auto repeat delay:\s*(\d+)\s+repeat rate:\s*(\d+)",run(["xset","q"]))
    require(repeat,"키보드 반복 상태를 읽지 못했습니다.","UNSUPPORTED")
    devices = xdevices()
    def targets(key):
        prop = PROPERTIES[key]
        return [(dev, props[prop]) for dev,props in devices if prop in props and
                (not key.startswith("touchpad") or PROPERTIES["touchpad.tap"] in props)]
    def first(key):
        values = targets(key)
        return values[0][1] if values else None
    config = Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))/"kokage/input.json"
    if args == ["status"]:
        return {"keyboard":{"delay":int(repeat[1]),"rate":int(repeat[2])},
                "pointer":{"speed":first("pointer.speed"),"left_handed":bool(first("pointer.left_handed"))},
                "keyboard_preferences":keyboard_settings.status(),
                "touchpad":{"present":bool(targets("touchpad.tap")),"tap":bool(first("touchpad.tap")),
                            "natural_scroll":bool(first("touchpad.natural_scroll"))}}
    saved = json.loads(config.read_bytes()) if config.exists() else {}
    if args == ["restore-session"]:
        for key,value in saved.items():
            try: inputs(["set",f"{key}={value}"],dry)
            except Failure as error:
                if error.code != "UNSUPPORTED": raise
        return {"restored":True}
    require(len(args)==2 and args[0]=="set" and "=" in args[1])
    key,value = args[1].split("=",1)
    changed = []
    commands = []
    if key=="keyboard.delay":
        wanted = number(value,150,1000)
        commands.append((["xset","r","rate",str(wanted),repeat[2]], ["xset","r","rate",repeat[1],repeat[2]]))
    else:
        require(key in PROPERTIES)
        if key=="pointer.speed": wanted = number(value,-1,1,True)
        else:
            require(value in ("true","false"))
            wanted = int(value=="true")
        applicable = targets(key)
        require(applicable,"이 기능을 제공하는 입력 장치가 없습니다.","UNSUPPORTED")
        for dev, old in applicable:
            prefix = ["xinput","set-prop",dev,PROPERTIES[key]]
            commands.append((prefix+[str(wanted)], prefix+[str(old if key=="pointer.speed" else int(old))]))
    if dry: return {"dry_run":True,"setting":key,"value":wanted}
    try:
        for apply,undo in commands:
            run(apply)
            changed.append(undo)
        if key=="keyboard.delay":
            require(re.search(r"auto repeat delay:\s*"+str(wanted)+r"\b",run(["xset","q"])), "키 반복 확인 실패","FAILED")
        else:
            checked=dict(xdevices())
            require(all(abs(checked.get(dev,{}).get(PROPERTIES[key],9)-wanted)<.0001 for dev,_ in applicable),
                    "입력 장치에서 설정을 확인하지 못했습니다.","FAILED")
        if saved.get(key)!=value: atomic(config,dict(saved,**{key:value}))
    except (Failure,OSError,subprocess.TimeoutExpired):
        for undo in reversed(changed): run(undo)
        raise
    return {"setting":key,"value":wanted}
