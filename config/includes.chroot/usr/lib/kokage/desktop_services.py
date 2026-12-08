"""Adapters to NetworkManager, BlueZ, freedesktop associations and signed Debian APT."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
import re
import sys
import tempfile
import time

from backend import Failure, commit, require, run


def nm(*args):
    return run(["nmcli","--wait","18","--colors","no",*args],timeout=22)


def unescape(value):
    return re.sub(r"\\(.)",r"\1",value)


def saved_wifi():
    """Saved Wi-Fi connection names (normally the SSID). No secrets are read."""
    rows = nm("-t","--escape","yes","-f","NAME,TYPE","connection","show").splitlines()
    return {unescape(re.split(r"(?<!\\):",line,1)[0]) for line in rows if line.endswith(":802-11-wireless")}


def wifi_rows(rescan="no"):
    rows, seen = [], set()
    saved = saved_wifi()
    for line in nm("-t","--escape","yes","-f","ACTIVE,SIGNAL,SECURITY,SSID","dev","wifi","list","--rescan",rescan).splitlines():
        parts = re.split(r"(?<!\\):",line,3)
        if len(parts)!=4 or not parts[3]: continue
        active,signal,security,ssid = parts
        ssid = unescape(ssid)
        if ssid in seen: continue          # one row per network name (strongest first in nmcli order)
        seen.add(ssid)
        rows.append({"ssid":ssid,"active":active=="yes","signal":int(signal),"secure":bool(security.strip("-")),
                     "saved":ssid in saved})
    return rows


def valid_ssid(ssid):
    return 0<len(ssid.encode())<=32 and ssid.isprintable() and not ssid.startswith("-")


def network(args,dry):
    """Wi-Fi list, scan, connect (password from stdin, never on the command line), disconnect, forget."""
    if args in (["status"],["scan"]):
        rows = wifi_rows("yes" if args==["scan"] else "no")
        return {"wifi":{"enabled":nm("radio","wifi")=="enabled","hardware_blocked":nm("-g","WIFI-HW","general")=="disabled","networks":rows},
                "wired":[{"state":line.partition(":")[2]} for line in nm("-t","-f","TYPE,STATE","device").splitlines() if line.startswith("ethernet:")]}
    password_stdin = "--password-stdin" in args
    args = [a for a in args if a!="--password-stdin"]
    require(len(args) in (1,2) and args[0] in ("radio","connect","disconnect","forget"))
    if args[0]=="radio":
        require(len(args)==2 and args[1] in ("on","off"))
        if not dry:
            nm("radio","wifi",args[1])
            require((nm("radio","wifi")=="enabled")==(args[1]=="on"),"무선 상태 확인 실패","FAILED")
    elif args[0]=="disconnect":
        require(len(args)==1)
        devices = [l.split(":")[0] for l in nm("-t","-f","DEVICE,TYPE,STATE","device").splitlines()
                   if l.split(":")[1:2]==["wifi"] and l.endswith(":connected")]
        if not dry:
            for device in devices: nm("device","disconnect",device)
    elif args[0]=="forget":
        require(len(args)==2 and valid_ssid(args[1]))
        require(args[1] in saved_wifi(),"저장된 네트워크가 아닙니다.","UNSUPPORTED")
        if not dry: nm("connection","delete","id",args[1])
    else:
        require(len(args)==2 and valid_ssid(args[1]))
        password = sys.stdin.readline().rstrip("\n") if password_stdin else ""
        require(not password or 8<=len(password)<=63 or (len(password)==64 and re.fullmatch(r"[0-9A-Fa-f]{64}",password)),
                "Wi-Fi 암호는 8~63자입니다.","DENIED")
        if not dry:
            was_saved = args[1] in saved_wifi()
            try:
                connect_wifi(args[1], password)
            except Failure:
                # A wrong password must not leave a saved profile with that password behind:
                # the list would then show the network as saved and reconnect without asking.
                if not was_saved and args[1] in saved_wifi():
                    try:
                        nm("connection","delete","id",args[1])
                    except Failure:
                        pass
                raise
    return {"dry_run":dry,"action":args[0]}


def connect_wifi(ssid, password):
    if password:
        # nmcli reads the secret from a private file; it never appears in a process list.
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        fd, name = tempfile.mkstemp(prefix="kokage-wifi-",dir=runtime)
        try:
            with os.fdopen(fd,"w") as stream:
                stream.write("802-11-wireless-security.psk:"+password+"\n")
            try:
                nm("--passwd-file",name,"dev","wifi","connect",ssid)
            except Failure as error:
                # Older nmcli may create the profile but ask for the secret only on activation.
                try:
                    require(ssid in saved_wifi())
                    nm("--passwd-file",name,"connection","up","id",ssid)
                except Failure:
                    raise Failure("연결하지 못했습니다. 암호를 확인하세요.",error.code)
        finally:
            Path(name).unlink(missing_ok=True)
    else:
        try:
            nm("dev","wifi","connect",ssid)
        except Failure as error:
            raise Failure("이 네트워크는 암호가 필요합니다." if ssid not in saved_wifi() else "연결하지 못했습니다.",
                          "DENIED" if ssid not in saved_wifi() else error.code)
    require(any(r["ssid"]==ssid and r["active"] for r in wifi_rows()),
            "연결 결과를 확인하지 못했습니다.","FAILED")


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
