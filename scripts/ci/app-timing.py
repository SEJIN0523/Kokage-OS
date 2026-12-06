"""CI only: time launch to a new EWMH managed window, then request normal close."""
import ctypes as c
import json
import os
from pathlib import Path
import statistics
import subprocess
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


class Message(c.Structure):
    _fields_ = [('type', c.c_int), ('serial', ulong), ('send_event', c.c_int), ('display', ptr),
                ('window', ulong), ('message_type', ulong), ('format', c.c_int), ('data', c.c_long * 5)]


class Event(c.Union):
    _fields_ = [('message', Message), ('padding', c.c_long * 24)]


results = {}
try:
    for app, command in [('qterminal', ['qterminal']),
                         ('pcmanfm-qt', ['pcmanfm-qt', '--new-window', os.environ['HOME']])]:
        values = []
        for _ in range(3):
            before = windows()
            start = time.monotonic()
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            new = set()
            while time.monotonic() - start < 15:
                new = windows() - before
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
            if windows() - before:
                raise RuntimeError(f'{app}: window did not close normally')
        results[app] = {'managed_window_ms': values, 'median_ms': statistics.median(values),
                        'scope': 'first observed + 2 warm launches; caches not dropped; not content-render time'}
    Path('/run/kokage-ci/apps.json').write_text(json.dumps(results), encoding='utf-8')
finally:
    x.XCloseDisplay(display)
