"""Add the two reviewed themes to a private desktop package staging tree."""
import json
from pathlib import Path
import shutil
import sys

def assets(share):
    for title in ('Lumen','Shizuku'):
        for mode in ('Light','Dark'):
            name=f'Kokage-{title}-{mode}'
            slug=f'{title.lower()}-{mode.lower()}'
            for part in (f'icons/{name}',f'lxqt/themes/{name.lower()}',f'fcitx5/themes/{name}',f'themes/{name}'):
                folder=share/part
                assert folder.is_dir(), folder
                for path in folder.rglob('*'):
                    if path.is_file():
                        yield path
            for part in (f'backgrounds/kokage/{slug}.png', f'kokage/azure/lock-{slug}.png',
                         f'color-schemes/Kokage{title}{mode}.colors', f'lxqt/palettes/{name}.conf',
                         f'org.kde.syntax-highlighting/themes/{name.lower()}.theme',
                         f'qtermwidget6/color-schemes/Kokage{title}{mode}.colorscheme'):
                yield share/part

if __name__=='__main__':
    stage,includes,manifest=map(Path,sys.argv[1:])
    share=stage/'usr/share'
    files={Path('usr/share')/p.relative_to(share):p for p in assets(share)}
    files[Path('usr/lib/kokage/azure.py')]=Path('config/includes.chroot/usr/lib/kokage/azure.py')
    files[Path('usr/share/kokage/design/kokage-themes.json')]=Path('design/tokens/kokage-themes.json')
    for rel,src in files.items():
        dst=includes/rel
        if not src.is_file() or src.is_symlink() or dst.is_symlink():
            raise RuntimeError(rel)
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src,dst)
        dst.chmod(0o755 if rel.suffix=='.py' else 0o644)
    manifest.write_text(json.dumps(sorted(map(str,files))))
