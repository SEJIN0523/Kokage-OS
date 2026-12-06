"""One-shot CI session identity. Never keeps a process running."""
import json
import os
from pathlib import Path
import time
record={'uid':os.getuid(),'pid':os.getpid(),'session':os.environ.get('XDG_SESSION_ID'),
        'display':os.environ.get('DISPLAY'),'monotonic':time.monotonic()}
Path('/run/kokage-ci/diagnostic-session.json').write_text(json.dumps(record))
