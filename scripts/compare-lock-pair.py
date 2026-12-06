"""Exactly one sequential comparison, no retries, no ISO build."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile

if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('RUNNER_ENVIRONMENT')!='github-hosted':
    raise SystemExit('Disposable standard GitHub runner only')
spec=importlib.util.spec_from_file_location('install_smoke',Path(__file__).with_name('install-smoke.py'))
installer=importlib.util.module_from_spec(spec);spec.loader.exec_module(installer)
results=[];root=Path('artifacts/comparison').resolve();root.mkdir(parents=True,exist_ok=True)
for profile in ('phase3','candidate'):
    output=root/profile;output.mkdir(exist_ok=True)
    if results and results[0].get('collection')!='PASS':
        results.append({'profile':profile,'status':'SKIPPED','reason':'First environment collection/install incomplete; no second environment'})
        break
    try:
        with tempfile.TemporaryDirectory(prefix='kokage-lock-pair-',dir=os.environ['RUNNER_TEMP']) as temp:
            record=installer.validate(Path('artifacts',profile,'kokage-amd64.iso').resolve(),output,'bios',Path(temp),1800,True,Path('artifacts/ci-bundle').resolve())
        record['profile']=profile;results.append(record)
    except Exception as exc:
        results.append({'profile':profile,'collection':'FAIL','error':type(exc).__name__+': '+str(exc)})
    (root/'comparison-results.json').write_text(json.dumps(results,indent=2)+'\n')
(root/'comparison-results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2),flush=True)
required=('disk_boot','graphical_login','lock_request','wrong_password_rejection','unlock_authentication','original_session_return','collection')
passed=len(results)==2 and all(all(row.get(k)=='PASS' for k in required) and row.get('lock_presentation')=='PASS_OBSERVED' for row in results)
raise SystemExit(0 if passed else 1)
