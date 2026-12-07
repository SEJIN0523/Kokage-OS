"""Meaningful rollback and user-setting preservation checks; no host changes."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

source=Path(__file__).resolve().parents[1]/'config/includes.chroot/usr/lib/kokage/system_profiles.py'
spec=importlib.util.spec_from_file_location('system_profiles',source)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory() as folder:
    supply=Path(folder)/'supply';(supply/'BAT0').mkdir(parents=True)
    (supply/'BAT0/type').write_text('Battery')
    (supply/'BAT0/status').write_text('Discharging')
    assert module.power_source(supply)=={'battery_detected':True,'source':'battery'}
    (supply/'BAT0/scope').write_text('Device')
    assert module.power_source(supply)=={'battery_detected':False,'source':'unknown'}
    (supply/'BAT0/scope').write_text('System')
    assert module.power_source(supply)=={'battery_detected':True,'source':'battery'}
    (supply/'BAT0/status').write_text('Full')
    (supply/'AC').mkdir();(supply/'AC/type').write_text('Mains');(supply/'AC/online').write_text('1')
    assert module.power_source(supply)['source']=='ac'
    traits={'supported_architecture':True,'memory_kib':8*1024*1024,'logical_cpus':8}
    assert module.recommend(traits,{'source':'ac'},'hardware-reported')[0]=='balanced'
    assert module.recommend(traits,{'source':'battery'},'hardware-reported')[0]=='eco'
    assert module.recommend(traits,{'source':'ac'},'software')[0]=='lite'
    assert module.recommend(dict(traits,memory_kib=2*1024*1024),{'source':'ac'},'unknown')[0]=='lite'
    assert module.recommend(dict(traits,supported_architecture=False),{'source':'battery'},'hardware-reported')[0]=='balanced'
    config=Path(folder)/'config';config.mkdir()
    original='[KDE]\nSingleClick=false\n[Other]\nKeep=사용자 설정\n'
    (config/'kdeglobals').write_text(original,encoding='utf-8')
    commands=[]
    def fake(args):
        commands.append(args)
        if args[0]=='kwriteconfig6':
            path=Path(args[args.index('--file')+1])
            path.write_text(path.read_text(encoding='utf-8')+'\n# managed update\n' if path.exists() else '[Plugins]\n',encoding='utf-8')
        return ''
    p=module.Profiles(config,Path(folder)/'state',fake)
    p.capabilities=lambda:{'effects':'kwin'}
    p.apply('lite')
    assert json.loads((p.state/'current.json').read_text())['mode']=='lite'
    assert 'Keep=사용자 설정' in (config/'kdeglobals').read_text(encoding='utf-8')
    assert all(not any('/sys/' in value or 'lock' in value or 'powerprofilesctl' in value for value in args) for args in commands)
    p.restore()
    assert (config/'kdeglobals').read_text(encoding='utf-8')==original
    assert not (config/'kwinrc').exists()
    assert json.loads((p.state/'current.json').read_text())['mode']=='balanced'
    # A mode switch must not re-enable effects during the design freeze.
    blocked={'blurEnabled','contrastEnabled','translucencyEnabled','fadingpopupsEnabled','slidingpopupsEnabled'}
    for mode in module.MODES:
        commands.clear();p.apply(mode)
        writes=[args for args in commands if args[0]=='kwriteconfig6' and '--key' in args and args[args.index('--key')+1] in blocked]
        assert {args[args.index('--key')+1] for args in writes}==blocked
        assert all(args[-1]=='false' for args in writes)
        p.restore()
    # A different settings app can change the same config file after apply.
    # Explicit restore must preserve that user's later edit and the backup.
    p.apply('eco')
    changed=(config/'kdeglobals').read_bytes()+b'\n# later user preference\n'
    (config/'kdeglobals').write_bytes(changed)
    backup=(p.state/'restore.json').read_bytes()
    try:p.restore()
    except RuntimeError:pass
    else:raise AssertionError('later user preferences were overwritten')
    assert (config/'kdeglobals').read_bytes()==changed
    assert (p.state/'restore.json').read_bytes()==backup
    (config/'kdeglobals').write_text(original,encoding='utf-8')
    (config/'kwinrc').unlink(missing_ok=True)
    # Fail after a real-looking settings write. Rollback must restore bytes.
    def failing(args):
        if args[0]=='kwriteconfig6':
            (config/'kdeglobals').write_text('partial change',encoding='utf-8')
            raise subprocess.CalledProcessError(1,args)
        return ''
    p.run=failing
    try:p.apply('performance')
    except subprocess.CalledProcessError:pass
    else:raise AssertionError('failed write accepted')
    assert (config/'kdeglobals').read_text(encoding='utf-8')==original
    assert not (p.state/'pending.json').exists()
    # Simulate termination between settings writes and the state commit.
    interrupted=p.snapshot()
    module.atomic(p.state/'pending.json',json.dumps(interrupted))
    (config/'kdeglobals').write_text('interrupted update',encoding='utf-8')
    p.run=fake
    try:p.apply('eco')
    except RuntimeError:pass
    else:raise AssertionError('pending interrupted change was overwritten')
    p.restore()
    assert (config/'kdeglobals').read_text(encoding='utf-8')==original
    assert not (p.state/'pending.json').exists()
    p.capabilities=lambda:{'effects':None}
    try:p.apply('eco')
    except RuntimeError:pass
    else:raise AssertionError('unsupported backend accepted')
    assert (config/'kdeglobals').read_text(encoding='utf-8')==original
print('PASS: mode changes preserve unrelated preferences, rollback exact bytes, unsupported effects refused, hardware/auth untouched')

with tempfile.TemporaryDirectory() as folder:
    config=Path(folder)/'config';config.mkdir()
    unit={'LoadState':'loaded','ActiveState':'active','UnitFileState':'static'}
    def runner(args):
        if args[:3]==['systemctl','--user','show']:return '\n'.join(k+'='+v for k,v in unit.items())
        if args[:3]==['systemctl','--user','mask']:unit.update(LoadState='masked',UnitFileState='masked')
        if args[:3]==['systemctl','--user','unmask']:unit.update(LoadState='loaded',UnitFileState='static')
        if args[:3]==['systemctl','--user','stop']:unit['ActiveState']='inactive'
        if args[:3]==['systemctl','--user','start']:unit['ActiveState']='active'
        if args[0]=='kwriteconfig6':Path(args[args.index('--file')+1]).write_text('[test]\nvalue=profile\n')
        return ''
    p=module.Profiles(config,Path(folder)/'state',runner);p.capabilities=lambda:{'effects':'kwin'}
    p.apply('lite');assert unit['UnitFileState']=='masked' and unit['ActiveState']=='inactive'
    p.apply('balanced');assert unit['UnitFileState']=='static' and unit['ActiveState']=='active'
    p.restore();assert unit['UnitFileState']=='masked' and unit['ActiveState']=='inactive'
    p.apply('balanced')
    (config/'plasma-org.kde.plasma.desktop-appletsrc').write_text('plugin=org.kde.plasma.appmenu\n')
    p.apply('lite');assert unit['ActiveState']=='active' and unit['UnitFileState']=='static'
print('PASS: Lite optional bridge stop/restore, leaving Lite, rollback to Lite, and existing global-menu preservation')

with tempfile.TemporaryDirectory() as folder:
    config=Path(folder)/'config';config.mkdir()
    saved=b'[Compositing]\nLastFailureTimestamp=17\n\n[Windows]\nKeep=original\n'
    (config/'kwinrc').write_bytes(saved)
    def runner(args):
        if args[0]=='kwriteconfig6':
            path=Path(args[args.index('--file')+1])
            path.write_bytes((path.read_bytes() if path.exists() else b'[KDE]\n')+b'# profile update\n')
        return ''
    p=module.Profiles(config,Path(folder)/'state',runner);p.capabilities=lambda:{'effects':'kwin'}
    p.apply('lite')
    path=config/'kwinrc'
    # Actual observed KWin PostInit behavior: remove the now-successful probe.
    path.write_bytes(path.read_bytes().replace(b'[Compositing]\nLastFailureTimestamp=17\n\n',b''))
    p.restore()
    assert path.read_bytes()==b'[Windows]\nKeep=original\n','stale failure timestamp resurrected'
    path.write_bytes(saved);p.apply('eco')
    path.write_bytes(path.read_bytes().replace(b'LastFailureTimestamp=17',b'LastFailureTimestamp=91'))
    p.restore()
    assert path.read_bytes()==saved.replace(b'LastFailureTimestamp=17',b'LastFailureTimestamp=91'),'current crash guard lost'
    p.apply('balanced')
    path.write_bytes(path.read_bytes().replace(b'Keep=original',b'Keep=later-user-edit'))
    before=path.read_bytes()
    try:p.restore()
    except RuntimeError:pass
    else:raise AssertionError('unrelated user change ignored with runtime timestamp')
    assert path.read_bytes()==before
print('PASS: KWin probe deletion/update preserved, stale crash guard never restored, unrelated edits still refused')
