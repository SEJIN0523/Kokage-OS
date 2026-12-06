#!/usr/bin/python3
"""First-login XDG bookmarks. Preserve existing files; never execute their text."""
import os
from pathlib import Path
import subprocess


def initialize(home):
    config = Path(os.environ.get('XDG_CONFIG_HOME') or home / '.config')
    # Migrate only our old pinned ID; keep the user's panel geometry/apps.
    panels=config/'plasma-org.kde.plasma.desktop-appletsrc'
    if panels.exists():
        old=panels.read_text(encoding='utf-8')
        new=old.replace('applications:kokage-files.desktop','applications:pcmanfm-qt.desktop')
        if old!=new:
            backup=panels.with_suffix('.kokage-file-id-backup')
            if not backup.exists():backup.write_bytes(panels.read_bytes())
            temporary=panels.with_suffix('.kokage-file-id-new')
            temporary.write_text(new,encoding='utf-8');temporary.replace(panels)
    directories = config / 'user-dirs.dirs'
    if not directories.exists():
        subprocess.run(['xdg-user-dirs-update'], timeout=8, check=True)
    values = {'XDG_DOCUMENTS_DIR': '문서', 'XDG_DOWNLOAD_DIR': '다운로드',
              'XDG_PICTURES_DIR': '사진', 'XDG_MUSIC_DIR': '음악', 'XDG_VIDEOS_DIR': '동영상'}
    found = {}
    for line in directories.read_text(encoding='utf-8').splitlines():
        key, separator, value = line.partition('=')
        if separator and key in values and value.startswith('"') and value.endswith('"'):
            folder = Path(value[1:-1].replace('$HOME', str(home)))
            if folder.is_absolute() and folder != home and folder.is_dir():
                found[key] = folder
    bookmarks = config / 'gtk-3.0/bookmarks'
    bookmarks.parent.mkdir(parents=True, exist_ok=True)
    if not bookmarks.exists():
        try:
            with bookmarks.open('x', encoding='utf-8', newline='\n') as stream:
                for key, folder in found.items():
                    stream.write(folder.as_uri() + ' ' + values[key] + '\n')
        except FileExistsError:
            pass


if __name__ == '__main__':
    try:
        initialize(Path.home())
    except (OSError, ValueError, subprocess.SubprocessError):
        pass  # Optional defaults must never prevent session startup.
