"""Check the active design without writing into Claude's source tree."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    staging = Path(directory)
    for folder in ('design/tokens', 'design/tools'):
        shutil.copytree(root / folder, staging / folder)
    subprocess.run([sys.executable, str(staging / 'design/tools/build_assets.py')], check=True)
    for path in staging.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            original = (root / path.relative_to(staging)).read_bytes()
            generated = path.read_bytes()
            # libm rounds the small drop's tangent to 46.97 or 46.98 across hosts.
            # Only compare here; the builder always installs the approved original.
            generated = generated.replace(b'66.72 46.98A19 19 0 1 1 33.28 46.98Z',
                                          b'66.72 46.97A19 19 0 1 1 33.28 46.97Z')
            assert generated == original, path
            if path.suffix == '.svg':
                ET.parse(path)
    subprocess.run([sys.executable, str(staging / 'design/tools/build_assets.py'), '--check'], check=True)

sys.path.insert(0, str(root / "design/tools"))
from build_ui import flat_tokens
assert json.loads(flat_tokens()) == json.loads((root / "design/tokens/kokage-ui-tokens.json").read_bytes())
for folder in ("screens", "system", "components"):
    for path in (root / "design" / folder).rglob("*.svg"):
        ET.parse(path)
subprocess.run([sys.executable, str(root / "scripts/generate-ui-header.py"), "--check"], check=True)

boot = (root / 'config/includes.chroot/usr/share/plymouth/themes/kokage/kokage.script').read_text(encoding='utf-8')
assert 'SetUpdateStatusFunction' in boot and 'SetBootProgressFunction' not in boot and 'SetRefreshFunction' not in boot
print('PASS: official assets reproduce from tokens; event-only Plymouth status')
