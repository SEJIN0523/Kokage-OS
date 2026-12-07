"""Offline PE signature inventory; does not claim firmware trust/boot success."""
import json
from pathlib import Path
import subprocess
import sys
root=Path(sys.argv[1]);files=sorted(root.rglob('*.efi'))+sorted(root.glob('live/vmlinuz*'))
records=[]
for path in files:
    proc=subprocess.run(['sbverify','--list',str(path)],capture_output=True,text=True,timeout=10)
    output=proc.stdout+proc.stderr
    records.append({'path':str(path.relative_to(root)),'signature_present':'signature 1' in output,
                    'inspection':output.strip(),'exit_code':proc.returncode})
print(json.dumps({'status':'NOT TESTED: Secure Boot enabled firmware chain',
    'scope':'offline signature inventory only; presence is not trust, revocation or enrolled-key validation',
    'files':records,'missing_efi_files':not any(path.suffix.lower()=='.efi' for path in files)},indent=2))
