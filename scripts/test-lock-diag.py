"""Offline contracts: wrong VT/session must not authorize credentials; PNG is lossless."""
import ast
import copy
import pathlib
import struct
import tempfile
import zlib
from PIL import Image

root=pathlib.Path(__file__).resolve().parents[1]
def function(path,name,namespace):
    tree=ast.parse(path.read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),namespace)
    return namespace[name]
ready=function(root/'scripts/ci/lock-diag-guest.py','greeter_ready',{})
p={'pid':42,'uid':101,'exe':'lightdm-gtk-greeter','env':{'DISPLAY':':1','XDG_SESSION_ID':'c3'}}
s={'Id':'c3','Class':'greeter','Active':'yes','User':'101','Seat':'seat0','VTNr':'8','Display':':1'}
state={'active_tty':'tty8','seat':{'ActiveSession':'c3'},'sessions':[s],'processes':[p]}
image={'42':{'frame':'CAPTURED','windows':[{'map_state':2,'class':'lightdm-gtk-greeter','width':500}]}}
assert ready(state,image)
for field,value in [('Class','user'),('Active','no'),('Seat','seat1'),('Display',':0'),('Id','c4')]:
    bad=copy.deepcopy(state);bad['sessions'][0][field]=value;assert not ready(bad,image),field
bad=copy.deepcopy(state);bad['active_tty']='tty7';assert not ready(bad,image)
bad=copy.deepcopy(image);bad['42']['windows'][0]['map_state']=0;assert not ready(state,bad)
assert not ready(state,{})
png=function(root/'scripts/ci/lock-xprobe.py','png',{'struct':struct,'zlib':zlib})
with tempfile.TemporaryDirectory() as directory:
    path=pathlib.Path(directory)/'readback.png';pixels=bytes([1,2,3,81,149,225,255,0,0,0,0,0])
    png(path,2,2,pixels)
    with Image.open(path) as im:assert im.size==(2,2) and im.tobytes()==pixels
print('PASS: wrong session/VT/display/unmapped greeter rejected; captured PNG lossless; no VM or Linux execution')
