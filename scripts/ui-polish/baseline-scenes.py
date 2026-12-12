"""Capture unmodified 1.0.11 PCManFM chrome under the same Debian SDK.
Old outcomes are recorded, not silently asserted equivalent to the candidate.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

scale=int(os.environ['QT_SCALE_FACTOR'])
root=Path(__file__).resolve().parents[2]
out=root/f'artifacts/ui-polish/before/{scale}x';out.mkdir(parents=True,exist_ok=True)
home=Path(tempfile.mkdtemp(prefix='kokage-ui-before-'))
runtime=home/'runtime';runtime.mkdir(mode=0o700)
os.environ.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),XDG_DATA_HOME=str(home/'.local/share'),XDG_STATE_HOME=str(home/'.local/state'),XDG_RUNTIME_DIR=str(runtime))
dataset=home/'문서 QA';dataset.mkdir()
(dataset/'한글 원본.txt').write_bytes('Kokage 파일 검증\n'.encode()*100)
(dataset/'공백 이름').mkdir();(dataset/'공백 이름'/'한글 테스트.txt').write_text('selection preservation')
(dataset/'long 한국어 파일 이름.txt').write_text('long')
subprocess.run(['python3','-c',"import sys;sys.path.insert(0,'/usr/lib/kokage');import azure;from pathlib import Path;azure.apply('light',Path.home(),defaults=True,backend='kwin')"],check=True)
wm=subprocess.Popen(['openbox'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
log=(out/'process.log').open('wb')
process=subprocess.Popen(['pcmanfm-qt','--profile=lxqt','--new-window',str(dataset)],env=os.environ|{'LD_PRELOAD':'/tmp/kokage-inspect.so','KOKAGE_QA_DIR':str(out)},stdout=log,stderr=subprocess.STDOUT)
serial=0;captures=[]
def request(command='snapshot',**kw):
    global serial
    serial+=1
    temp=out/'request.tmp';temp.write_text(json.dumps({'id':serial,'command':command}|kw));temp.replace(out/'request.json')
    reply=out/f'response-{serial}.json';deadline=time.monotonic()+12
    while time.monotonic()<deadline:
        try:return json.loads(reply.read_text())
        except (FileNotFoundError,json.JSONDecodeError):time.sleep(.12)
    raise AssertionError('baseline observer did not reply')
try:
    deadline=time.monotonic()+12
    while not (data:=request())['windows']:
        if time.monotonic()>deadline:raise AssertionError('baseline window absent')
    main=next(w for w in data['windows'] if w['class'].endswith('MainWindow'))
    subprocess.run(['xdotool','windowactivate','--sync',main['native_id']],check=True)
    request('resize',width=960,height=640)
    for mode in ['light','dark','light']:
        subprocess.run(['kokage-azure',mode],check=True,stdout=subprocess.DEVNULL)
        deadline=time.monotonic()+12
        while True:
            data=request()
            if data['theme_variant']==mode and data['theme_family']=='azure':break
            if time.monotonic()>deadline:raise AssertionError('baseline theme marker not applied')
        main=next(w for w in data['windows'] if w['class'].endswith('MainWindow'))
        assert main['geometry'][2:]==[960,640] and main['available'][2:]==[1440,900] and main['dpr']==scale,main
        # Header design differs before polish; compare folder Base only here.
        surfaces=[w['surface'] for w in data['widgets'] if w.get('surface_kind')=='file-base']
        assert surfaces,'baseline real file viewport absent'
        captures.append({'mode':mode,'windows':data['windows'],'file_base':surfaces,'qt':data['qt'],'qpa':data['qpa']})
        print('BASELINE_REAL_FILE_ROI',json.dumps({'mode':mode,'scale':scale,'base_sha':'0be095c43f5c15585ffc5bc59e9115c44c3f668b','result':[s['pass'] for s in surfaces],'actual':[s['actual_center'] for s in surfaces]}),flush=True)
    (out/'manifest.json').write_text(json.dumps({'source_type':'real-app; Debian SDK/Openbox, not installed Kokage VM','package_baseline':'1.0.11','base_sha':'0be095c43f5c15585ffc5bc59e9115c44c3f668b','captures':captures},ensure_ascii=False,indent=2))
finally:
    process.terminate();process.wait(timeout=5);wm.terminate();wm.wait(timeout=5)
