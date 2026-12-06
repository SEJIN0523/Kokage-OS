"""Exactly one CI lock observation. No unlock/activate, power-policy or authentication changes."""
import base64
import concurrent.futures
import hashlib
import io
import json
import os
from pathlib import Path
import pwd
import subprocess
import tarfile
import termios
import time
import tty

base=Path('/run/kokage-ci');out=base/'lock-observation';out.mkdir(exist_ok=True)
timeline=[];summary={'disk_boot':'PASS','graphical_login':'NOT TESTED','lock_trigger':'NOT TESTED','authentication':'NOT TESTED'}
serial=open('/dev/ttyS0','w',buffering=1)
def marker(name):print(name,round(time.monotonic(),3),file=serial,flush=True)
def command(args,timeout=5):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
        return {'exit':p.returncode,'stdout':p.stdout[-100000:],'stderr':p.stderr[-4000:]}
    except (OSError,subprocess.TimeoutExpired) as e:return {'error':type(e).__name__}
def properties(args):
    d=command(args)
    return dict(line.split('=',1) for line in d.get('stdout','').splitlines() if '=' in line)
def processes():
    rows=[]
    for p in Path('/proc').glob('[0-9]*'):
        try:
            name=(p/'exe').resolve().name
            if name not in ('lightdm-gtk-greeter','Xorg','lxqt-session','light-locker','plymouthd'):continue
            env=dict(part.split(b'=',1) for part in (p/'environ').read_bytes().split(b'\0') if b'=' in part)
            rows.append({'pid':int(p.name),'uid':p.stat().st_uid,'exe':name,
                         'env':{k:env[k.encode()].decode(errors='replace') for k in ('DISPLAY','XAUTHORITY','XDG_SESSION_ID','DBUS_SESSION_BUS_ADDRESS') if k.encode() in env}})
        except (OSError,ValueError):continue
    return rows
def state(label):
    sessions=[]
    for line in command(['loginctl','list-sessions','--no-legend','--no-pager']).get('stdout','').splitlines():
        sid=line.split()[0]
        if sid.isalnum():sessions.append(properties(['loginctl','show-session',sid,'--no-pager']))
    record={'label':label,'monotonic':time.monotonic(),'sessions':sessions,
            'seat':properties(['loginctl','show-seat','seat0','--no-pager']),'processes':processes(),'drm':{}}
    try:record['active_tty']=Path('/sys/class/tty/tty0/active').read_text().strip()
    except OSError:record['active_tty']='NOT AVAILABLE'
    for p in Path('/sys/class/drm').glob('card*-*/*'):
        if p.name in ('status','enabled','dpms','modes'):
            try:record['drm'][str(p)]=p.read_text()[:4000]
            except OSError:pass
    timeline.append(record)
    return record
def probe(process,directory):
    directory.mkdir(parents=True,exist_ok=True);os.chown(directory,process['uid'],-1)
    env=process['env'];user=pwd.getpwuid(process['uid']).pw_name
    prefix=['runuser','-u',user,'--','env']+[f'{k}={env[k]}' for k in ('DISPLAY','XAUTHORITY') if k in env]
    x=command(prefix+['python3',str(base/'lock-xprobe.py'),str(directory/'guest-frame.png')],timeout=7)
    try:parsed=json.loads(x.get('stdout',''))
    except ValueError:parsed={'status':'PROBE_FAILED','command_result':x}
    parsed['xrandr']=command(prefix+['/opt/kokage-ci/xrandr','--current','--verbose'],timeout=4)
    (directory/'x-state.json').write_text(json.dumps(parsed,indent=2))
    return parsed
def snapshot(label,record):
    directory=out/label;directory.mkdir(exist_ok=True)
    candidates={}
    for p in record['processes']:
        if p['exe'] in ('lxqt-session','lightdm-gtk-greeter') and p['env'].get('DISPLAY'):
            candidates[(p['uid'],p['env']['DISPLAY'])]=p
    results={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        tasks={pool.submit(probe,p,directory/f"x-{p['pid']}"):p for p in candidates.values()}
        for future,p in tasks.items():results[str(p['pid'])]=future.result()
    for p in Path('/var/log/lightdm').glob('*.log'):
        (directory/p.name).write_bytes(p.read_bytes()[-180000:])
    for name,args in {
      'journal-lightdm':['journalctl','-b','-u','lightdm','-o','short-monotonic','--no-pager','-n','180'],
      'journal-drm':['journalctl','-k','-b','-o','short-monotonic','--no-pager','-n','250'],
      'lightdm-effective':['lightdm','--show-config'],
      'plymouth-state':['systemctl','show','plymouth-start.service','plymouth-quit.service','plymouth-quit-wait.service','--no-pager']}.items():
        (directory/(name+'.json')).write_text(json.dumps(command(args),indent=2))
    return results
def greeter_ready(record,results):
    for p in record['processes']:
        if p['exe']!='lightdm-gtk-greeter':continue
        for s in record['sessions']:
            if s.get('Class')!='greeter' or s.get('Active')!='yes' or s.get('User')!=str(p['uid']):continue
            if s.get('Seat')!='seat0' or record['seat'].get('ActiveSession')!=s.get('Id'):continue
            if s.get('Display') and s['Display']!=p['env'].get('DISPLAY'):continue
            if p['env'].get('XDG_SESSION_ID') and p['env']['XDG_SESSION_ID']!=s.get('Id'):continue
            if record['active_tty']!='tty'+s.get('VTNr','?'):continue
            data=results.get(str(p['pid']),{})
            if data.get('frame')=='CAPTURED' and any(w['map_state']==2 and 'greeter' in (w.get('class') or '').lower() and w['width']>200 for w in data.get('windows',[])):
                return True
    return False
def export():
    (out/'timeline.json').write_text(json.dumps(timeline,indent=2))
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    payload=io.BytesIO()
    with tarfile.open(fileobj=payload,mode='w:gz') as tar:
        for p in sorted(out.rglob('*')):
            if p.is_file():tar.add(p,arcname=str(p.relative_to(out)))
    data=payload.getvalue();digest=hashlib.sha256(data).hexdigest()
    if len(data)>6000000:raise RuntimeError('Diagnostic transfer exceeds bounded size')
    fd=os.open('/dev/ttyS1',os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
    try:
        tty.setraw(fd);attrs=termios.tcgetattr(fd);attrs[2]|=termios.CLOCAL|termios.CREAD
        if hasattr(termios,'CRTSCTS'):attrs[2]&=~termios.CRTSCTS
        attrs[4]=attrs[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,attrs)
        os.set_blocking(fd,True)
        view=memoryview(data)
        while view:written=os.write(fd,view);view=view[written:]
        termios.tcdrain(fd)
    finally:os.close(fd)
    print('KOKAGE_DIAG_BUNDLE',len(data),digest,file=serial,flush=True)
    print('KOKAGE_DIAG_SUMMARY',base64.b64encode(json.dumps(summary).encode()).decode(),file=serial,flush=True)
    marker('KOKAGE_DIAG_DONE')
try:
    summary['disk_verification']={'fstype':command(['findmnt','-n','-o','FSTYPE','/']),
      'kernel':os.uname().release,'debian':Path('/etc/debian_version').read_text().strip()}
    if summary['disk_verification']['fstype'].get('stdout','').strip()!='ext4' or not summary['disk_verification']['debian'].startswith('13.'):
        summary['disk_boot']='FAIL';raise RuntimeError('Installed root verification failed')
    marker('KOKAGE_DIAG_DISK_BOOT')
    deadline=time.monotonic()+90;ready=False
    while time.monotonic()<deadline:
        r=state('initial-greeter')
        if any(p['exe']=='lightdm-gtk-greeter' for p in r['processes']):
            got=snapshot('initial-greeter',r)
            # Initial login uses the visible fresh greeter, while recording its
            # VT/session metadata. The post-lock credential gate is stricter.
            mapped=any(v.get('frame')=='CAPTURED' and any(w['map_state']==2 and 'greeter' in (w.get('class') or '').lower() and w['width']>200 for w in v.get('windows',[])) for v in got.values())
            if mapped:ready=True;marker('KOKAGE_DIAG_INITIAL_GREETER_READY');break
        time.sleep(1)
    if not ready:raise RuntimeError('Initial greeter not proven ready')
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        if (base/'diagnostic-session.json').exists():
            identity=json.loads((base/'diagnostic-session.json').read_text());sid=identity.get('session')
            r=state('logged-in')
            session=next((s for s in r['sessions'] if s.get('Id')==sid),None)
            if session and session.get('User')=='1000' and session.get('Class')=='user' and session.get('Type')=='x11' and session.get('Active')=='yes' and session.get('Seat')=='seat0' and any(p['exe']=='lxqt-session' and p['uid']==1000 for p in r['processes']):
                break
        time.sleep(1)
    else:raise RuntimeError('Original graphical session not identified')
    summary['original_session']=sid;summary['graphical_login']='PASS'
    snapshot('before-lock',r);marker('KOKAGE_DIAG_LOGIN_PASS')
    p=next(p for p in r['processes'] if p['exe']=='lxqt-session' and p['uid']==1000)
    env=p['env'];user=pwd.getpwuid(1000).pw_name
    args=['runuser','-u',user,'--','env']+[f'{k}={v}' for k,v in env.items() if k in ('DISPLAY','XAUTHORITY','DBUS_SESSION_BUS_ADDRESS')]
    marker('KOKAGE_DIAG_LOCK_REQUESTED')
    trigger=command(args+['light-locker-command','-l'])
    summary['lock_trigger']=trigger
    started=time.monotonic();samples=set();announced=False
    while time.monotonic()-started<45:
        elapsed=time.monotonic()-started;r=state('after-lock')
        phase=next((n for n in (1,5,12,25,40) if elapsed>=n and n not in samples),None)
        if phase is not None:
            samples.add(phase);got=snapshot(f'after-{phase:02}',r)
            if not announced and greeter_ready(r,got):
                announced=True;marker('KOKAGE_DIAG_LOCK_GREETER_READY')
        current=next((s for s in r['sessions'] if s.get('Id')==sid),{})
        if announced and current.get('Active')=='yes' and elapsed>2:
            summary['authentication']='ORIGINAL_SESSION_REACTIVATED_AFTER_GREETER'
            snapshot('after-reactivation',r);marker('KOKAGE_DIAG_USER_REACTIVATED');break
        time.sleep(.5)
    summary['greeter_ready_observed']=announced
    snapshot('final',state('final'))
except Exception as e:
    summary['error']=str(e)
    try:snapshot('error',state('error'))
    except Exception as nested:summary['collection_error']=str(nested)
finally:
    try:export()
    except Exception as e:print('KOKAGE_DIAG_EXPORT_ERROR',type(e).__name__,str(e),file=serial,flush=True)
