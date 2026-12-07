"""Small configuration/PAM boundary checks, without invoking any authentication."""
import importlib.util
import json
from pathlib import Path
import re
import tempfile

root=Path(__file__).resolve().parents[1]
module=root/'config/includes.chroot/usr/lib/kokage/lock-screen.py'
spec=importlib.util.spec_from_file_location('locker',module)
locker=importlib.util.module_from_spec(spec);spec.loader.exec_module(locker)
source=(root/'native/i3lock-color/i3lock.c').read_text()
options=set(re.findall(r'\{"([a-z0-9-]+)",',source))
share=root/'config/includes.chroot/usr/share/kokage/azure'
with tempfile.TemporaryDirectory() as directory:
    home=Path(directory);marker=home/'.config/kokage/azure.json';marker.parent.mkdir(parents=True)
    import shutil
    share=home/'usr/share/kokage/azure';(share.parent/'design').mkdir(parents=True)
    shutil.copyfile(root/'design/tokens/kokage-tokens.json',share.parent/'design/kokage-tokens.json')
    for variant in ('light','dark'):
        marker.write_text(json.dumps({'variant':variant}))
        args=locker.arguments(home,share)
        assert '--nofork' in args and '--clock' in args
        assert any(a.endswith(f'lock-{variant}.png') for a in args)
        assert all(a.split('=')[0][2:] in options for a in args[1:])
        assert not any(a.startswith(('--blur','--redraw-thread','--pass-media-keys','--no-unlock-indicator')) for a in args)
    marker.write_text('[]')
    (share.parent/'design/kokage-tokens.json').write_text('{}')
    assert locker.arguments(home, share)==['/usr/bin/i3lock','--nofork','--show-failed-attempts']
    assert locker.arguments(home, share, color=False)[0]=='/usr/bin/i3lock'
packages=(root/'config/package-lists/desktop.list.chroot').read_text().splitlines()
assert 'light-locker' not in packages
if (root/'config/includes.chroot/usr/share/kokage/plasma-session').exists():
    assert 'kde-config-screenlocker' in packages and 'kwin-x11' in packages
    assert 'i3lock' not in packages and 'xss-lock' not in packages
    assert not (root/'config/includes.chroot/etc/pam.d/kde').exists()
    assert not (root/'config/includes.chroot/usr/lib/pam.d/kde').exists()
else:
    assert 'i3lock' in packages and 'xss-lock' in packages
assert not (root/'config/includes.chroot/etc/pam.d/i3lock').exists()
assert 'pam_start("i3lock"' in source
assert '--transfer-sleep-lock' in (root/'config/includes.chroot/usr/bin/kokage-lock-session').read_text()
print('PASS: selected locker package policy; no PAM override or authentication bypass; legacy source preserved.')

# Binary font assets are exempt from text newline rules, but remain hash-pinned.
import hashlib
fonts=json.loads((root/'design/font-sources.json').read_text())
for font in fonts['fonts']:
    path=root/'config/includes.chroot/usr/share/fonts/truetype/kokage'/font['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==font['sha256']
    assert path.stat().st_size==font['bytes']

# Existing QMP keyboard helper must send real qcodes for local app URLs/paths.
from types import SimpleNamespace
from vm_checks import QMP
keys=[]
fake=SimpleNamespace(key=lambda value:keys.append(value), chord=lambda *value:keys.append(value))
QMP.type_text(fake, 'about:blank /tmp/a.txt')
assert ('shift','semicolon') in keys and 'slash' in keys and 'dot' in keys
