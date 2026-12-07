"""Adapters to NetworkManager, BlueZ, freedesktop associations and signed Debian APT."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
import re
import time

from backend import Failure, commit, require, run


def nm(*args):
    return run(["nmcli","--wait","18","--colors","no",*args],timeout=22)


def network(args,dry):
    if args==["status"]:
        rows = []
        for line in nm("-t","--escape","yes","-f","ACTIVE,SIGNAL,SECURITY,SSID","dev","wifi","list","--rescan","no").splitlines():
            parts = re.split(r"(?<!\\):",line,3)
            if len(parts)!=4 or not parts[3]: continue
            active,signal,security,ssid = parts
            rows.append({"ssid":re.sub(r"\\(.)",r"\1",ssid),"active":active=="yes","signal":int(signal),"secure":bool(security.strip("-"))})
        return {"wifi":{"enabled":nm("radio","wifi")=="enabled","hardware_blocked":nm("-g","WIFI-HW","general")=="disabled","networks":rows},
                "wired":[{"state":line.partition(":")[2]} for line in nm("-t","-f","TYPE,STATE","device").splitlines() if line.startswith("ethernet:")]}
    require(len(args)==2 and args[0] in ("radio","connect"))
    if args[0]=="radio":
        require(args[1] in ("on","off"))
        if not dry:
            nm("radio","wifi",args[1])
            require((nm("radio","wifi")=="enabled")==(args[1]=="on"),"무선 상태 확인 실패","FAILED")
    else:
        require(0<len(args[1].encode())<=32 and args[1].isprintable() and not args[1].startswith("-"))
        if not dry:
            nm("dev","wifi","connect",args[1])
            require(any(r["ssid"]==args[1] and r["active"] for r in network(["status"],False)["wifi"]["networks"]),
                    "연결 결과를 확인하지 못했습니다.","FAILED")
    return {"dry_run":dry,"action":args[0]}


def bluetooth(args,dry):
    if not any(Path("/sys/class/bluetooth").glob("hci[0-9]*")):
        require(args == ["status"], "Bluetooth 어댑터가 없습니다.", "UNSUPPORTED")
        return {"present": False, "powered": False, "devices": []}
    data = json.loads(run(["busctl","--system","--json=short","call","org.bluez","/",
                          "org.freedesktop.DBus.ObjectManager","GetManagedObjects"]))["data"][0]
    adapters = []
    devices = []
    targets = {}
    for path,interfaces in data.items():
        if "org.bluez.Adapter1" in interfaces: adapters.append((path,interfaces["org.bluez.Adapter1"]["Powered"]["data"]))
        if "org.bluez.Device1" in interfaces:
            props = {k:v["data"] for k,v in interfaces["org.bluez.Device1"].items()}
            ident = hashlib.sha256(path.encode()).hexdigest()[:16]
            targets[ident] = path
            name = re.sub(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}","Bluetooth 장치",props.get("Alias","Bluetooth 장치"))
            devices.append({"id":ident,"name":name,"paired":props.get("Paired",False),"connected":props.get("Connected",False),"kind":props.get("Icon","bluetooth")})
    if args==["status"]: return {"present":bool(adapters),"powered":any(on for _,on in adapters),"devices":devices}
    require(len(args)==2)
    require(adapters,"Bluetooth 어댑터가 없습니다.","UNSUPPORTED")
    if args[0]=="power":
        require(args[1] in ("on","off") and len(adapters)==1)
        command = ["set-property","org.bluez",adapters[0][0],"org.bluez.Adapter1","Powered","b",str(args[1]=="on").lower()]
    else:
        require(args[0] in ("connect","disconnect") and args[1] in targets)
        require(any(d["id"]==args[1] and d["paired"] for d in devices),"먼저 Bluetooth 관리자에서 페어링하세요.","DENIED")
        command = ["call","org.bluez",targets[args[1]],"org.bluez.Device1",args[0].title()]
    if dry:return {"dry_run":True}
    run(["busctl","--system",*command],timeout=25)
    state = bluetooth(["status"],False)
    ok = state["powered"]==(args[1]=="on") if args[0]=="power" else any(
        d["id"]==args[1] and d["connected"]==(args[0]=="connect") for d in state["devices"])
    require(ok,"Bluetooth 상태를 확인하지 못했습니다.","FAILED")
    return state


ROLES = {"web":("x-scheme-handler/http","x-scheme-handler/https"),"mail":("x-scheme-handler/mailto",),
         "files":("inode/directory",),"text":("text/plain",),"image":("image/png",),"pdf":("application/pdf",),"video":("video/mp4",)}


def apps(args,dry):
    # LXQt supplies qtxdg-mat even on the minimal image.
    def read(mime):
        return run(["qtxdg-mat", "defapp", mime])

    if args == ["status"]:
        return {role: read(types[0]) for role, types in ROLES.items()}
    require(len(args) == 3 and args[0] == "set" and args[1] in ROLES)
    role, ident = args[1:]
    require(re.fullmatch(r"[A-Za-z0-9_][\w.+-]*\.desktop", ident))
    from gi.repository import Gio, GLib
    try:
        app = Gio.DesktopAppInfo.new(ident)
    except TypeError:
        app = None
    require(app is not None, "설치된 앱을 선택하세요.", "UNSUPPORTED")
    if dry:
        return {"dry_run": True, "role": role, "desktop_id": ident}

    # libqtxdg uses the desktop-specific XDG defaults. Write all MIME types
    # for this role in one transaction, preserving unrelated keys and comments.
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "LXQt").split(":")[0].lower()
    require(re.fullmatch(r"[a-z0-9_-]+", desktop))
    directory = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = (directory / (desktop + "-mimeapps.list")).resolve()
    before = path.read_bytes() if path.exists() else None
    prefs = GLib.KeyFile.new()
    if before:
        try:
            prefs.load_from_data(before.decode(), len(before),
                                 GLib.KeyFileFlags.KEEP_COMMENTS | GLib.KeyFileFlags.KEEP_TRANSLATIONS)
        except GLib.Error as error:
            raise Failure("기존 기본 앱 설정 파일을 읽을 수 없습니다.") from error
    for mime in ROLES[role]:
        prefs.set_string("Default Applications", mime, ident)
    after = prefs.to_data()[0].encode()
    commit(path, before, after)
    try:
        for mime in ROLES[role]:
            require(read(mime) == ident, "기본 앱 변경을 확인하지 못했습니다.", "FAILED")
    except (Failure, OSError, subprocess.TimeoutExpired):
        if before is not None:
            commit(path, after, before)
        elif path.read_bytes() == after:
            path.unlink()
        raise
    return {role:ident}


def updates(args,dry):
    if args==["refresh"]:
        if dry:return {"dry_run":True,"action":"refresh"}
        run(["pkexec","/usr/bin/apt-get","-o","APT::Update::Error-Mode=any","update"],timeout=105)
    else: require(args==["status"])
    lists = Path("/var/lib/apt/lists")
    stamps = [f.stat().st_ctime for f in lists.glob("*_InRelease")]
    available = [line for line in run(["apt","list","--upgradable"],timeout=10).splitlines() if "[upgradable from:" in line]
    return {"upgradable":len(available),"security":sum("security" in row.partition(" ")[0] for row in available),
            "lists_age_s":int(time.time()-max(stamps)) if stamps else None,"dpkg_interrupted":bool(run(["dpkg","--audit"]))}
