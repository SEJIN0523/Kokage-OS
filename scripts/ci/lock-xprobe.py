"""Read one authorized X display. No input, DPMS writes, cookie dumps or policy changes."""
import ctypes as c
import json
from pathlib import Path
import struct
import subprocess
import sys
import time
import zlib

target=Path(sys.argv[1]); result={'monotonic':time.monotonic(),'status':'NOT AVAILABLE'}
x=c.CDLL('libX11.so.6')
def bind(name,args,rest=c.c_int):
    fn=getattr(x,name);fn.argtypes=args;fn.restype=rest;return fn
ptr=c.c_void_p;ul=c.c_ulong;integer=c.c_int
bind('XOpenDisplay',[c.c_char_p],ptr);bind('XDefaultRootWindow',[ptr],ul)
bind('XDisplayWidth',[ptr,integer]);bind('XDisplayHeight',[ptr,integer])
bind('XDefaultScreen',[ptr]);bind('XCloseDisplay',[ptr]);bind('XFree',[ptr])
bind('XQueryTree',[ptr,ul,c.POINTER(ul),c.POINTER(ul),c.POINTER(ptr),c.POINTER(c.c_uint)])
bind('XGetWindowProperty',[ptr,ul,ul,c.c_long,c.c_long,integer,ul,c.POINTER(ul),c.POINTER(integer),c.POINTER(ul),c.POINTER(ul),c.POINTER(ptr)])
bind('XInternAtom',[ptr,c.c_char_p,integer],ul)
class Attributes(c.Structure):
    _fields_=[('x',integer),('y',integer),('width',integer),('height',integer),('border',integer),('depth',integer),
      ('visual',ptr),('root',ul),('cls',integer),('bit_gravity',integer),('win_gravity',integer),('backing_store',integer),
      ('backing_planes',ul),('backing_pixel',ul),('save_under',integer),('colormap',ul),('map_installed',integer),
      ('map_state',integer),('all_event_masks',c.c_long),('your_event_mask',c.c_long),('do_not_propagate',c.c_long),('override_redirect',integer),('screen',ptr)]
class XImage(c.Structure):
    _fields_=[('width',integer),('height',integer),('xoffset',integer),('format',integer),('data',ptr),
      ('byte_order',integer),('bitmap_unit',integer),('bitmap_bit_order',integer),('bitmap_pad',integer),('depth',integer),
      ('bytes_per_line',integer),('bits_per_pixel',integer),('red_mask',ul),('green_mask',ul),('blue_mask',ul)]
bind('XGetWindowAttributes',[ptr,ul,c.POINTER(Attributes)])
bind('XGetImage',[ptr,ul,integer,integer,c.c_uint,c.c_uint,ul,integer],c.POINTER(XImage))
bind('XDestroyImage',[c.POINTER(XImage)])
errors=[]
handler=c.CFUNCTYPE(integer,ptr,ptr)(lambda display,event:errors.append('X11 protocol error') or 0)
bind('XSetErrorHandler',[type(handler)],ptr)(handler)
d=x.XOpenDisplay(None)
def prop(window,name):
    actual=ul();fmt=integer();count=ul();remaining=ul();data=ptr()
    x.XGetWindowProperty(d,window,x.XInternAtom(d,name.encode(),False),0,4096,False,0,c.byref(actual),c.byref(fmt),c.byref(count),c.byref(remaining),c.byref(data))
    try:
        if not data.value:return None
        if fmt.value==8:return c.string_at(data,count.value).decode(errors='replace').replace('\0',' / ')[:160]
        if fmt.value==32:return list(c.cast(data,c.POINTER(ul))[:count.value])
    finally:
        if data.value:x.XFree(data)
def png(path,width,height,rgb):
    def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    scan=b''.join(b'\0'+rgb[y*width*3:(y+1)*width*3] for y in range(height))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan,3))+chunk(b'IEND',b''))
if d:
    try:
        screen=x.XDefaultScreen(d);root=x.XDefaultRootWindow(d)
        width=x.XDisplayWidth(d,screen);height=x.XDisplayHeight(d,screen)
        result.update(status='OPEN',width=width,height=height,windows=[])
        root_return=ul();parent=ul();children=ptr();count=c.c_uint()
        if x.XQueryTree(d,root,c.byref(root_return),c.byref(parent),c.byref(children),c.byref(count)):
            try:
                for wid in c.cast(children,c.POINTER(ul))[:count.value]:
                    a=Attributes()
                    if x.XGetWindowAttributes(d,wid,c.byref(a)):
                        result['windows'].append({'id':wid,'class':prop(wid,'WM_CLASS'),'pid':prop(wid,'_NET_WM_PID'),
                          'map_state':a.map_state,'x':a.x,'y':a.y,'width':a.width,'height':a.height})
            finally:
                if children.value:x.XFree(children)
        try:
            ext=c.CDLL('libXext.so.6');ext.DPMSInfo.argtypes=[ptr,c.POINTER(c.c_ushort),c.POINTER(integer)]
            level=c.c_ushort();enabled=integer()
            if ext.DPMSInfo(d,c.byref(level),c.byref(enabled)):
                result['dpms']={'enabled':bool(enabled.value),'level':level.value,'levels':'0=on,1=standby,2=suspend,3=off'}
        except (OSError,AttributeError):result['dpms']={'status':'NOT AVAILABLE'}
        if 0<width*height<=8000000:
            im=x.XGetImage(d,root,0,0,width,height,ul(-1).value,2)
            if im:
                try:
                    v=im.contents
                    result['image_format']={'bpp':v.bits_per_pixel,'byte_order':v.byte_order,'masks':[v.red_mask,v.green_mask,v.blue_mask]}
                    if v.bits_per_pixel==32 and v.byte_order==0 and (v.red_mask,v.green_mask,v.blue_mask)==(0xff0000,0xff00,0xff):
                        raw=c.string_at(v.data,v.bytes_per_line*height)
                        packed=b''.join(raw[y*v.bytes_per_line:y*v.bytes_per_line+width*4] for y in range(height))
                        rgb=bytearray(width*height*3);rgb[0::3]=packed[2::4];rgb[1::3]=packed[1::4];rgb[2::3]=packed[0::4]
                        png(target,width,height,rgb);result['frame']='CAPTURED'
                    else:result['frame']='UNSUPPORTED_FORMAT'
                finally:x.XDestroyImage(im)
            else:result['frame']='XGETIMAGE_FAILED'
    finally:x.XCloseDisplay(d)
else:result['reason']='XOpenDisplay failed'
result['errors']=errors;result['ended_monotonic']=time.monotonic()
print(json.dumps(result),flush=True)
