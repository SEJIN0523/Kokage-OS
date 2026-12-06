#!/bin/sh
# Disposable guest only: shorten the real LXQt idle policy after manual auth.
set -eu
test -d /run/kokage-ci
if [ -f /usr/share/kokage/plasma-session ]; then
    # Stock KDE timeout is a double in minutes. Keep mandatory PAM, zero
    # grace and the real idle watcher; this changes only the disposable user.
    kwriteconfig6 --file kscreenlockerrc --group Daemon --key Timeout 0.05
    dbus-send --session --print-reply --dest=org.freedesktop.ScreenSaver /ScreenSaver org.kde.screensaver.configure
    exit 0
fi
python3 - <<'PY'
from pathlib import Path
import configparser
p=Path.home()/'.config/lxqt/lxqt-powermanagement.conf'
c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str
c.read(p)
if not c.has_section('General'):c.add_section('General')
for key,value in {'enableIdlenessWatcher':'true','idlenessACAction':'-2',
    'idlenessBatteryAction':'-2','idlenessACTime':'00:00:03',
    'idlenessBatteryTime':'00:00:03'}.items():c.set('General',key,value)
with p.open('w') as f:c.write(f,space_around_delimiters=False)
PY
