"""The display-only patch must leave authentication and unknown versions intact."""
import importlib.util
from pathlib import Path
import tempfile

source=Path(__file__).resolve().parents[1]/'config/includes.chroot/usr/lib/kokage/refresh-breeze-display.py'
spec=importlib.util.spec_from_file_location('display',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);path=root/module.RELATIVE;path.parent.mkdir(parents=True)
    prefix=b'// upstream license\nauthenticator.startAuthenticating();\nDropShadow {\n    id: clockShadow\n'
    suffix=b'\nBehavior on opacity {}\n}\n// PAM and original session code canary\n'
    original=prefix+module.OLD+suffix;path.write_bytes(original)
    assert module.refresh(root)['status']=='APPLIED'
    updated=path.read_bytes();assert updated==prefix+module.NEW+suffix
    assert module.refresh(root)['status']=='ALREADY APPLIED' and path.read_bytes()==updated
    future=prefix+module.OLD.replace(b'radius: 6',b'radius: 9')+suffix;path.write_bytes(future)
    assert module.refresh(root)['status']=='SKIPPED' and path.read_bytes()==future
print('PASS: display-only change, idempotence, authentication byte preservation, and unknown upstream fallback')
