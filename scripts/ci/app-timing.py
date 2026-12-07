"""CI only: time launch to a new EWMH managed window, then request normal close."""
import ctypes as c
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

x = c.CDLL('libX11.so.6')
ptr = c.c_void_p
ulong = c.c_ulong
x.XOpenDisplay.argtypes = [c.c_char_p]
x.XOpenDisplay.restype = ptr
x.XDefaultRootWindow.argtypes = [ptr]
x.XDefaultRootWindow.restype = ulong
x.XInternAtom.argtypes = [ptr, c.c_char_p, c.c_int]
x.XInternAtom.restype = ulong
x.XGetWindowProperty.argtypes = [ptr, ulong, ulong, c.c_long, c.c_long, c.c_int, ulong,
                                c.POINTER(ulong), c.POINTER(c.c_int), c.POINTER(ulong),
                                c.POINTER(ulong), c.POINTER(ptr)]
x.XFree.argtypes = [ptr]
x.XFlush.argtypes = [ptr]
x.XSendEvent.argtypes = [ptr, ulong, c.c_int, c.c_long, ptr]
x.XCloseDisplay.argtypes = [ptr]
display = x.XOpenDisplay(None)
if not display:
    raise SystemExit('No X display')
root = x.XDefaultRootWindow(display)


def atom(name):
    return x.XInternAtom(display, name.encode(), 0)


def windows():
    kind, fmt, count, remaining, data = ulong(), c.c_int(), ulong(), ulong(), ptr()
    status = x.XGetWindowProperty(display, root, atom('_NET_CLIENT_LIST'), 0, 65536, 0, 0,
                                 c.byref(kind), c.byref(fmt), c.byref(count), c.byref(remaining), c.byref(data))
    try:
        if status != 0 or not data or fmt.value != 32:
            return set()
        return set(c.cast(data, c.POINTER(ulong))[:count.value])
    finally:
        if data:
            x.XFree(data)


if len(sys.argv)==2 and sys.argv[1]=='--list-windows':
    print(json.dumps(sorted(windows())))
    x.XCloseDisplay(display)
    raise SystemExit(0)
if len(sys.argv)==3 and sys.argv[1]=='--wait-window':
    # Reuse this existing X11 observer for app smoke readiness, rather than
    # treating a process which has not created a window as a working GUI.
    ready=False
    try:
        deadline=time.monotonic()+8
        while time.monotonic()<deadline and not ready:
            for window in windows():
                kind,fmt,count,remaining,data=ulong(),c.c_int(),ulong(),ulong(),ptr()
                x.XGetWindowProperty(display,window,atom('_NET_WM_PID'),0,1,0,0,
                    c.byref(kind),c.byref(fmt),c.byref(count),c.byref(remaining),c.byref(data))
                try:
                    if data and fmt.value==32 and count.value:
                        pid=c.cast(data,c.POINTER(ulong))[0]
                        try:ready=Path(f'/proc/{pid}/comm').read_text().strip()==sys.argv[2]
                        except OSError:pass
                        if ready:break
                finally:
                    if data:x.XFree(data)
            if not ready:time.sleep(.1)
    finally:x.XCloseDisplay(display)
    raise SystemExit(0 if ready else 1)


# A notification can disappear between enumerating clients and reading WM_CLASS.
class XError(c.Structure):
    _fields_ = [("type", c.c_int), ("display", ptr), ("resource", ulong), ("serial", ulong),
                ("code", c.c_ubyte), ("request", c.c_ubyte), ("minor", c.c_ubyte)]

ErrorHandler = c.CFUNCTYPE(c.c_int, ptr, c.POINTER(XError))
@ErrorHandler
def xerror(connection, event):
    if event.contents.code != 3:  # BadWindow is the expected close race.
        print(f"X11 request {event.contents.request}: error {event.contents.code}", file=sys.stderr)
    return 0

x.XSetErrorHandler.argtypes = [ErrorHandler]
x.XSetErrorHandler(xerror)
x.XGetClassHint.argtypes = [ptr, ulong, c.c_void_p]
class ClassHint(c.Structure):
    _fields_ = [("instance", ptr), ("name", ptr)]

def app_windows(app):
    result = set()
    for window in windows():
        hint = ClassHint()
        if x.XGetClassHint(display, window, c.byref(hint)):
            try:
                if any(field and c.string_at(field).decode(errors="replace").lower() == app
                       for field in (hint.name, hint.instance)):
                    result.add(window)
            finally:
                if hint.name: x.XFree(hint.name)
                if hint.instance: x.XFree(hint.instance)
    return result


class Message(c.Structure):
    _fields_ = [('type', c.c_int), ('serial', ulong), ('send_event', c.c_int), ('display', ptr),
                ('window', ulong), ('message_type', ulong), ('format', c.c_int), ('data', c.c_long * 5)]


class Event(c.Union):
    _fields_ = [('message', Message), ('padding', c.c_long * 24)]


results = {}
try:
    commands=[('qterminal', ['qterminal']),('pcmanfm-qt', ['pcmanfm-qt', '--new-window', os.environ['HOME']])]
    control_only=len(sys.argv)==2 and sys.argv[1]=='--control-only'
    if control_only:commands=[('kokage-control',['kokage-control'])]
    for app, command in commands:
        values = []
        for _ in range(3):
            before = app_windows(app)
            start = time.monotonic()
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            new = set()
            while time.monotonic() - start < 15:
                new = app_windows(app) - before
                if new:
                    break
                time.sleep(0.01)
            if not new:
                raise RuntimeError(f'{app}: no new managed window')
            values.append(round((time.monotonic() - start) * 1000, 2))
            for window in new:
                event = Event()
                event.message = Message(33, 0, 1, display, window, atom('WM_PROTOCOLS'), 32,
                                        (c.c_long * 5)(atom('WM_DELETE_WINDOW'), 0, 0, 0, 0))
                x.XSendEvent(display, window, 0, 0, c.byref(event))
            x.XFlush(display)
            # The file manager can delegate to its desktop process.
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=3)
            time.sleep(1)
            if app_windows(app) - before:
                raise RuntimeError(f'{app}: window did not close normally')
        results[app] = {'managed_window_ms': values, 'median_ms': statistics.median(values),
                        'scope': 'first observed + 2 warm launches; caches not dropped; not content-render time'}
    Path('/run/kokage-ci/apps-control.json' if control_only else '/run/kokage-ci/apps.json').write_text(json.dumps(results), encoding='utf-8')
finally:
    x.XCloseDisplay(display)
