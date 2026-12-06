"""Builder-only metadata adjustments; preserve upstream launchers and notices."""
from pathlib import Path
mapping={
 'lxqt-config-input':'kokage-keyboard','lxqt-config-globalkeyshortcuts':'kokage-keyboard',
 'lxqt-config-locale':'kokage-locale','lxqt-config-monitor':'preferences-desktop-display',
 'lxqt-config-appearance':'preferences-desktop-theme','lxqt-config-brightness':'kokage-brightness',
 'lxqt-config-session':'kokage-session','lxqt-config-notificationd':'kokage-notifications',
 'lxqt-config-powermanagement':'kokage-power','fcitx5-config-qt':'kokage-keyboard','featherpad':'accessories-text-editor','kwrite':'accessories-text-editor',
 'lximage-qt':'image-x-generic','qpdfview':'application-pdf','lxqt-archiver':'package-x-generic','qalculate-qt':'accessories-calculator','screengrab':'camera-photo','mpv':'video-player','blueman-manager':'bluetooth','synaptic-pkexec':'package-x-generic'}
for path in Path('/usr/share/applications').glob('*.desktop'):
    text=path.read_text(encoding='utf-8')
    command=next((line[5:].split()[0] for line in text.splitlines() if line.startswith('Exec=')), '')
    icon=mapping.get(command)
    if path.name=='kokage-diagnostics.desktop': icon='kokage-diagnostics'
    if icon:
        lines=[f'Icon={icon}' if line.startswith('Icon=') else line for line in text.splitlines()]
        path.write_text('\n'.join(lines)+'\n',encoding='utf-8')

# New profiles use one unified lock command; user preferences remain untouched.
if Path('/usr/share/kokage/plasma-session').exists():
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
