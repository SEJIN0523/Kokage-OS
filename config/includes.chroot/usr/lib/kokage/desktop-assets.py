"""Builder-only metadata adjustments; preserve upstream launchers and notices."""
from pathlib import Path
mapping={
 'lxqt-config-input':'kokage-keyboard','lxqt-config-globalkeyshortcuts':'kokage-keyboard',
 'lxqt-config-locale':'kokage-locale','lxqt-config-monitor':'preferences-desktop-display',
 'lxqt-config-appearance':'preferences-desktop-theme','lxqt-config-brightness':'kokage-brightness',
 'lxqt-config-session':'kokage-session','lxqt-config-notificationd':'kokage-notifications',
 'lxqt-config-powermanagement':'kokage-power','fcitx5-config-qt':'kokage-keyboard'}
for path in Path('/usr/share/applications').glob('*.desktop'):
    text=path.read_text(encoding='utf-8')
    command=next((line[5:].split()[0] for line in text.splitlines() if line.startswith('Exec=')), '')
    icon=mapping.get(command)
    if path.name=='kokage-diagnostics.desktop': icon='kokage-diagnostics'
    if icon:
        lines=[f'Icon={icon}' if line.startswith('Icon=') else line for line in text.splitlines()]
        path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
