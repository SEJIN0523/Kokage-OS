"""Protect existing bookmarks and parse XDG paths as data, never shell code."""
import importlib.util
import os
from pathlib import Path
import tempfile

path=Path('config/includes.chroot/usr/lib/kokage/files-defaults.py')
spec=importlib.util.spec_from_file_location('files_defaults',path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
previous=os.environ.get('XDG_CONFIG_HOME')
try:
    with tempfile.TemporaryDirectory() as folder:
        home=Path(folder);config=home/'.config';config.mkdir()
        os.environ['XDG_CONFIG_HOME']=str(config)
        documents=home/'한글 문서';documents.mkdir()
        (config/'user-dirs.dirs').write_text('XDG_DOCUMENTS_DIR="$HOME/한글 문서"\nXDG_DOWNLOAD_DIR="$(touch should-not-exist)"\n',encoding='utf-8')
        module.initialize(home)
        bookmark=config/'gtk-3.0/bookmarks'
        assert bookmark.read_text(encoding='utf-8')==documents.as_uri()+' 문서\n'
        bookmark.write_text('keep user bookmarks\n',encoding='utf-8')
        module.initialize(home)
        assert bookmark.read_text()=='keep user bookmarks\n'
        panel=config/'plasma-org.kde.plasma.desktop-appletsrc'
        panel.write_text('[User]\ncustom=keep\nlaunchers=applications:kokage-files.desktop,applications:firefox-esr.desktop\n',encoding='utf-8')
        module.initialize(home)
        assert 'applications:pcmanfm-qt.desktop' in panel.read_text() and 'custom=keep' in panel.read_text()
        assert 'applications:kokage-files.desktop' in panel.with_suffix('.kokage-file-id-backup').read_text()
        assert not (home/'should-not-exist').exists()
        os.environ['XDG_CONFIG_HOME']=''
        module.initialize(home)
        assert bookmark.read_text()=='keep user bookmarks\n'
finally:
    if previous is None:os.environ.pop('XDG_CONFIG_HOME',None)
    else:os.environ['XDG_CONFIG_HOME']=previous
print('PASS: Korean XDG bookmarks, no shell evaluation, existing bookmarks preserved')
