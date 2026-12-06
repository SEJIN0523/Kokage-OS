"""Read actual X11 dock windows as the session user; no settings or input changes."""
import ctypes as c
import json

x=c.CDLL('libX11.so.6')
x.XOpenDisplay.argtypes=[c.c_char_p];x.XOpenDisplay.restype=c.c_void_p
x.XDefaultRootWindow.argtypes=[c.c_void_p];x.XDefaultRootWindow.restype=c.c_ulong
x.XInternAtom.argtypes=[c.c_void_p,c.c_char_p,c.c_int];x.XInternAtom.restype=c.c_ulong
x.XGetWindowProperty.argtypes=[c.c_void_p,c.c_ulong,c.c_ulong,c.c_long,c.c_long,c.c_int,c.c_ulong,c.POINTER(c.c_ulong),c.POINTER(c.c_int),c.POINTER(c.c_ulong),c.POINTER(c.c_ulong),c.POINTER(c.c_void_p)]
x.XGetGeometry.argtypes=[c.c_void_p,c.c_ulong,c.POINTER(c.c_ulong),c.POINTER(c.c_int),c.POINTER(c.c_int),c.POINTER(c.c_uint),c.POINTER(c.c_uint),c.POINTER(c.c_uint),c.POINTER(c.c_uint)]
x.XTranslateCoordinates.argtypes=[c.c_void_p,c.c_ulong,c.c_ulong,c.c_int,c.c_int,c.POINTER(c.c_int),c.POINTER(c.c_int),c.POINTER(c.c_ulong)]
x.XFree.argtypes=[c.c_void_p];x.XCloseDisplay.argtypes=[c.c_void_p]
display=x.XOpenDisplay(None)
if not display:raise RuntimeError('Cannot open session X display')
root=x.XDefaultRootWindow(display)
def atom(name):return x.XInternAtom(display,name.encode(),False)
def values(window,name):
    actual=c.c_ulong();fmt=c.c_int();count=c.c_ulong();remaining=c.c_ulong();data=c.c_void_p()
    code=x.XGetWindowProperty(display,window,atom(name),0,4096,False,0,c.byref(actual),c.byref(fmt),c.byref(count),c.byref(remaining),c.byref(data))
    try:
        return list(c.cast(data,c.POINTER(c.c_ulong))[:count.value]) if code==0 and fmt.value==32 and data.value else []
    finally:
        if data.value:x.XFree(data)
panels=[]
try:
    for window in values(root,'_NET_CLIENT_LIST'):
        if atom('_NET_WM_WINDOW_TYPE_DOCK') not in values(window,'_NET_WM_WINDOW_TYPE'):continue
        parent=c.c_ulong();px=c.c_int();py=c.c_int();w=c.c_uint();h=c.c_uint();border=c.c_uint();depth=c.c_uint();child=c.c_ulong()
        if not x.XGetGeometry(display,window,c.byref(parent),c.byref(px),c.byref(py),c.byref(w),c.byref(h),c.byref(border),c.byref(depth)):continue
        x.XTranslateCoordinates(display,window,root,0,0,c.byref(px),c.byref(py),c.byref(child))
        panels.append({'x':px.value,'y':py.value,'width':w.value,'height':h.value})
finally:x.XCloseDisplay(display)
print(json.dumps({'status':'OBSERVED','scope':'actual X11 dock rectangles in physical pixels','panels':panels}))
