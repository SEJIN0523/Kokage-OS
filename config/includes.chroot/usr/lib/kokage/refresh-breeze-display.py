#!/usr/bin/python3
"""Adjust only the stock clock shadow. Never copy or fork authentication code.

The installed Debian file stays the update source. After a package update,
reapply only a recognized display block; unknown upstream changes are left
intact. No PAM, timers, signals, session state or password handling is changed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import tempfile

RELATIVE=Path('usr/share/plasma/look-and-feel/org.kde.breeze.desktop/contents/lockscreen/LockScreenUi.qml')
OLD=b'''            radius: 6
            samples: 14
            spread: 0.3
            color : "black" // shadows should always be black'''
NEW=b'''            radius: 3
            samples: 8
            spread: 0
            color: Kirigami.Theme.backgroundColor.hslLightness > 0.5 ? "transparent" : "#33000000" // Kokage: display-only clock shadow'''


def refresh(root=Path('/')):
    path=root/RELATIVE
    if not path.is_file() or path.is_symlink():return {'status':'SKIPPED','reason':'upstream display file unavailable'}
    original=path.read_bytes()
    start=original.find(b'id: clockShadow')
    end=original.find(b'Behavior on opacity',start)
    if start<0 or end<0:return {'status':'SKIPPED','reason':'unrecognized upstream clock layout; kept original'}
    block=original[start:end]
    if NEW in block:return {'status':'ALREADY APPLIED'}
    if block.count(OLD)!=1 or original.count(OLD)!=1:
        return {'status':'SKIPPED','reason':'upstream shadow changed; kept current Debian version'}
    updated=original[:start]+block.replace(OLD,NEW,1)+original[end:]
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
        stream.write(updated);temporary=Path(stream.name)
    try:
        temporary.chmod(stat.S_IMODE(path.stat().st_mode));temporary.replace(path)
    finally:temporary.unlink(missing_ok=True)
    return {'status':'APPLIED','scope':'only four clock-shadow display properties',
            'before_sha256':hashlib.sha256(original).hexdigest(),'after_sha256':hashlib.sha256(updated).hexdigest()}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--require',action='store_true');args=parser.parse_args()
    try:result=refresh()
    except OSError as error:result={'status':'SKIPPED','reason':type(error).__name__+'; kept upstream display'}
    print(json.dumps(result))
    if args.require and result['status']=='SKIPPED':raise SystemExit(1)
