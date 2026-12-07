#!/usr/bin/python3
"""On-demand user profiles. Never writes sysfs, PAM, locker or power policies."""
import argparse
import base64
import json
import os
import platform
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

MODES = {
    'balanced': {'label':'Balanced · 균형', 'animation':1.0, 'popups':False,
                 'description':'기본 모드. 자연스러운 효과와 반응속도의 균형을 유지합니다.'},
    'performance': {'label':'Performance · 빠른 반응', 'animation':0.5, 'popups':False,
                    'description':'애니메이션을 짧게 합니다. 하드웨어 성능 정책은 자동 변경하지 않습니다.'},
    'eco': {'label':'Eco · 에너지 효율', 'animation':0.5, 'popups':False,
            'description':'움직임·합성 효과를 절제합니다. 실제 에너지 효과는 기기별 측정이 필요합니다.'},
    'lite': {'label':'Lite · 자원 절약', 'animation':0.0, 'popups':False,
             'description':'효과와 미사용 전역 메뉴 중계기를 줄여 실제 자원을 확보합니다. 필수 서비스는 유지합니다.'},
}
MENU_UNIT='plasma-gmenudbusmenuproxy.service'


def command(args):
    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=6).stdout.strip()


def atomic(path, content):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile('wb',dir=path.parent,delete=False) as stream:
        stream.write(content.encode('utf-8') if isinstance(content,str) else content)
        temporary=Path(stream.name)
    try:
        temporary.chmod(0o600)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path, default):
    if not path.exists():
        return default
    value=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value,dict):
        raise ValueError('invalid profile state')
    return value


def kwin_runtime(data):
    """Separate only KWin's OpenGL probe timestamp, never user preferences.

    KWin 6.3 compositor_x11.cpp writes this before GL initialization and removes
    it after success. Restoring an old timestamp can revive a stale crash guard.
    Unknown keys, comments and all other bytes remain protected as before.
    """
    if data is None:return None,None
    kept=[];runtime=None
    for block in re.split(rb'(?m)(?=^\[)',data):
        lines=block.splitlines(keepends=True)
        if not lines or lines[0].strip()!=b'[Compositing]':kept.append(block);continue
        body=[];removed=False
        for line in lines[1:]:
            if line.startswith(b'LastFailureTimestamp='):
                if runtime is not None:raise ValueError('duplicate KWin runtime timestamp')
                runtime=line.rstrip(b'\r\n')+b'\n'
                removed=True
            else:body.append(line)
        if not removed or any(line.strip() for line in body):kept.append(lines[0]+b''.join(body))
    return b''.join(kept),runtime


def preference_bytes(name,data):
    return kwin_runtime(data)[0] if name=='kwinrc' else data


def restore_bytes(name,saved,current):
    if name!='kwinrc':return saved
    restored,_=kwin_runtime(saved);_,runtime=kwin_runtime(current)
    if runtime is None:return restored
    # Keep the original group's position and comments when it existed. If it
    # did not, add a separate runtime-only group after the file's preamble.
    blocks=re.split(rb'(?m)(?=^\[)',saved or b'')
    for index,block in enumerate(blocks):
        lines=block.splitlines(keepends=True)
        if lines and lines[0].strip()==b'[Compositing]':
            body=b''.join(line for line in lines[1:] if not line.startswith(b'LastFailureTimestamp='))
            blocks[index]=lines[0].rstrip(b'\r\n')+b'\n'+runtime+body;return b''.join(blocks)
    if blocks[0] and not blocks[0].endswith(b'\n'):blocks[0]+=b'\n'
    blocks.insert(1,b'[Compositing]\n'+runtime+b'\n')
    return b''.join(blocks)


def power_source(root=Path('/sys/class/power_supply')):
    battery=False
    discharging=False
    online=False
    for folder in root.glob('*'):
        try:
            kind=(folder/'type').read_text().strip()
            if kind=='Battery':
                if (folder/'scope').exists() and (folder/'scope').read_text().strip()=='Device':continue
                battery=True
                discharging=discharging or (folder/'status').read_text().strip()=='Discharging'
            elif (folder/'online').exists():
                online=online or (folder/'online').read_text().strip()=='1'
        except OSError:
            continue
    return {'battery_detected':battery,'source':'battery' if discharging else 'ac' if online else 'unknown'}


def hardware_traits(proc=Path('/proc'),drm=Path('/sys/class/drm'),machine=None):
    result={'architecture':machine or platform.machine(),'cpu':'정보 없음','cpu_vendor':'정보 없음','logical_cpus':None,'memory_kib':None,'gpu_drivers':[]}
    try:
        fields={line.split(':',1)[0].strip():line.split(':',1)[1].strip() for line in (proc/'cpuinfo').read_text().splitlines() if ':' in line}
        result.update(cpu=fields.get('model name','정보 없음'),cpu_vendor=fields.get('vendor_id','정보 없음'))
        result['logical_cpus']=sum(line.startswith('processor') for line in (proc/'cpuinfo').read_text().splitlines()) or None
        for line in (proc/'meminfo').read_text().splitlines():
            if line.startswith('MemTotal:'):result['memory_kib']=int(line.split()[1])
    except (OSError,ValueError):pass
    for card in drm.glob('card[0-9]*'):
        if '-' in card.name:continue
        driver=card/'device/driver'
        if driver.is_symlink():result['gpu_drivers'].append(driver.resolve().name)
    result['supported_architecture']=result['architecture'].lower() in ('x86_64','amd64')
    return result


def recommend(traits,supply,acceleration):
    reasons=[]
    if not traits['supported_architecture']:return 'balanced','현재 지원 범위는 AMD/Intel x86-64입니다. 자동 적용하지 않습니다.'
    if traits['memory_kib'] is not None and traits['memory_kib']<4*1024*1024:reasons.append('메모리 4GiB 미만')
    if traits['logical_cpus'] is not None and traits['logical_cpus']<=2:reasons.append('적은 논리 CPU 수')
    if acceleration in ('software','inactive'):reasons.append('소프트웨어 렌더링 또는 합성 비활성')
    if reasons:return 'lite',' · '.join(reasons)+' — 선택 기능의 자원 비용을 줄입니다. 자동 적용하지 않습니다.'
    if supply['source']=='battery':return 'eco','배터리 사용 중 — 움직임·합성 효과를 절제합니다. 전력 절감량은 실기기 측정이 필요합니다.'
    return 'balanced','CPU·RAM·GPU 보고와 전원 상태를 고려한 기본 권장입니다. 작업 성능이 필요하면 Performance를 직접 선택하세요.'


class Profiles:
    def __init__(self, config=None, state=None, runner=command):
        self.config=Path(config) if config is not None else Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')
        self.state=Path(state) if state is not None else Path(os.environ.get('XDG_STATE_HOME') or Path.home()/'.local/state')/'kokage/profiles'
        self.run=runner

    def capabilities(self):
        available=False
        acceleration='unknown';renderer='정보 없음'
        if shutil.which('kwriteconfig6') and os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
            try:
                reply=self.run(['dbus-send','--session','--print-reply','--dest=org.freedesktop.DBus',
                                '/org/freedesktop/DBus','org.freedesktop.DBus.NameHasOwner','string:org.kde.KWin'])
                available='boolean true' in reply
                if available:
                    report=self.run(['dbus-send','--session','--print-reply','--dest=org.kde.KWin','/KWin','org.kde.KWin.supportInformation'])
                    lower=report.lower()
                    if any(word in lower for word in ('llvmpipe','softpipe','swrast','software rasterizer: yes')):acceleration='software'
                    elif 'compositing is not active' in lower:acceleration='inactive'
                    elif 'opengl renderer string:' in lower:acceleration='hardware-reported'
                    for line in report.replace('\\n','\n').splitlines():
                        if 'OpenGL renderer string:' in line:renderer=line.split('OpenGL renderer string:',1)[1].strip()[:160]
            except (OSError,subprocess.SubprocessError):
                pass
        return {'effects':'kwin' if available else None,'acceleration':acceleration,'renderer':renderer,
                'power':'read-only; existing OS policy preserved',
                'automatic_switching':'NOT ENABLED: manual selection has priority',
                'session':os.environ.get('XDG_SESSION_TYPE','unknown')}

    def status(self):
        state=read_json(self.state/'current.json',{'mode':'balanced','automatic':False})
        if state.get('mode') not in MODES:
            raise ValueError('unknown saved mode')
        caps=self.capabilities()
        supply=power_source()
        battery=supply['battery_detected']
        traits=hardware_traits()
        recommendation,reason=recommend(traits,supply,caps.get('acceleration','unknown'))
        memory=f"{traits['memory_kib']/1024/1024:.1f}GiB" if traits['memory_kib'] else 'RAM 정보 없음'
        return {'mode':state['mode'],'capabilities':caps,'modes':MODES,
                'can_restore':(self.state/'restore.json').exists(),
                'pending_recovery':(self.state/'pending.json').exists(),
                'recommendation':recommendation,'recommendation_reason':reason,'hardware':traits,
                'hardware_summary':f"{traits['architecture']} · {traits['cpu_vendor']} · {traits['logical_cpus'] or '?'} CPU · {memory}\nGPU: {', '.join(traits['gpu_drivers']) or '드라이버 정보 없음'} · {caps.get('acceleration','unknown')}\n{caps.get('renderer','정보 없음')}",
                'optional_menu_bridge':self.service_status(),**supply,
                'sections':[{'title':'시스템 모드','rows':[
                    ['현재 모드',MODES[state['mode']]['label']],
                    ['화면 효과','KWin 지원 감지됨' if caps['effects'] else '현재 그래픽 구성에서 아직 지원되지 않습니다.'],
                    ['하드웨어 전원 정책','기존 시스템 정책 유지 · 강제 변경 없음'],
                    ['권장 모드',MODES[recommendation]['label']+' · 참고용, 자동 적용 안 함'],
                    ['배터리','감지됨' if battery else '감지되지 않음 / 미지원'],
                    ['현재 전원',{'battery':'배터리 사용 중','ac':'외부 전원','unknown':'정보 없음 / 미지원'}[supply['source']]],
                    ['AC / 배터리 자동 전환','기본 꺼짐 · 현재는 수동 선택만 제공'],
                    ['복구','중단된 적용을 복원하세요.' if (self.state/'pending.json').exists() else '설정 변경 전 복원 지점을 보존합니다.']]}],
                'note':'효과 설정과 하드웨어 전원 정책은 독립적입니다. 지원되지 않는 기능은 적용하지 않습니다. 절전·충전 제한·CPU/GPU 정책 및 잠금/인증은 변경하지 않습니다.'}

    def snapshot(self):
        result={}
        for name in ('kdeglobals','kwinrc'):
            path=self.config/name
            result[name]=base64.b64encode(path.read_bytes()).decode() if path.exists() else None
        result['previous_state']=read_json(self.state/'current.json',{'mode':'balanced','automatic':False})
        result['menu_service']=self.service_status()
        return result

    def service_status(self):
        path=self.config/'systemd/user'/MENU_UNIT
        custom=path.exists() and not (path.is_symlink() and os.readlink(path)=='/dev/null')
        try:
            output=self.run(['systemctl','--user','show',MENU_UNIT,'--property=LoadState,ActiveState,UnitFileState','--no-pager'])
            fields=dict(line.split('=',1) for line in output.splitlines() if '=' in line)
            return {'available':fields.get('LoadState') in ('loaded','masked'),
                    'masked':fields.get('UnitFileState','').startswith('masked'),
                    'active':fields.get('ActiveState')=='active','custom':custom}
        except (OSError,subprocess.SubprocessError):return {'available':False,'masked':False,'active':False,'custom':custom}

    def set_service(self,desired):
        actual=self.service_status()
        if not desired.get('available') or desired.get('custom') or actual['custom']:return
        if desired['masked']!=actual['masked']:
            self.run(['systemctl','--user','mask' if desired['masked'] else 'unmask',MENU_UNIT])
            self.run(['systemctl','--user','daemon-reload'])
        if desired['active']!=actual['active']:
            self.run(['systemctl','--user','start' if desired['active'] else 'stop',MENU_UNIT])

    def global_menu_in_use(self):
        for name in ('plasma-org.kde.plasma.desktop-appletsrc','kwinrc'):
            path=self.config/name
            text=path.read_text() if path.exists() else ''
            if 'plugin=org.kde.plasma.appmenu' in text or any(line.startswith(('ButtonsOnLeft=','ButtonsOnRight=')) and 'N' in line.split('=',1)[1] for line in text.splitlines()):return True
        return False

    def restore_snapshot(self, snapshot):
        self.set_service(snapshot.get('menu_service',{}))
        for name in ('kdeglobals','kwinrc'):
            path=self.config/name
            data=base64.b64decode(snapshot[name],validate=True) if snapshot[name] is not None else None
            data=restore_bytes(name,data,path.read_bytes() if path.exists() else None)
            if data is None:
                path.unlink(missing_ok=True)
            else:
                atomic(path,data)
        atomic(self.state/'current.json',json.dumps(snapshot['previous_state']))
        self.run(['dbus-send','--session','--type=method_call','--dest=org.kde.KWin','/KWin','org.kde.KWin.reconfigure'])

    def apply(self, mode):
        if mode not in MODES:
            raise ValueError('unknown mode')
        if not self.capabilities()['effects']:
            raise RuntimeError('현재 그래픽 구성은 모드 적용을 지원하지 않습니다. 설정을 변경하지 않았습니다.')
        if (self.state/'pending.json').exists():
            raise RuntimeError('이전 적용이 중단되었습니다. 먼저 이전 설정 복원을 선택하세요.')
        before=self.snapshot()
        atomic(self.state/'pending.json',json.dumps(before))
        definition=MODES[mode]
        try:
            self.run(['kwriteconfig6','--file',str(self.config/'kdeglobals'),'--group','KDE',
                      '--key','AnimationDurationFactor',str(definition['animation'])])
            for key,value in {'blurEnabled':False,'contrastEnabled':False,'translucencyEnabled':False,
                              'fadingpopupsEnabled':definition['popups'],
                              'slidingpopupsEnabled':definition['popups']}.items():
                self.run(['kwriteconfig6','--file',str(self.config/'kwinrc'),'--group','Plugins','--key',key,
                          '--type','bool','true' if value else 'false'])
            managed=before['previous_state'].get('managed_menu')
            service=before['menu_service']
            if mode=='lite' and service['available'] and not service['custom'] and not self.global_menu_in_use():
                managed=managed or service
                self.set_service(dict(service,masked=True,active=False))
            elif managed:
                if service['masked']:self.set_service(managed)
                managed=None
            self.run(['dbus-send','--session','--type=method_call','--dest=org.kde.KWin','/KWin','org.kde.KWin.reconfigure'])
            # A later restore must not silently replace settings changed in
            # another application after this profile was applied.
            before['applied_files']={name:base64.b64encode((self.config/name).read_bytes()).decode()
                                     if (self.config/name).exists() else None
                                     for name in ('kdeglobals','kwinrc')}
            before['applied_service']=self.service_status()
            atomic(self.state/'restore.json',json.dumps(before))
            atomic(self.state/'current.json',json.dumps({'mode':mode,'automatic':False,'hardware_policy':'unchanged','managed_menu':managed}))
            (self.state/'pending.json').unlink()
        except (OSError,subprocess.SubprocessError,ValueError):
            # Leave pending recovery evidence if the rollback itself fails.
            self.restore_snapshot(before)
            (self.state/'pending.json').unlink()
            raise
        return {'message':MODES[mode]['label']+' 적용 완료. 하드웨어 전원 정책은 유지했습니다.'}

    def restore(self):
        pending=self.state/'pending.json'
        path=pending if pending.exists() else self.state/'restore.json'
        if not path.exists():
            raise RuntimeError('저장된 복원 지점이 없습니다.')
        snapshot=read_json(path,{})
        if not pending.exists():
            if 'applied_service' in snapshot and self.service_status()!=snapshot['applied_service']:
                raise RuntimeError('선택 기능의 서비스 상태가 변경되어 복원을 중단했습니다. 사용자 설정을 유지합니다.')
            applied=snapshot.get('applied_files')
            if applied is None:
                raise RuntimeError('이전 버전의 복원 지점입니다. 현재 설정을 덮어쓰지 않았습니다.')
            for name,data in applied.items():
                current=self.config/name
                actual=current.read_bytes() if current.exists() else None
                expected=base64.b64decode(data,validate=True) if data is not None else None
                if preference_bytes(name,actual)!=preference_bytes(name,expected):
                    raise RuntimeError('모드 적용 후 다른 설정이 변경되어 복원을 중단했습니다. 현재 설정과 백업을 보존했습니다.')
        self.restore_snapshot(snapshot)
        pending.unlink(missing_ok=True)
        return {'message':'변경 전 화면 효과 설정과 모드 선택을 복원했습니다.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('status','set','restore'),nargs='?',default='status')
    parser.add_argument('mode',nargs='?',choices=tuple(MODES))
    args=parser.parse_args()
    try:
        profiles=Profiles()
        if args.action=='status':
            result=profiles.status()
        else:
            if os.geteuid()==0:
                raise RuntimeError('일반 사용자 세션에서 실행하세요.')
            # A short-lived advisory lock prevents concurrent settings windows.
            import fcntl
            profiles.state.mkdir(parents=True,exist_ok=True,mode=0o700)
            with (profiles.state/'operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                result=profiles.apply(args.mode) if args.action=='set' else profiles.restore()
        print(json.dumps(result,ensure_ascii=False))
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
        print(json.dumps({'error':str(error)},ensure_ascii=False))
        raise SystemExit(1)


if __name__=='__main__':
    main()
