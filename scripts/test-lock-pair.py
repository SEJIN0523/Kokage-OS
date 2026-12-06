"""Offline safety contract: first collector failure forbids the second VM."""
import importlib.util
import json
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

script=Path(__file__).with_name('compare-lock-pair.py').resolve()
for first_collection,expected_calls in (('FAIL',1),('PASS',2)):
    calls=[]
    def fake_validate(*args):
        calls.append(str(args[0]))
        return {'collection':first_collection}
    loader=SimpleNamespace(exec_module=lambda module:None)
    original=Path.cwd()
    with tempfile.TemporaryDirectory() as directory:
        try:
            os.chdir(directory)
            with patch.dict(os.environ,GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',RUNNER_TEMP=directory), \
                 patch.object(importlib.util,'spec_from_file_location',return_value=SimpleNamespace(loader=loader)), \
                 patch.object(importlib.util,'module_from_spec',return_value=SimpleNamespace(validate=fake_validate)):
                try:runpy.run_path(str(script),run_name='__main__')
                except SystemExit as exc:assert exc.code==1  # No fabricated authentication PASS.
            rows=json.loads(Path('artifacts/comparison/comparison-results.json').read_text())
            assert len(calls)==expected_calls
            if first_collection=='FAIL':assert rows[1]['status']=='SKIPPED'
        finally:os.chdir(original)
print('PASS: collector failure => one call only; successful collection allows the pair; no fake auth PASS. No VM or Actions run.')
