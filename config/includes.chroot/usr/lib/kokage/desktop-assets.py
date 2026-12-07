"""Builder-only metadata adjustments; preserve upstream launchers and notices."""
from pathlib import Path
import re
mapping={
 'lxqt-config-input':'kokage-keyboard','lxqt-config-globalkeyshortcuts':'kokage-keyboard',
 'lxqt-config-locale':'kokage-locale','lxqt-config-monitor':'preferences-desktop-display',
 'lxqt-config-appearance':'preferences-desktop-theme','lxqt-config-brightness':'kokage-brightness',
 'lxqt-config-session':'kokage-session','lxqt-config-notificationd':'kokage-notifications',
 'lxqt-config-powermanagement':'kokage-power','fcitx5-config-qt':'kokage-keyboard','featherpad':'accessories-text-editor','kwrite':'accessories-text-editor',
 'lximage-qt':'image-x-generic','qpdfview':'application-pdf','lxqt-archiver':'package-x-generic','qalculate-qt':'accessories-calculator','screengrab':'camera-photo','mpv':'video-player','blueman-manager':'bluetooth','synaptic-pkexec':'package-x-generic'}
if Path('/usr/share/kokage/kwin-session').exists():
    mapping.update({'lxqt-config-input': 'input-keyboard', 'lxqt-config-globalkeyshortcuts': 'input-keyboard',
                    'lxqt-config-locale': 'preferences-desktop-locale', 'lxqt-config-session': 'preferences-system',
                    'lxqt-config-notificationd': 'preferences-desktop-notification', 'lximage-qt': 'lximage-qt',
                    'lxqt-config-brightness': 'video-display', 'fcitx5-config-qt': 'input-keyboard',
                    'lxqt-config-powermanagement': 'preferences-system-power-management'})
for path in Path('/usr/share/applications').glob('*.desktop'):
    text=path.read_text(encoding='utf-8')
    command=next((line[5:].split()[0] for line in text.splitlines() if line.startswith('Exec=')), '')
    icon=mapping.get(command)
    if path.name=='kokage-diagnostics.desktop': icon='utilities-system-monitor'
    if icon:
        lines=[f'Icon={icon}' if line.startswith('Icon=') else line for line in text.splitlines()]
        path.write_text('\n'.join(lines)+'\n',encoding='utf-8')

# New profiles use one unified lock command; user preferences remain untouched.
if Path('/usr/share/kokage/plasma-session').exists():
    # Preserve the application's real desktop-file identity so Plasma groups
    # its windows with the pinned launcher. The safe wrapper remains the Exec.
    p=Path('/usr/share/applications/pcmanfm-qt.desktop')
    text=p.read_text()
    for key,value in {'Name':'Kokage Files','Name[ko]':'Kokage 파일','Exec':'kokage-files %U',
                      'Icon':'system-file-manager','NoDisplay':'false'}.items():
        pattern=r'^'+re.escape(key)+r'=.*$'
        text=re.sub(pattern,lambda _:key+'='+value,text,count=1,flags=re.M) if re.search(pattern,text,re.M) else text.replace('[Desktop Entry]\n','[Desktop Entry]\n'+key+'='+value+'\n',1)
    text=re.sub(r'^Exec=pcmanfm-qt(?=\s|$)','Exec=kokage-files',text,flags=re.M)
    p.write_text(text)
    alias=Path('/usr/share/applications/kokage-files.desktop')
    text=alias.read_text()
    if 'NoDisplay=' not in text:text=text.replace('[Desktop Entry]\n','[Desktop Entry]\nNoDisplay=true\n',1)
    alias.write_text(text)
    raise SystemExit(0)
p=Path('/etc/xdg/lxqt/lxqt.conf')
text=p.read_text() if p.exists() else ''
if '[Screensaver]' not in text:
    p.write_text(text+'\n[Screensaver]\nlock_command=/usr/bin/kokage-lock\n')

# liblxqt also consults session.conf: preserve its other system defaults.
from azure import ini
p=Path('/etc/xdg/lxqt/session.conf')
ini(p, {'General': {'lock_command': '/usr/bin/kokage-lock'}})
p.chmod(0o644)
