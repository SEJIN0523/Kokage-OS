"""Assert that CI users, passwords, unattended settings and probes are absent."""
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
banned = ['home/tester', 'opt/kokage-ci', 'run/kokage-ci', 'kokage-ci', 'preseed.cfg',
          'usr/local/sbin/kokage-installed-check', 'etc/systemd/system/kokage-ci.service',
          'etc/systemd/system/kokage-installed-check.service', 'etc/xdg/autostart/kokage-ci.desktop',
          'etc/lightdm/lightdm.conf.d/90-kokage-ci.conf']
errors = [f'CI path: {name}' for name in banned if (root / name).exists()]
installed = set()
for block in (root / 'var/lib/dpkg/status').read_text().split('\n\n'):
    fields = dict(line.split(': ', 1) for line in block.splitlines() if ': ' in line and not line.startswith(' '))
    if fields.get('Status') == 'install ok installed':
        installed.add(fields['Package'])
conflicts = installed & {'pulseaudio', 'ibus', 'sddm', 'gdm3', 'connman', 'ifupdown', 'isc-dhcp-client', 'modemmanager', 'cups', 'avahi-daemon', 'g++', 'gcc', 'make', 'qt6-base-dev', 'chromium', 'chromium-common', 'google-chrome-stable', 'electron'}
errors += [f'Unwanted duplicate/server package: {name}' for name in sorted(conflicts)]
if (root/'usr/share/kokage/plasma-session').exists():
    duplicates=installed & {'lxqt-session','lxqt-panel','openbox','nm-tray','light-locker','i3lock','xss-lock'}
    errors += [f'Duplicate desktop or locker: {name}' for name in sorted(duplicates)]
    for name in ('etc/xdg/autostart/kokage-lock.desktop','usr/libexec/kokage/i3lock-color'):
        if (root/name).exists():errors.append('Legacy lock payload: '+name)
    if not {'plasma-desktop','kwin-x11','lightdm','libkscreenlocker6','upower'}<=installed:
        errors.append('Missing selected desktop/login/authentication package')
    native=(root/'usr/share/applications/pcmanfm-qt.desktop').read_text()
    alias=(root/'usr/share/applications/kokage-files.desktop').read_text()
    if 'Exec=kokage-files %U' not in native or 'NoDisplay=false' not in native or 'NoDisplay=true' not in alias:
        errors.append('File-manager desktop identity or single menu entry is inconsistent')
if (root/'usr/share/kokage/kwin-session').exists():
    duplicates=installed & {'plasma-desktop','plasma-workspace','plasma-nm','plasma-pa','powerdevil','openbox','light-locker'}
    errors += ['Unwanted workspace/second desktop: '+name for name in sorted(duplicates)]
    if not {'lxqt-session','lxqt-panel','kwin-x11','kglobalacceld','lightdm','i3lock','xss-lock','upower'}<=installed:
        errors.append('Missing LXQt/KWin/login/lock package')
    if not (root/'usr/libexec/kokage/i3lock-color').is_file():errors.append('Missing pinned i3lock-color')
if (root/'usr/bin/kokage-notes').exists():
    if 'kwrite' not in installed or 'featherpad' in installed:
        errors.append('Missing selected editor or duplicate FeatherPad')
    for name in ('org.kde.kwrite.desktop','org.kde.kate.desktop'):
        path=root/'usr/share/applications'/name
        if path.exists() and 'NoDisplay=true' not in path.read_text():
            errors.append('Duplicate editor menu entry: '+name)
if any(line.startswith('tester:') for line in (root / 'etc/passwd').read_text().splitlines()):
    errors.append('CI account tester')
for folder in ('etc', 'usr/local', 'home'):
    for path in (root / folder).rglob('*'):
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if any(token in data for token in (b'kokage-ci-only', b'KOKAGE_INSTALL_LATE_OK', b'partman-auto/disk')):
            errors.append(f'CI content: {path.relative_to(root)}')
print(json.dumps({'status': 'FAIL' if errors else 'PASS', 'checks': banned + ['CI account/content'], 'errors': errors}, indent=2))
raise SystemExit(bool(errors))
