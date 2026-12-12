"""Alternated warm-filesystem native launch/PSS samples; no QA observer injected."""
from pathlib import Path
import csv
import json
import os
import statistics
import subprocess
import tempfile
import time

root=Path(__file__).resolve().parents[2]
out=root/'artifacts/ui-polish/package'
base=Path('/tmp/kokage-performance-base')
packages=list((root/'artifacts/baseline-build').rglob('kokage-desktop_*.deb'))
assert len(packages)==1
subprocess.run(['dpkg-deb','-x',str(packages[0]),str(base)],check=True)
work=Path(tempfile.mkdtemp(prefix='kokage-perf-'))
plugins={}
for label,library in [('before',base/'usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so'),('after',root/'native/kokage-style/libkokage.so')]:
    folder=work/label/'plugins/styles';folder.mkdir(parents=True)
    (folder/'libkokage.so').write_bytes(library.read_bytes());plugins[label]=folder.parent
rows=[]
wm=subprocess.Popen(['openbox'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for app in ['control','pcmanfm']:
        for repeat in range(5):
            for label in (['before','after'] if repeat%2==0 else ['after','before']):
                home=work/f'{app}-{repeat}-{label}';home.mkdir()
                env=os.environ|{'HOME':str(home),'XDG_CONFIG_HOME':str(home/'.config'),'QT_PLUGIN_PATH':str(plugins[label]),'QT_STYLE_OVERRIDE':'Kokage','QT_QPA_PLATFORMTHEME':'','QT_SCALE_FACTOR':'1','LANG':'C.UTF-8'}
                if app=='control':
                    binary=base/'usr/bin/kokage-control' if label=='before' else root/'native/kokage-control/kokage-control'
                    cmd=[str(binary),'--page','apps','--sample-data',str(root/'design/screens/control-center/sample-data')]
                else:cmd=['pcmanfm-qt','--profile',home.name,'--new-window',str(home)]
                start=time.monotonic()
                with subprocess.Popen(cmd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
                    try:
                        while True:
                            result=subprocess.run(['xdotool','search','--onlyvisible','--pid',str(proc.pid)],capture_output=True)
                            if result.returncode==0:break
                            if proc.poll() is not None or time.monotonic()-start>10:raise RuntimeError(f'{app}/{label}: no visible window')
                            time.sleep(.01)
                        visible=(time.monotonic()-start)*1000
                        time.sleep(1)
                        lines=Path(f'/proc/{proc.pid}/smaps_rollup').read_text().splitlines()
                        pss=int(next(line.split()[1] for line in lines if line.startswith('Pss:')))
                        rows.append({'app':app,'variant':label,'repeat':repeat,'visible_ms':round(visible,2),'pss_kib':pss})
                    finally:
                        proc.terminate()
                        try:proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:proc.kill();proc.wait()
    out.mkdir(parents=True,exist_ok=True)
    with (out/'performance.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary={}
    for app in ['control','pcmanfm']:
        summary[app]={label:{k:statistics.median(r[k] for r in rows if r['app']==app and r['variant']==label) for k in ['visible_ms','pss_kib']} for label in ['before','after']}
    (out/'performance.json').write_text(json.dumps({'samples':rows,'medians':summary,'scope':'Debian13 Xvfb/Openbox; 5 fresh processes per variant; warm filesystem; default Qt palette; no full-session or energy inference'},indent=2))
    print('NATIVE_PERFORMANCE',json.dumps(summary),flush=True)
finally:
    wm.terminate();wm.wait(timeout=5)
