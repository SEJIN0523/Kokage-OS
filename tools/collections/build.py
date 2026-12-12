"""Build an additive Debian 13 trial from a previously extracted Kokage desktop package."""
import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('base', type=Path, help='Directory containing extracted usr/share/kokage')
parser.add_argument('output', type=Path)
args = parser.parse_args()
base = args.base.resolve()
dest = args.output.resolve()
dest.mkdir(parents=True,exist_ok=True)
source = base / 'usr/share'
assert (source/'kokage/kwin-session').exists()
with TemporaryDirectory() as td:
    work = Path(td)
    share = work/'stage/usr/share'
    assets = work/'assets'
    for directory in ('lxqt/palettes','kokage/azure','org.kde.syntax-highlighting/themes',
                      'color-schemes','qtermwidget6/color-schemes'):
        (share/directory).mkdir(parents=True,exist_ok=True)
    def copy(old,new):
        new.parent.mkdir(parents=True,exist_ok=True)
        if old.is_dir():
            shutil.copytree(old,new,dirs_exist_ok=True)
        else:
            shutil.copyfile(old,new)
    for mode in ('Light','Dark'):
        name = 'Kokage-Azure-'+mode
        copy(source/'icons'/name,assets/'icons'/name)
        copy(source/'fcitx5/themes'/name,assets/'fcitx5'/name)
        copy(source/'lxqt/themes'/name.lower(),assets/'lxqt'/name.lower())
        copy(source/'lxqt/palettes'/(name+'.conf'),assets/'lxqt/palettes'/(name+'.conf'))
        copy(source/f'color-schemes/KokageAzure{mode}.colors',assets/f'kwin/KokageAzure{mode}.colors')
        copy(source/f'backgrounds/kokage-azure/azure-{mode.lower()}.svg',assets/f'wallpapers/kokage-dapple-{mode.lower()}.svg')
        term=f'qtermwidget6/color-schemes/KokageAzure{mode}.colorscheme'
        copy(source/term,share/term)
    copy(ROOT/'themes/collections',assets/'collections')
    stage = runpy.run_path(str(ROOT/'scripts/stage-design.py'))['install_families']
    stage.__globals__['THEMES'] = assets
    stage(work/'stage',json.loads((ROOT/'design/tokens/kokage-tokens.json').read_bytes()))
    pkg = work/'pkg'
    for src in share.rglob('*'):
        rel=src.relative_to(share)
        if not src.is_file() or not any(x in str(rel).lower() for x in ('shizuku','lumen')):
            continue
        if rel.suffix == '.svg' and str(rel).startswith('backgrounds/'):
            continue
        if (source/rel).exists():
            raise SystemExit('Would replace system file: '+str(rel))
        copy(src,pkg/'usr/share'/rel)
    for file in ('kokage-tokens.json','kokage-themes.json'):
        copy(ROOT/'design/tokens'/file,pkg/'usr/share/kokage-collections/design'/file)
    for file in ('azure.py','azure_kwin.py','system_profiles.py'):
        copy(ROOT/'config/includes.chroot/usr/lib/kokage'/file,pkg/'usr/lib/kokage-collections'/file)
    for file in ('preview.py','files.py'):
        copy(HERE/file,pkg/'usr/lib/kokage-collections'/file)
    for name,script,title,icon in [('kokage-themes-preview','preview.py','Kokage 테마 미리보기','preferences-system'),
                                    ('kokage-files-preview','files.py','Kokage 파일 미리보기','system-file-manager')]:
        exe = pkg/'usr/bin'/name
        exe.parent.mkdir(parents=True,exist_ok=True)
        exe.write_text('#!/bin/sh\nexec /usr/bin/python3 -E -s /usr/lib/kokage-collections/'+script+' "$@"\n')
        exe.chmod(0o755)
        desktop = pkg/'usr/share/applications'/(name+'.desktop')
        desktop.parent.mkdir(parents=True,exist_ok=True)
        desktop.write_text(f'[Desktop Entry]\nType=Application\nName={title}\nExec={name}\nIcon={icon}\nCategories=System;Utility;\nTerminal=false\n')
    for path in pkg.rglob('*'):
        if path.is_file() and (base/path.relative_to(pkg)).exists():
            raise RuntimeError('overlap: '+str(path))
    control=pkg/'DEBIAN/control'
    control.parent.mkdir()
    control.write_text('''Package: kokage-collections-preview
Version: 0.1.0~preview3
Architecture: all
Maintainer: Kokage local preview <noreply@localhost>
Depends: kokage-desktop (>= 1.0.11), python3, python3-pyqt6, libqt6svg6, qt6-svg-plugins, pcmanfm-qt
Section: x11
Priority: optional
Description: Kokage Lumen and Shizuku, local evaluation
 Optional per-user theme selector and read-only Files browser.
''')
    subprocess.run(['dpkg-deb','--root-owner-group','-Zxz','-z4','--build',str(pkg),str(dest)],check=True)
