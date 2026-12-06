"""Token, vector and native-adapter invariants; no screenshots are fabricated."""
from pathlib import Path
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
tokens=json.loads((root/'design/azure.tokens.json').read_text())
assert tokens['brand']=='#5195E1'
assert len(tokens['semantic'])>=5
assets=root/'config/includes.chroot/usr/share'
tracked=[p for p in assets.rglob('*') if p.is_file() and p.suffix in ('.svg','.qss','.json','.css','.themerc','.colors')]
before={p:p.read_bytes() for p in tracked}
subprocess.run([sys.executable,str(root/'scripts/generate-azure.py')],check=True)
assert all(p.read_bytes()==data for p,data in before.items()), 'Generated assets drift from tokens/source'
for p in (root/'design').glob('*comparison.svg'): ET.parse(p)
assert len(list((assets/'kokage/azure/candidates').glob('*.svg')))==3
boot=(assets/'plymouth/themes/kokage/kokage.script').read_text(encoding='utf-8')
assert 'SetUpdateStatusFunction' in boot and 'SetBootProgressFunction' not in boot and 'SetRefreshFunction' not in boot
print('PASS: token generation, 3 logo candidates, semantic icons, event-only boot status')

# Use the real Xlib parser, without connecting to an X server. Inline XBM
# array data was silently rejected and Openbox fell back to tiny stock glyphs.
if sys.platform.startswith('linux'):
    import ctypes
    from ctypes.util import find_library
    xlib=ctypes.CDLL(find_library('X11'))
    read=xlib.XReadBitmapFileData
    read.argtypes=[ctypes.c_char_p,ctypes.POINTER(ctypes.c_uint),ctypes.POINTER(ctypes.c_uint),
                   ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_int)]
    for bitmap in (assets/'themes').glob('Kokage-Azure-*/openbox-3/*.xbm'):
        width,height=ctypes.c_uint(),ctypes.c_uint()
        data=ctypes.c_void_p();x,y=ctypes.c_int(),ctypes.c_int()
        assert read(str(bitmap).encode(),ctypes.byref(width),ctypes.byref(height),ctypes.byref(data),ctypes.byref(x),ctypes.byref(y))==0, bitmap
        assert width.value==height.value==(14 if '-HiDPI/' in bitmap.as_posix() else 7), bitmap
        xlib.XFree(data)
    print('PASS: actual Xlib parser accepts normal/HiDPI window button bitmaps')
