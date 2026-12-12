"""Stage the Files viewer inside kokage-desktop, without a second theme engine."""
from pathlib import Path
import shutil
import sys

def install(root):
    here = Path(__file__).resolve().parent
    dest = root / 'usr/lib/kokage-collections'
    dest.mkdir(parents=True, exist_ok=True)
    for name in ('files.py', 'preview.py'):
        shutil.copyfile(here / name, dest / name)
    launcher = root / 'usr/bin/kokage-files-preview'
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text('#!/bin/sh\nexec /usr/bin/python3 -E -s /usr/lib/kokage-collections/files.py "$@"\n')
    launcher.chmod(0o755)
    desktop = root / 'usr/share/applications/kokage-files-preview.desktop'
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text("""[Desktop Entry]
Type=Application
Name=Kokage Files
Name[ko]=Kokage 파일 미리보기
Comment[ko]=폴더와 사진을 살펴보고 파일 관리자에서 작업합니다
Exec=kokage-files-preview
Icon=system-file-manager
Categories=Utility;Viewer;
Terminal=false
""")

if __name__ == '__main__':
    install(Path(sys.argv[1]))
