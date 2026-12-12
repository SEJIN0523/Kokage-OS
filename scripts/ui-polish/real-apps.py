"""Actual Debian Qt apps, temporary profiles, original screenshots + JSON evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from PIL import Image
import subprocess
import tempfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--scale',type=int,required=True)
parser.add_argument('--tag',default='')
args=parser.parse_args()
SCALE=args.scale
OUT = (ROOT / f'artifacts/ui-polish/debian/{args.tag}{SCALE}x').resolve()
OUT.mkdir(parents=True, exist_ok=True)
HOME = Path(tempfile.mkdtemp(prefix='kokage-ui-profile-'))
assert HOME.is_relative_to(Path('/tmp'))
os.environ.update(HOME=str(HOME), XDG_CONFIG_HOME=str(HOME/'.config'),
                  XDG_DATA_HOME=str(HOME/'.local/share'), XDG_STATE_HOME=str(HOME/'.local/state'))
(HOME/'runtime').mkdir(mode=0o700)
os.environ['XDG_RUNTIME_DIR'] = str(HOME/'runtime')
RESULT = {'environment':'ENV-DEBIAN; Xvfb/Openbox, not full Kokage VM', 'scale':SCALE,
          'git_sha':os.environ['KOKAGE_SOURCE_SHA'],
          'checks':{},'captures':[], 'not_tested':['real volume hardware','full Kokage VM','MacBook','APT upgrade/rollback','IME/session authentication']}
PROCESSES=[]

def run(args, **kwargs):
    return subprocess.run(args,check=True,capture_output=True,timeout=20,**kwargs)

def wait(fn, seconds=12):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            result=fn()
            if result:return result
        except (FileNotFoundError,json.JSONDecodeError):pass
        time.sleep(.12)
    raise AssertionError('condition not reached')

def key(value):
    run(['xdotool','key','--clearmodifiers',value]);time.sleep(.16)

def paste(value):
    subprocess.run(['xclip','-selection','clipboard','-i'],input=str(value).encode(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,check=True);key('ctrl+v')

def navigate(path):
    key('ctrl+l');key('ctrl+a');files.input(str(path));key('Return')
    wait(lambda:any(Path(path).name in w['title'] for w in files.snapshot('navigation-wait')['windows']))

def theme(mode, family='azure', initial=False):
    if initial:
        # Existing applier, startup-default path avoids spawning another file manager.
        run(['python3','-c',"import sys;sys.path.insert(0,'/usr/lib/kokage');import azure;from pathlib import Path;azure.apply(sys.argv[1],Path.home(),defaults=True,backend='kwin',family=sys.argv[2])",mode,family])
    else:run(['kokage-azure',mode,'--theme',family])

class App:
    def __init__(self,name,args):
        self.name=name;self.serial=0
        self.expected_folder=Path(args[-1]).name if name.startswith('pcmanfm') else None
        self.expected_tabs=1;self.expected_tab_names=None;self.expected_tab_index=None;self.expected_selection=None
        self.folder=OUT/name;self.folder.mkdir(exist_ok=True)
        env=os.environ|{'LD_PRELOAD':'/tmp/kokage-inspect.so','KOKAGE_QA_DIR':str(self.folder)}
        self.log=(self.folder/'process.log').open('wb')
        self.proc=subprocess.Popen(args,env=env,stdout=self.log,stderr=subprocess.STDOUT);PROCESSES.append(self.proc)
        state=wait(lambda:(data if data.get('windows') else None) if (data:=self.snapshot('startup')) else None)
        main=next((w for w in state['windows'] if w['class'].endswith('MainWindow')),state['windows'][0])
        run(['xdotool','windowactivate','--sync',main['native_id']])
        if name.startswith('pcmanfm'):
            self.serial+=1
            request=self.folder/'request.tmp';request.write_text(json.dumps({'id':self.serial,'command':'resize','width':960,'height':640}));request.replace(self.folder/'request.json')
            wait(lambda:(self.folder/f'response-{self.serial}.json').exists())
    def snapshot(self,label):
        self.serial+=1
        request={'id':self.serial,'command':'snapshot'}
        temporary=self.folder/'request.tmp';temporary.write_text(json.dumps(request));temporary.replace(self.folder/'request.json')
        reply=self.folder/f'response-{self.serial}.json'
        data=wait(lambda:json.loads(reply.read_text()))
        data['label']=label
        (self.folder/f'{label}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
        RESULT['captures'].append({'app':self.name,'label':label,'qt':data['qt'],'qpa':data['qpa'],'windows':data['windows']})
        return data
    def input(self,value):
        self.serial+=1
        request = self.folder/'request.tmp'
        request.write_text(json.dumps({'id':self.serial,'command':'input','value':value}))
        request.replace(self.folder/'request.json')
        wait(lambda:(self.folder/f'response-{self.serial}.json').exists())
    def focus_scroll(self):
        self.serial+=1
        request=self.folder/'request.tmp';request.write_text(json.dumps({'id':self.serial,'command':'focus-scroll'}));request.replace(self.folder/'request.json')
        wait(lambda:(self.folder/f'response-{self.serial}.json').exists())
    def action(self,name):
        self.serial+=1
        (self.folder/'request.json').write_text(json.dumps({'id':self.serial,'command':'action','name':name}))
        wait(lambda:(self.folder/f'response-{self.serial}.json').exists());time.sleep(.25)
    def close(self):
        self.proc.terminate();self.proc.wait(timeout=5)

try:
    wm=subprocess.Popen(['openbox'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);PROCESSES.append(wm)
    theme('light',initial=True)
    dataset=HOME/'문서 QA';dataset.mkdir()
    original=dataset/'한글 원본.txt';original.write_bytes('Kokage 파일 검증\n'.encode()*100)
    (dataset/'공백 이름').mkdir()
    (dataset/'공백 이름'/'한글 테스트.txt').write_text('selection preservation')
    (dataset/'long 한국어 파일 이름.txt').write_text('long')
    files=App('pcmanfm',['pcmanfm-qt','--profile=lxqt','--new-window',str(dataset)])
    def check_scene(mode,label,family='azure'):
        # Gate only on the application. Do not hide a stale sidebar by
        # waiting separately for the labels to catch up to the new palette.
        data=wait(lambda:(d if d.get('theme_family')==family and d.get('theme_variant')==mode else None) if (d:=files.snapshot(label+'-wait')) else None)
        data=files.snapshot(label)
        assert data['theme_recognized'],'actual process is not on Kokage palette'
        assert sum(a['name']=='kokageStorageOverview' for a in data['actions'])==1,'native Kokage adapter absent or duplicated'
        window=next(w for w in data['windows'] if w['class'].endswith('MainWindow'))
        assert window['available'][2:]==[1440,900],window
        assert window['dpr']==SCALE,window
        assert window['geometry'][2:]==[960,640],window
        assert any(w.get('name')=='kokageFolderTools' or w.get('object_name')=='kokageFolderTools' for w in data['widgets']), 'Folder actions not visible'
        # Check actual painted labels. The sidebar is outside the file ROI.
        places=next(w for w in data['widgets'] if w['class']=='Fm::PlacesView')
        assert places['palette']['0']['6']==data['app_palette']['0']['6'],places['palette']
        right=min(185,places['geometry'][2]-10)
        with Image.open(files.folder/window['file']) as frame:
            assert frame.size==(960*SCALE,640*SCALE)
            crop=frame.crop(tuple(v*SCALE for v in (34,110,right,300))).convert('RGB')
            rgb=bytes.fromhex(data['app_palette']['0']['6'][1:])
            pixels=sum(n for n,px in crop.getcolors(crop.width*crop.height)
                       if max(abs(a-b) for a,b in zip(px,rgb))<=52)
            assert pixels>=40*SCALE*SCALE,(label,'places text not visible',pixels)
            RESULT.setdefault('places_ink_pixels',{})[label]=pixels
            # Refresh and the two view switches are icon-only in this fixture.
            for name,rect in [('refresh',(104,3,132,30)),('views',(150,3,212,30))]:
                icon=frame.crop(tuple(v*SCALE for v in rect)).convert('RGB')
                ink=sum(n for n,px in icon.getcolors(icon.width*icon.height)
                        if max(abs(a-b) for a,b in zip(px,rgb))<=72)
                assert ink>=8*SCALE*SCALE,(label,name,'low contrast toolbar glyphs',ink)
                RESULT.setdefault('toolbar_ink_pixels',{}).setdefault(label,{})[name]=ink
        assert files.expected_folder in window['title'],window
        if files.expected_tabs>1:
            tabs=[w for w in data['widgets'] if 'tabs' in w]
            assert len(tabs)==1 and len(tabs[0]['tabs'])==files.expected_tabs and tabs[0]['current_tab']==files.expected_tab_index,tabs
            assert tabs[0]['tabs']==files.expected_tab_names,tabs
        if files.expected_selection is not None:
            selected=sorted({name for w in data['widgets'] if w['geometry'][2]>300 and w['geometry'][3]>100 for name in w.get('selected',[])})
            assert selected==files.expected_selection,selected
        checks=[w['surface'] for w in data['widgets'] if 'surface' in w]
        assert checks,'actual file viewport ROI missing'
        assert all(c['pass'] for c in checks),checks
        text=[w['text'] for w in data['widgets'] if isinstance(w.get('text'),dict)]
        assert text and all(t['pass'] for t in text),text
        return data
    # Native detailed view; record action names to avoid translating UI text.
    first=files.snapshot('actions')
    available={a['name'] for a in first['actions']}
    if 'actionDetailedView' in available:files.action('actionDetailedView')
    check_scene('light','T10-light')
    theme('dark');check_scene('dark','T11-dark')
    key('Menu');files.snapshot('T19-dark-context-menu');key('Escape')
    key('ctrl+t');navigate(dataset/'공백 이름');files.expected_folder='공백 이름'
    files.expected_tabs=2
    def selected_state():
        key('Home');key('ctrl+a')
        data=files.snapshot('T12-dark-new-tab-selected')
        selected=sorted({name for w in data['widgets'] if w['geometry'][2]>300 and w['geometry'][3]>100 for name in w.get('selected',[])})
        if not selected:return None
        files.expected_selection=selected
        tab=next(w for w in data['widgets'] if 'tabs' in w)
        files.expected_tab_names=tab['tabs'];files.expected_tab_index=tab['current_tab']
        return True
    wait(selected_state)
    for i in range(20):
        mode='light' if i%2==0 else 'dark';theme(mode);check_scene(mode,f'T07-roundtrip-{i}')
    # Preserve the existing 20 Azure transitions. Exercise both new palettes
    # in this same running process with the second tab and selection intact.
    for i in range(20):
        family=('lumen','shizuku')[(i//2)%2]
        mode=('light','dark')[i%2]
        theme(mode,family)
        check_scene(mode,f'T33-{i:02}-{family}-{mode}',family)
    RESULT['checks']['T33-collections']={'status':'PASS','transitions':20,
        'families':['lumen','shizuku'],'modes':['light','dark'],'tabs':2,'selection':True}
    print('QA_STAGE Lumen and Shizuku in PCManFM, 20 transitions PASS',flush=True)
    key('ctrl+w');files.expected_folder=dataset.name;files.expected_tabs=1;files.expected_tab_names=None;files.expected_tab_index=None;files.expected_selection=None
    theme('light');check_scene('light','T12-light-restored')
    RESULT['checks']['T10-T12-theme']={'status':'PASS','roundtrips':10,'transitions':20,'scope':'existing real PCManFM process and new tab'}
    print('QA_STAGE real PCManFM theme ROI and 20 transitions PASS',flush=True)
    # Existing native file engine, temporary paths only; verify bytes at every step.
    target=HOME/'복사 대상';target.mkdir();moved=HOME/'이동 대상';moved.mkdir()
    single=HOME/'단일 원본';single.mkdir();(single/original.name).write_bytes(original.read_bytes())
    digest=hashlib.sha256(original.read_bytes()).hexdigest()
    navigate(single)
    def select(path):
        key('Home');key('ctrl+a');key('ctrl+c')
        return path.as_uri() in run(['xclip','-selection','clipboard','-o','-target','text/uri-list'],text=True).stdout
    wait(lambda:select(single/original.name))
    navigate(target);key('ctrl+v');copied=target/original.name;wait(copied.exists)
    assert hashlib.sha256(copied.read_bytes()).hexdigest()==digest and (single/original.name).exists()
    wait(lambda:select(copied));key('ctrl+x');navigate(moved);key('ctrl+v');dest=moved/original.name
    wait(lambda:dest.exists() and not copied.exists())
    wait(lambda:select(dest));key('F2');paste('이름 변경');key('Return');renamed=moved/'이름 변경.txt';wait(renamed.exists)
    assert hashlib.sha256(renamed.read_bytes()).hexdigest()==digest
    files.snapshot('T16-rename')
    key('Menu');files.snapshot('T19-context-menu');key('Escape')
    key('alt+Return');files.snapshot('T19-properties');key('Escape')
    # Only these temporary fixtures may be overwritten by the test.
    wait(lambda:select(renamed));navigate(single);key('ctrl+v');conflict=single/renamed.name;wait(conflict.exists)
    conflict.write_text('KEEP ORIGINAL')

    def open_conflict(label):
        navigate(moved)
        wait(lambda: select(renamed))
        navigate(single)
        key('ctrl+v')

        def active_dialog():
            data = files.snapshot(label)
            return next((window for window in data['windows']
                         if window['class'] == 'Fm::RenameDialog'
                         and window['native_id'] == data['active_window']), None)

        return wait(active_dialog)

    def dialog_closed():
        return not any(window['class'] == 'Fm::RenameDialog' for window in files.snapshot('T17-closed')['windows'])

    def preserves_both():
        assert conflict.read_text() == 'KEEP ORIGINAL'
        assert hashlib.sha256(renamed.read_bytes()).hexdigest() == digest

    dialog = open_conflict('T17-conflict')
    # libfm-qt supplies the dialog separately from PCManFM's own translations.
    assert dialog['title'] == '덮어쓸 파일 확인', dialog
    key('Escape')
    wait(dialog_closed)
    preserves_both()
    open_conflict('T17-return-default');key('Return');wait(dialog_closed);preserves_both()
    open_conflict('T17-return-restored-name')
    key('ctrl+a');paste('다른 이름.txt');key('ctrl+a');paste(renamed.name);key('Return')
    wait(dialog_closed);preserves_both()
    open_conflict('T17-rename-default');key('ctrl+a');paste('다른 이름.txt');key('Return')
    copied_as = single/'다른 이름.txt'
    wait(copied_as.exists);preserves_both()
    assert hashlib.sha256(copied_as.read_bytes()).hexdigest() == digest
    open_conflict('T17-explicit-overwrite');key('alt+o')
    wait(lambda: hashlib.sha256(conflict.read_bytes()).hexdigest() == digest)
    assert renamed.exists()
    RESULT['checks']['T16-file-copy-move-rename']={'status':'PASS','sha256':digest}
    RESULT['checks']['T17-conflict-cancel']={'status':'PASS'}
    RESULT['checks']['T17-conflict-keyboard']={'status':'PASS','scope':'Enter cancels unchanged name, renames edited name; explicit overwrite works'}
    RESULT['checks']['T24-conflict-korean-title']={'status':'PASS','title':dialog['title']}
    RESULT['checks']['T10-T12-theme']={'status':'PASS','roundtrips':10,'transitions':20}
    theme('dark');files.close()
    files=App('pcmanfm-dark-start',['pcmanfm-qt','--profile=lxqt','--new-window',str(dataset)])
    check_scene('dark','T12-fresh-dark-process');theme('light');check_scene('light','T12-new-process-light')
    theme('dark','sakura');check_scene('dark','T23-sakura-dark','sakura')
    theme('light','sakura');check_scene('light','T23-sakura-light','sakura')
    theme('light','azure');check_scene('light','T23-azure-restored')
    RESULT['checks']['T23-other-family']={'status':'PASS','family':'sakura','scope':'one representative alternate family, not every family/app'}
    # Two actual Qt6 consumers, separately labelled from synthetic fixtures.
    for name,args in [('qterminal',['qterminal']),('lximage',['lximage-qt'])]:
        app=App(name,args);app.snapshot('light');theme('dark');app.snapshot('dark');theme('light');app.close()
    for family,mode in (('lumen','light'),('shizuku','dark')):
        theme(mode,family)
        appearance=App('appearance-'+family,['kokage-control','--sample-data',
            str(ROOT/'design/screens/control-center/sample-data'),'--page','appearance','--size','1100x760'])
        snapshot=appearance.snapshot('appearance-'+mode)
        assert snapshot['theme_recognized'] and snapshot['theme_family']==family and snapshot['theme_variant']==mode
        appearance.close()
    theme('light','azure')
    control=App('control',['kokage-control','--sample-data',str(ROOT/'design/screens/control-center/sample-data'),'--size','700x520'])
    control.snapshot('T09-small');control.focus_scroll()
    # Qt6.8 QAbstractScrollArea explicitly handles PageDown, not Ctrl+End.
    for _ in range(8):key('Next')
    bottom=control.snapshot('T09-keyboard-end')
    def body_bars(data):
        return [w for w in data['widgets'] if w['class']=='QScrollBar' and w.get('orientation')==2 and w.get('maximum',0)>0 and w.get('owner_scroll')!='kokageNavigationScroll']
    bars=body_bars(bottom);assert bars and all(b['value']==b['maximum'] for b in bars),{'bars':bars,'active':bottom.get('active_window'),'focus':[w for w in bottom['widgets'] if w.get('has_focus')]}
    run(['xdotool','click','4']);time.sleep(.2)
    up=body_bars(control.snapshot('T09-mouse-wheel-up'))
    assert up and any(b['value']<b['maximum'] for b in up),up
    RESULT['checks']['T09-system-page-scroll']={'status':'PASS','scope':'actual Control Center sample-data system page at700x520; PageDown bottom and real mouse wheel'}
    RESULT['checks']['basic-qt-app-launch']={'status':'PASS','apps':['qterminal','lximage-qt'],'limit':'launch and snapshots, not full functional verification'}
    RESULT['status']='PASS'
except Exception as error:
    RESULT['status']='FAIL';RESULT['error']=str(error);RESULT['traceback']=traceback.format_exc()
    raise
finally:
    RESULT['sample_modes']={'control':'actual app, sample-data UI; no system setting writes'}
    (OUT/'manifest.json').write_text(json.dumps(RESULT,ensure_ascii=False,indent=2))
    index=['# Original captures — '+RESULT['environment'], '', 'Candidate: '+RESULT['git_sha'], '']
    for capture in RESULT['captures']:
        for window in capture['windows']:
            index.append(f"- {capture['app']} / {capture['label']}: [{window['class']}]({capture['app']}/{window['file']}) — DPR {window['dpr']}, client {window['geometry']}, available {window['available']}")
    (OUT/'comparison-index.md').write_text('\n'.join(index)+'\n')
    print(json.dumps({k:v for k,v in RESULT.items() if k!='captures'},ensure_ascii=False),flush=True)
    if RESULT.get('status')=='FAIL':
        for log in OUT.rglob('process.log'):print(log.name,log.read_text(errors='replace')[-2000:],flush=True)
    for proc in reversed(PROCESSES):
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
