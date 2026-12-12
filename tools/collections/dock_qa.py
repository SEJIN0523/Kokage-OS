"""Run in a disposable Xvfb session. No interaction with a logged-in user's desktop."""
import configparser
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import time

if os.geteuid()==0 or os.environ.get('KOKAGE_DOCK_TEST')!='isolated-xvfb' or not Path('/.dockerenv').exists():
    sys.exit('Isolated CI only')
dpr=int(sys.argv[1])
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
test=tempfile.TemporaryDirectory()
home=Path(test.name)
(home/'run').mkdir(mode=0o700)
os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),XDG_RUNTIME_DIR=str(home/'run'),
                  XDG_DATA_HOME=str(home/'.local/share'),XDG_CACHE_HOME=str(home/'.cache'),
                  QT_SCALE_FACTOR='1',QT_QPA_PLATFORM='xcb')
from PyQt6.QtGui import QGuiApplication,QImage,QColor
from PIL import Image
app=QGuiApplication([])
screen=app.primaryScreen()
W,H=1440*dpr,900*dpr
assert (screen.size().width(),screen.size().height())==(W,H)
sys.path.insert(0,'/usr/lib/kokage')
import azure
panel=home/'.config/lxqt/panel.conf'
clicked=home/'clicked'
launch=home/'.local/share/applications/dock-qa.desktop'
launch.parent.mkdir(parents=True,exist_ok=True)
icon=home/'dock-qa.png'
im=QImage(64,64,QImage.Format.Format_RGB32)
im.fill(QColor('#e616c2'))
assert im.save(str(icon))
launch.write_text(f'[Desktop Entry]\nType=Application\nName=QA\nIcon={icon}\nExec=/usr/bin/touch {clicked}\nTerminal=false\n')
launch.chmod(0o755)
bar='quicklaunch,taskbar,worldclock'
azure.ini(panel,{'General':{'panels':'panel1'},'panel1':{'width':100,'width-percent':'true',
    'position':'Top','alignment':0,'panelSize':34,'iconSize':18,'plugins':bar,'reserve-space':'true'},
    'worldclock':{'type':'worldclock'},'quicklaunch':{'type':'quicklaunch','alignment':'Left',
    r'apps\size':1,r'apps\1\desktop':str(launch)},
    'taskbar':{'type':'taskbar','buttonStyle':'Text','buttonWidth':76}})
def switch(dock):
    display=os.environ.pop('DISPLAY')
    try:
        azure.apply('light',home,scale=dpr,backend='kwin',family='lumen',dock=dock)
    finally:
        os.environ['DISPLAY']=display

def windows():
    result=[]
    for line in sp.check_output(['xwininfo','-root','-tree'],text=True).splitlines():
        if 'LXQt Panel' not in line and '"lxqt-panel"' not in line:
            continue
        match=re.search(r'(\d+)x(\d+)[+-]\d+[+-]\d+\s+([+-]\d+)([+-]\d+)',line)
        if match:
            w,h,x,y=map(int,match.groups())
            if h>=25*dpr and (abs(y)<4 or abs(H-y-h)<4):
                result.append([x,y,w,h])
    return sorted(result,key=lambda r:r[1])

def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(timeout=5)
        except sp.TimeoutExpired:
            proc.kill()
            proc.wait()

report={'scale':dpr,'physical':[W,H],'panel_version':sp.check_output(['dpkg-query','-W','lxqt-panel'],text=True).strip()}
log=(out/'panel.log').open('w')
wm=sp.Popen(['openbox'],stdout=log,stderr=log)
try:
    time.sleep(.6)
    for mode in ('on','off'):
        switch(mode)
        env=os.environ|{'QT_SCALE_FACTOR':str(dpr),'QT_QPA_PLATFORMTHEME':'lxqt',
                        'QT_STYLE_OVERRIDE':'Kokage','KOKAGE_LXQT_KWIN':'1','XDG_CURRENT_DESKTOP':'LXQt'}
        proc=sp.Popen(['lxqt-panel'],env=env,stdout=log,stderr=log)
        try:
            time.sleep(2.5)
            assert proc.poll() is None,proc.returncode
            rects=windows()
            report[mode]=rects
            print(mode,rects,flush=True)
            (out/(mode+'.tree')).write_bytes(sp.check_output(['xwininfo','-root','-tree']))
            (out/(mode+'.conf')).write_bytes(panel.read_bytes())
            assert screen.grabWindow(0).save(str(out/(mode+'.png')))
            top=[r for r in rects if r[1]==0 and r[2]>=W-4]
            assert top,rects
            bottom=[r for r in rects if r[1]>H//2]
            if mode=='on':
                assert len(bottom)==1,rects
                x,y,w,h=bottom[0]
                assert abs(w-576*dpr)<=2 and abs(2*x+w-W)<=4 and abs(h-62*dpr)<=2,rects
                assert abs(top[0][3]-38*dpr)<=2
                with Image.open(out/'on.png') as picture:
                    part=picture.convert('RGB').crop((x,y,x+w,y+h))
                    marks=[(i%w,i//w) for i,(r,g,b) in enumerate(part.getdata()) if r>185 and g<80 and b>150]
                assert len(marks)>40*dpr*dpr,'No visible Quick Launch icon'
                cx=x+sum(v[0] for v in marks)//len(marks)
                cy=y+sum(v[1] for v in marks)//len(marks)
                assert not clicked.exists()
                sp.run(['xdotool','mousemove','--sync',str(cx),str(cy),'click','1'],check=True,timeout=5)
                for _ in range(30):
                    if clicked.exists(): break
                    time.sleep(.1)
                assert clicked.is_file(),'Launcher click was not delivered'
                report['click']=[cx,cy]
            else:
                assert not bottom and abs(top[0][3]-34*dpr)<=2,rects
                # A short label used to acquire the icon while a longer name did not.
                with Image.open(out/'off.png') as picture:
                    rgb=picture.convert('RGB')
                    left=rgb.crop((0,0,90*dpr,33*dpr))
                    assert not any(r>185 and g<80 and b>150 for r,g,b in left.getdata()),'Icon beside top label'
                    assert any(max(pixel)<140 for pixel in left.getdata()),'Missing top label'
                    bg=rgb.getpixel((W//2,16*dpr))
                    clock=rgb.crop((W-54*dpr,5*dpr,W-7*dpr,29*dpr))
                    coverage=sum(pixel==bg for pixel in clock.getdata())/(clock.width*clock.height)
                    assert .70<coverage<.995,('Clock fill or missing text',coverage)
                    report['clock_panel_fraction']=round(coverage,3)
                clicked.unlink()
                sp.run(['xdotool','mousemove',str(34*dpr),str(16*dpr),'click','1'],check=True,timeout=5)
                for _ in range(30):
                    if clicked.exists(): break
                    time.sleep(.1)
                assert clicked.is_file(),'Text launcher click was not delivered'
                report['text_launch']=True
                cfg=configparser.ConfigParser(interpolation=None)
                cfg.read(panel)
                assert 'panel2' not in cfg and cfg['panel1']['plugins'].replace(' ','')==bar
                assert cfg['quicklaunch'][r'apps\1\desktop']==str(launch)
        finally:
            stop(proc)
    # Keep the synthetic click proof separate from human-facing desktop captures.
    # Start the real shell and file manager on a clean home, never the invoking user's.
    import shutil
    launch.unlink()
    folder=home/'사진'
    folder.mkdir()
    for subdir in ('배경화면','스크린샷','카메라'):
        (folder/subdir).mkdir()
    for src,dest in [('lumen-light','실버'),('shizuku-light','펄'),('shizuku-dark','사파이어'),('lumen-dark','미드나이트')]:
        shutil.copyfile('/usr/share/backgrounds/kokage/'+src+'.png',folder/(dest+'.png'))
    desktop_cfg=home/'.config/pcmanfm-qt/lxqt/settings.conf'
    family,mode=('shizuku','dark') if dpr==1 else ('lumen','light')
    panel.unlink(missing_ok=True)
    # Give the shell a representative set of installed app launchers.
    # Never edit the distribution's pinned application defaults.
    azure.PINNED_TOP=('kokage-files','qterminal','kokage-computer','kokage-notes')
    display=os.environ.pop('DISPLAY')
    try:
        from PyQt6.QtGui import QIcon
        for style in ('line','pearl','ink'):
            azure.apply(mode,home,scale=dpr,backend='kwin',family=family,defaults=True,studio=style)
            name='Kokage-'+family.title()+'-'+mode.title()+'-'+style
            QIcon.setThemeName(name)
            direct=Path('/usr/share/icons')/('Kokage-Studio-'+style+'-'+mode.title())/'scalable'
            for section, ids in [('apps','system-file-manager utilities-terminal preferences-system camera-photo computer web-browser'),
                                 ('places','folder folder-download'), ('actions','go-previous edit-find')]:
                for item in ids.split():
                    for size in (24*dpr,48*dpr):
                        img=QIcon.fromTheme(item).pixmap(size,size).toImage()
                        original=QIcon(str(direct/section/(item+'.svg'))).pixmap(size,size).toImage()
                        assert not original.isNull() and img==original,(name,item,size)
            assert not QIcon.fromTheme('user-home').isNull(), name
        report['studio']=['line','pearl','ink']
    finally:
        os.environ['DISPLAY']=display
    azure.ini(desktop_cfg,{'FolderView':{'Mode':'detailed','SmallIconSize':24}})
    env.update(LANG='ko_KR.UTF-8',LC_ALL='ko_KR.UTF-8',XDG_MENU_PREFIX='lxqt-')
    def start(*args):
        return sp.Popen(args,env=env,stdout=log,stderr=log)
    def capture(tag):
        time.sleep(1.3)
        assert screen.grabWindow(0).save(str(out/(tag+'.png')))
    top_shell=start('lxqt-panel')
    try:
        time.sleep(1.6)
        capture('top-bar')
        assert top_shell.poll() is None
    finally:
        stop(top_shell)
    display=os.environ.pop('DISPLAY')
    try:
        azure.apply(mode,home,scale=dpr,backend='kwin',family=family,dock='on')
    finally:
        os.environ['DISPLAY']=display
    pc=start('pcmanfm-qt','--profile=lxqt','--desktop')
    time.sleep(1)
    shell=start('lxqt-panel')
    try:
        time.sleep(1.5)
        capture('desktop')
        sp.run(['xdotool','mousemove',str(18*dpr),str(18*dpr),'click','1'],check=True,timeout=4)
        capture('launcher')
        sp.run(['xdotool','key','Escape'],check=True,timeout=4)
        win=start('pcmanfm-qt','--profile=lxqt','--new-window',str(folder))
        time.sleep(1.2)
        capture('files')
        # Click PCManFM's own icon-view action on the centred test window.
        sp.run(['xdotool','mousemove',str((240+164)*dpr),str(145*dpr+15*dpr+(0 if dpr==1 else -10)),'click','1'],check=True,timeout=4)
        capture('icons')
        stop(win)
    finally:
        stop(shell)
        stop(pc)
    report['status']='PASS'
finally:
    stop(wm)
    log.close()
    (out/'result.json').write_text(json.dumps(report,indent=2))
    print(report,flush=True)
