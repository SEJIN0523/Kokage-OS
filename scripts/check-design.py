"""Token, vector and native-adapter invariants; no screenshots are fabricated."""
from pathlib import Path
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
tokens=json.loads((root/'design/azure.tokens.json').read_text())
assert tokens['brand']=='#5195E1'
assert len(tokens['semantic'])>=5
assets=root/'config/includes.chroot/usr/share'
tracked=[p for p in assets.rglob('*') if p.is_file() and p.suffix in ('.svg','.qss','.json','.css','.themerc')]
before={p:p.read_bytes() for p in tracked}
subprocess.run([sys.executable,str(root/'scripts/generate-azure.py')],check=True)
assert all(p.read_bytes()==data for p,data in before.items()), 'Generated assets drift from tokens/source'
for p in (root/'design').glob('*comparison.svg'): ET.parse(p)
assert len(list((assets/'kokage/azure/candidates').glob('*.svg')))==3
boot=(assets/'plymouth/themes/kokage/kokage.script').read_text()
assert 'SetUpdateStatusFunction' in boot and 'SetBootProgressFunction' not in boot and 'SetRefreshFunction' not in boot
print('PASS: token generation, 3 logo candidates, semantic icons, event-only boot status')
