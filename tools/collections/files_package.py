"""Build a Files-only companion for the exact integrated test candidate."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

desktop=Path(sys.argv[1]).resolve()
out=desktop.parent
version=subprocess.check_output(['dpkg-deb','-f',str(desktop),'Version'],text=True).strip()
assert version.startswith('1.0.11+studio.')
preview=next((out.parent/'collections').glob('kokage-collections-preview_*.deb'))
with tempfile.TemporaryDirectory() as td:
    trial=Path(td)/'trial'
    pkg=Path(td)/'files'
    subprocess.run(['dpkg-deb','-x',str(preview),str(trial)],check=True)
    for rel in ('usr/lib/kokage-collections','usr/share/kokage-collections',
                'usr/bin/kokage-files-preview','usr/share/applications/kokage-files-preview.desktop'):
        src=trial/rel
        dst=pkg/rel
        dst.parent.mkdir(parents=True,exist_ok=True)
        (shutil.copytree if src.is_dir() else shutil.copy2)(src,dst)
    (pkg/'DEBIAN').mkdir()
    (pkg/'DEBIAN/control').write_text(f"""Package: kokage-files-preview
Version: {version}
Architecture: all
Maintainer: Kokage local preview <noreply@localhost>
Depends: kokage-desktop (= {version}), python3-pyqt6, libqt6svg6, qt6-svg-plugins, pcmanfm-qt
Conflicts: kokage-collections-preview
Section: x11
Priority: optional
Description: Optional read-only Kokage Files for the matching Studio candidate
""")
    subprocess.run(['dpkg-deb','--root-owner-group','--build',str(pkg),str(out)],check=True)
