"""Representative real windows after idle metrics; existing X11/QMP observers."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

directory=Path('/run/kokage-ci')
profile=sys.argv[1]


def command(args):
    result=subprocess.run(args,capture_output=True,text=True,timeout=20)
    return {'status':result.returncode,'stdout':result.stdout,'stderr':result.stderr}


def scene(name):
    (directory/'stack-scene').write_text(name)
    time.sleep(4)


# The real shell is configured once before idle metrics in --layout mode.
if len(sys.argv)>2 and sys.argv[2]=='--layout':
    script="""
panels().forEach(function(p) { p.remove(); });
var top = new Panel;
top.location = "top"; top.height = 32; top.hiding = "none";
top.addWidget("org.kde.plasma.pager");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");
var clock = top.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", false);
var dock = new Panel;
dock.location = "bottom"; dock.height = 56;
dock.alignment = "center"; dock.lengthMode = "fit"; dock.floating = true;
var menu = dock.addWidget("org.kde.plasma.kickoff");
menu.currentConfigGroup = ["General"];
menu.writeConfig("icon", "/usr/share/kokage/azure/logo.svg");
var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", ["applications:kokage-files.desktop","applications:firefox-esr.desktop","applications:qterminal.desktop","applications:kokage-control.desktop"]);
desktops().forEach(function(d) {
  d.wallpaperPlugin = "org.kde.image";
  d.currentConfigGroup = ["Wallpaper","org.kde.image","General"];
  d.writeConfig("Image", "file:///usr/share/backgrounds/kokage-azure/azure-dark.png");
});
"""
    result=command(['dbus-send','--session','--print-reply','--dest=org.kde.plasmashell','/PlasmaShell','org.kde.PlasmaShell.evaluateScript','string:'+script])
    (directory/'stack-layout.json').write_text(json.dumps(result))
    raise SystemExit(0 if result['status']==0 else 1)

record={'profile':profile,'scope':'installed comparison only; authentication/suspend NOT TESTED',
        'renderer':command(['glxinfo','-B']),
        'processes':command(['ps','-u',str(os.getuid()),'-o','comm=,rss=,pss=']),
        'scenes':{}}
if profile in ('kwin','plasma'):
    record['compositor']=command(['dbus-send','--session','--print-reply','--dest=org.kde.KWin','/KWin','org.kde.KWin.supportInformation'])
elif profile=='picom':
    record['compositor']=command(['pgrep','-a','-x','picom'])
scene('desktop')
for name,args,process_name in (
    ('files',['pcmanfm-qt','--new-window',str(Path.home())],'pcmanfm-qt'),
    ('settings',['kokage-control'],'kokage-control'),
):
    child=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    status=subprocess.run(['python3',str(directory/'app-timing.py'),'--wait-window',process_name],timeout=12).returncode
    record['scenes'][name]='PASS' if status==0 else 'FAIL'
    scene(name)
    # Normal WM close request, not terminating a shared file-manager process.
    env=os.environ.copy();env['LD_LIBRARY_PATH']='/opt/kokage-ci/tools'
    subprocess.run(['/opt/kokage-ci/tools/xdotool','key','--clearmodifiers','alt+F4'],env=env,timeout=5)
    time.sleep(1)
if profile=='plasma':
    env=os.environ.copy();env['LD_LIBRARY_PATH']='/opt/kokage-ci/tools'
    subprocess.run(['/opt/kokage-ci/tools/xdotool','key','--clearmodifiers','Super_L'],env=env,timeout=5)
else:
    env=os.environ.copy();env['LD_LIBRARY_PATH']='/opt/kokage-ci/tools'
    subprocess.run(['/opt/kokage-ci/tools/xdotool','key','--clearmodifiers','alt+F1'],env=env,timeout=5)
scene('menu')
record['status']='PASS' if all(x=='PASS' for x in record['scenes'].values()) else 'FAIL'
temporary=directory/'stack-result.tmp'
temporary.write_text(json.dumps(record))
temporary.replace(directory/'stack-result.json')
