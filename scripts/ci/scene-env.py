"""CI only: inspect an allowlist, never dump arbitrary process environments."""
import base64
import json
from pathlib import Path
record={}
for process in Path('/proc').glob('[0-9]*'):
    try:
        if (process/'comm').read_text().strip()!='lxqt-runner':continue
        environment=dict(item.split(b'=',1) for item in (process/'environ').read_bytes().split(b'\0') if b'=' in item)
        record={key:environment.get(key.encode(),b'<unset>').decode(errors='replace') for key in ('PATH','DISPLAY','QT_IM_MODULE','XDG_CURRENT_DESKTOP')}
        break
    except (OSError,ValueError):continue
path=Path('/usr/share/applications/lxqt-config.desktop')
record['launcher_exec']=[line for line in path.read_text().splitlines() if line.startswith(('Exec=','TryExec=','Path=','DBusActivatable='))]
record['binary_mode']=oct(Path('/usr/bin/lxqt-config').stat().st_mode & 0o777)
print('KOKAGE_SCENE_ENV '+base64.b64encode(json.dumps(record).encode()).decode(),flush=True)
