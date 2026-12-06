"""CI-only settings on disposable installed disks, never a deliverable ISO."""
import configparser
import json
from pathlib import Path
import shutil
import subprocess
import sys

profile = sys.argv[1]
assert profile in ('baseline', 'picom', 'kwin', 'plasma')
home = Path('/home/tester')
config = home / '.config'


def ini(path, changes):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    if path.exists():
        parser.read(path)
    for section, entries in changes.items():
        if not parser.has_section(section):
            parser.add_section(section)
        for key, value in entries.items():
            parser[section][key] = str(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w') as stream:
        parser.write(stream, space_around_delimiters=False)


if profile != 'baseline':
    ini(config/'lxqt/lxqt.conf', {'Qt': {'style': 'Breeze'}})
    # The baseline's own style sizes a content-fit dock. Use an explicit
    # logical width when evaluating the upstream Breeze widget style.
    ini(config/'lxqt/panel.conf', {'panel2': {'width': 380, 'width-percent': 'false'}})
    colors = json.loads(Path('/usr/share/kokage/azure/palettes.json').read_text())['dark']
    def rgb(key):
        value = colors[key].lstrip('#')
        return ','.join(str(int(value[n:n+2], 16)) for n in (0,2,4))
    groups = {
        'General': {'Name':'Kokage Azure Dark', 'ColorScheme':'KokageAzureDark',
                    'font':'Pretendard Variable,10,-1,5,50,0,0,0,0,0',
                    'fixed':'JetBrains Mono,10,-1,5,50,0,0,0,0,0'},
        'KDE': {'widgetStyle':'Breeze', 'SingleClick':'false'},
        'Icons': {'Theme':'Kokage-Azure'},
    }
    for group in ('Window','View','Button','Tooltip','Complementary'):
        groups['Colors:'+group]={'BackgroundNormal':rgb('surface' if group in ('View','Tooltip') else 'window'),
                                  'ForegroundNormal':rgb('text'), 'ForegroundInactive':rgb('muted'),
                                  'DecorationFocus':rgb('focus'), 'ForegroundLink':rgb('link')}
    groups['Colors:Selection']={'BackgroundNormal':rgb('selection'), 'ForegroundNormal':rgb('text')}
    ini(config/'kdeglobals', groups)
    ini(home/'.local/share/color-schemes/KokageAzureDark.colors',groups)
    ini(config/'kwinrc', {'org.kde.kdecoration2':{'library':'org.kde.breeze','theme':'Breeze'},
                         'Plugins':{'blurEnabled':'false','contrastEnabled':'false'}})
    environment=Path('/etc/environment')
    text=environment.read_text()
    text='\n'.join(line for line in text.splitlines() if not line.startswith(('QT_STYLE_OVERRIDE=','QT_QPA_PLATFORMTHEME=')))
    environment.write_text(text+'\nQT_STYLE_OVERRIDE=Breeze\nQT_QPA_PLATFORMTHEME='+('kde' if profile=='plasma' else 'lxqt')+'\n')
if profile=='picom':
    (config/'picom.conf').write_text('''backend = "glx";
vsync = true;
use-damage = true;
shadow = true;
shadow-radius = 16;
shadow-opacity = 0.22;
shadow-offset-x = -10;
shadow-offset-y = -10;
corner-radius = 10;
fading = true;
fade-in-step = 0.08;
fade-out-step = 0.08;
fade-delta = 10;
rules = (
  { match = "class_g = 'i3lock' || class_g = 'i3lock-color'"; opacity = 1.0; corner-radius = 0; shadow = false; fade = false; },
  { match = "window_type = 'desktop'"; corner-radius = 0; shadow = false; }
);
''')
    ini(config/'autostart/kokage-comparison-compositor.desktop',
        {'Desktop Entry':{'Type':'Application','Name':'Comparison compositor','Exec':'picom --config /home/tester/.config/picom.conf','OnlyShowIn':'LXQt;'}})
if profile=='kwin':
    ini(config/'lxqt/session.conf',{'General':{'window_manager':'kwin_x11'}})
if profile=='plasma':
    assert Path('/usr/share/xsessions/plasmax11.desktop').exists()
    ini(Path('/etc/lightdm/lightdm.conf.d/99-kokage-stack.conf'),{'Seat:*':{'user-session':'plasmax11'}})
    ini(home/'.dmrc',{'Desktop':{'Session':'plasmax11'}})
    ini(config/'plasmarc',{'Theme':{'name':'breeze-dark'}})
    ini(config/'baloofilerc',{'Basic Settings':{'Indexing-Enabled':'false'}})
    ini(config/'ksmserverrc',{'General':{'loginMode':'emptySession'}})
    # Keep mature Plasma lock/auth enabled; do not run the LXQt locker as a
    # second lock owner. LXQt-only autostarts are already excluded by KDE.
    for path in Path('/etc/xdg/autostart').glob('*.desktop'):
        text=path.read_text(errors='replace')
        if 'xss-lock' in text or 'kokage-lock-session' in text:
            ini(config/'autostart'/path.name,{'Desktop Entry':{'Type':'Application','Hidden':'true'}})
    # Environment from an old LXQt profile must not launch its modules in KDE.
    ini(config/'autostart/kokage-ci.desktop',
        {'Desktop Entry':{'Type':'Application','Name':'CI-only input verification','Exec':'/bin/sh /run/kokage-ci/user-check.sh','OnlyShowIn':'KDE;LXQt;'}})
    # D-Bus activation keeps fcitx's existing single-instance guard.
    ini(config/'autostart/kokage-comparison-input.desktop',
        {'Desktop Entry':{'Type':'Application','Name':'Input method','Exec':'fcitx5','OnlyShowIn':'KDE;'}})
subprocess.run(['chown','-R','tester:tester',str(config)],check=True)
if (home/'.local').exists():
    subprocess.run(['chown','-R','tester:tester',str(home/'.local')],check=True)
if (home/'.dmrc').exists():
    shutil.chown(home/'.dmrc','tester','tester')
