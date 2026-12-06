"""CI only: compare stock appearance on the identical Alpha package set."""
from pathlib import Path
import shutil

bundle = Path('/run/kokage-ci')
assert (bundle / 'stock-profile').exists(), 'Explicit CI fixture required'
assert (bundle / 'stock-panel.conf').is_file()
for home in (Path('/etc/skel'), Path('/home/live'), Path('/home/tester')):
    if not home.exists():
        continue
    for relative in ('lxqt/lxqt.conf', 'openbox/rc.xml', 'pcmanfm-qt/lxqt/settings.conf',
                     'gtk-3.0/settings.ini', 'qterminal.org/qterminal.ini', 'kokage/azure.json'):
        (home / '.config' / relative).unlink(missing_ok=True)
    panel = home / '.config/lxqt/panel.conf'
    panel.parent.mkdir(parents=True, exist_ok=True)
    if home == Path('/etc/skel'):
        shutil.copyfile(bundle / 'stock-panel.conf', panel)
    else:
        # Keep an existing user's ownership when refreshing this CI-only file.
        panel.write_bytes((bundle / 'stock-panel.conf').read_bytes())
