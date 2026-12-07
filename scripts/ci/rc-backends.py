"""Round-trip actual session settings only on the disposable RC review VM."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

def call(tool,*args,fail=None):
    result=subprocess.run(["kokage-"+tool,*map(str,args)],capture_output=True,text=True,timeout=25)
    data=json.loads(result.stdout)
    if fail:
        assert result.returncode and data["code"] in fail,(tool,args,data)
    else:
        assert result.returncode==0,(tool,args,data)
    return data

def audio_from_window(ident, original):
    env=dict(os.environ,LD_LIBRARY_PATH="/opt/kokage-review/tools")
    def xdo(*args):
        return subprocess.check_output(["/opt/kokage-review/tools/xdotool",*args],env=env,text=True,timeout=8)
    window=subprocess.Popen(["kokage-control","--page","audio"])
    try:
        wid=xdo("search","--sync","--onlyvisible","--pid",str(window.pid)).splitlines()[0]
        xdo("windowactivate","--sync",wid)
        time.sleep(1.5)
        # F6 is the application's own shortcut between navigation and page controls.
        xdo("key","F6")
        for _ in range(35):
            xdo("key","Right")
            time.sleep(.55)
            live=call("audio","status")["outputs"]
            if any(d["id"]==ident and d["volume"]!=original for d in live):
                print("RC_AUDIO_GUI_WRITE",flush=True)
                return
            xdo("key","Tab")
        raise AssertionError("No volume change through the real Control Center slider")
    finally:
        window.terminate()
        window.wait(timeout=5)


def check_audio():
    audio=call("audio","status")["outputs"]
    assert audio
    row=next((d for d in audio if d["default"]),audio[0])
    ident=row["id"]
    def output():
        return next(d for d in call("audio","status")["outputs"] if d["id"]==ident)
    new=27 if row["volume"]!=27 else 41
    try:
        call("audio","set-volume",ident,new,"--dry-run")
        assert output()["volume"]==row["volume"]
        call("audio","set-volume",ident,new)
        call("audio","mute",ident,"off" if row["muted"] else "on")
        assert output()["volume"]==new and output()["muted"]!=row["muted"]
        call("audio","set-volume",ident,101,fail={"DENIED"})
        audio_from_window(ident,new)
    finally:
        call("audio","set-volume",ident,min(row["volume"],100))
        call("audio","mute",ident,"on" if row["muted"] else "off")
    print("RC_AUDIO_ROUNDTRIP",flush=True)


def check_input():
    input_state=call("input","status")
    delay=input_state["keyboard"]["delay"]
    try:
        new=501 if delay!=501 else 601
        call("input","set",f"keyboard.delay={new}")
        assert call("input","status")["keyboard"]["delay"]==new
        call("input","set","pointer.speed=nan",fail={"DENIED"})
        if not input_state["touchpad"]["present"]:
            call("input","set","touchpad.tap=true",fail={"UNSUPPORTED"})
    finally: call("input","set",f"keyboard.delay={delay}")
    print("RC_INPUT_ROUNDTRIP",flush=True)


def check_capture_guard():
    print("RC_CAPTURE_GUARD_BEGIN",flush=True)
    env=dict(os.environ,QT_QPA_PLATFORM="offscreen")
    with tempfile.TemporaryDirectory() as capture:
        guarded=subprocess.run(["kokage-control","--capture",capture,"--sandbox-check"],
                               capture_output=True,text=True,timeout=12,env=env)
        assert guarded.returncode==0 and "system actions refused" in guarded.stderr,guarded.stderr[-200:]
    print("RC_CAPTURE_GUARD_PASS",flush=True)


def check_power():
    state=call("power","status")
    for key,value in (("idle_off_s",120),("idle_suspend_s",1800),("power_button","ask")):
        try:
            call("power","set",f"{key}={value}")
            assert call("power","status")[key]==value
            call("power","set",f"{key}=bogus",fail={"DENIED"})
        finally: call("power","set",f"{key}={state[key]}")
    print("RC_POWER_ROUNDTRIP",flush=True)


def check_display():
    state=call("display","status")
    if not state["brightness"]:
        call("display","brightness","48",fail={"UNSUPPORTED"})
    screen=next(v for v in state["outputs"] if v["current"])
    original=screen["current"]
    name=screen["name"]
    target=next(m for m in screen["modes"] if 800<=m["w"]<original["w"] and 600<=m["h"]<original["h"])
    call("display","set",name,f"{target['w']}x{target['h']}@{target['hz']}")
    def current():
        return next(v["current"] for v in call("display","status")["outputs"] if v["name"]==name)
    assert current()["w"]==target["w"]
    deadline=time.monotonic()+22
    while current()!=original and time.monotonic()<deadline: time.sleep(.5)
    assert current()==original,"real XRandR automatic recovery failed"
    print("RC_DISPLAY_AUTOREVERT",flush=True)


def check_desktop_services():
    assert call("network","status")["wired"]
    wifi=call("network","status")["wifi"]
    assert isinstance(wifi["enabled"],bool) and isinstance(wifi["networks"],list)
    bluetooth = call("bluetooth","status")
    if not bluetooth["present"]:
        assert not bluetooth["powered"] and not bluetooth["devices"]
        call("bluetooth","power","on",fail={"UNSUPPORTED"})
    apps=call("default-apps","status")
    assert apps["web"]=="firefox-esr.desktop",apps["web"]
    call("default-apps","set","text","nonexistent-kokage-ci.desktop",fail={"UNSUPPORTED"})
    assert call("default-apps","status")==apps
    # These two installed desktop entries both declare text/plain. Keep the
    # preference reversible in the disposable live user's actual XDG session.
    original = apps["text"]
    assert original and Path("/usr/share/applications", original).is_file(), original
    alternate = "org.kde.kwrite.desktop" if original == "kokage-notes.desktop" else "kokage-notes.desktop"
    try:
        call("default-apps","set","text",alternate)
        assert call("default-apps","status")["text"] == alternate
    finally:
        call("default-apps","set","text",original)
    assert call("default-apps","status")==apps
    assert call("updates","status")["dpkg_interrupted"] is False


def check():
    assert Path("/run/live/medium/kokage-review/rc-review").is_file()
    failed = []
    for case in (check_audio, check_input, check_power, check_display, check_desktop_services, check_capture_guard):
        try:
            case()
        except Exception as error:
            print("RC_FAILED", case.__name__, repr(error), flush=True)
            failed.append(case.__name__)
    if failed:
        raise SystemExit("RC backend failures: " + ", ".join(failed))
    print("RC_BACKENDS_PASS",flush=True)

if __name__=="__main__": check()
