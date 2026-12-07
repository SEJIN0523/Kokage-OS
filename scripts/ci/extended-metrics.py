"""CI diagnostics after idle samples; no persistent service or OS tuning."""
import configparser
import json
import pwd
from pathlib import Path
import subprocess
import sys
import time

directory = Path('/run/kokage-ci')
user = sys.argv[1]


def command(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=20)
    return {'status': result.returncode, 'text': result.stdout.strip()}


def counters():
    data = {}
    for line in Path('/proc/stat').read_text().splitlines():
        parts = line.split()
        if parts[0] in ('intr', 'ctxt'):
            data[parts[0]] = int(parts[1])
    return data


wakeups = {'scope': 'guest only; interrupts/context switches are proxies, not physical CPU wakeups'}
trace = Path('/sys/kernel/tracing')
instance = trace / 'instances/kokage_ci'
trace_enabled = False
try:
    if not (trace / 'events').exists():
        subprocess.run(['mount', '-t', 'tracefs', 'tracefs', str(trace)], check=True, capture_output=True)
    instance.mkdir()
    (instance / 'events/power/cpu_idle/enable').write_text('1')
    (instance / 'tracing_on').write_text('1')
    trace_enabled = True
except (OSError, subprocess.CalledProcessError) as error:
    wakeups['trace_status'] = 'NOT AVAILABLE: ' + type(error).__name__
samples = []
try:
    for _ in range(3):
        if trace_enabled:
            (instance / 'trace').write_text('')
        before = counters()
        start = time.monotonic()
        time.sleep(10)
        duration = time.monotonic() - start
        after = counters()
        sample = {key + '_per_second': (after[key] - before[key]) / duration for key in before}
        if trace_enabled:
            events = (instance / 'trace').read_text()
            idle = [line for line in events.splitlines() if 'cpu_idle:' in line]
            exits = [line for line in idle if 'state=4294967295' in line or 'state=-1' in line]
            sample['cpu_idle_events'] = len(idle)
            sample['idle_exit_events_per_second'] = len(exits) / duration if idle else None
            sample['trace_overrun'] = [p.read_text().strip() for p in (instance / 'per_cpu').glob('cpu*/stats')]
        samples.append(sample)
finally:
    if trace_enabled:
        (instance / 'tracing_on').write_text('0')
        (instance / 'events/power/cpu_idle/enable').write_text('0')
        instance.rmdir()
wakeups['samples'] = samples
if trace_enabled:
    wakeups['trace_status'] = 'OBSERVED' if any(s.get('cpu_idle_events') for s in samples) else 'NO CPU_IDLE EVENTS: virtual CPU idle driver unavailable; not measured as zero wakeups'
home = Path('/home') / user
config = configparser.ConfigParser(strict=False)
config.read(home / '.config/lxqt/lxqt-powermanagement.conf')
autostart = {}
for folder in (Path('/etc/xdg/autostart'), home / '.config/autostart'):
    for path in sorted(folder.glob('*.desktop')):
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.read(path, encoding='utf-8')
        section = parser['Desktop Entry'] if parser.has_section('Desktop Entry') else {}
        autostart[path.name] = {key: section.get(key, '') for key in ('Exec', 'Hidden', 'OnlyShowIn', 'NotShowIn', 'X-LXQt-Module')}
record = {'wakeups': wakeups,
          'user_units':command(['runuser','-u',user,'--','env','XDG_RUNTIME_DIR=/run/user/'+str(pwd.getpwnam(user).pw_uid),'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/'+str(pwd.getpwnam(user).pw_uid)+'/bus','systemctl','--user','list-units','--type=service','--state=running','--no-legend','--no-pager']),
          'system_services': command(['systemctl', 'list-units', '--type=service', '--state=running', '--no-legend', '--no-pager']),
          'enabled_units': command(['systemctl', 'list-unit-files', '--state=enabled', '--no-legend', '--no-pager']),
          'timers': command(['systemctl', 'list-timers', '--all', '--no-pager']),
          'boot': command(['systemd-analyze', 'time']),
          'critical_chain': command(['systemd-analyze', 'critical-chain', 'graphical.target']),
          'autostart': autostart,
          'power_settings': dict(config['General']) if config.has_section('General') else {},
          'panel': (home / '.config/lxqt/panel.conf').read_text() if (home / '.config/lxqt/panel.conf').exists() else '',
          'session_ready_uptime': (directory / 'session-ready').read_text().strip(),
          'apps': json.loads((directory / 'apps.json').read_text())}
record['gtk'] = json.loads((directory / 'gtk-result.json').read_text())
if (directory / 'hardware.json').exists():
    hardware = json.loads((directory / 'hardware.json').read_text())
    assert hardware['schema'] == 1 and hardware['measurement']['status'] == 'OBSERVED'
    record['diagnostics'] = hardware
if (home / '.config/kokage/azure.json').exists():
    record['azure'] = json.loads((home / '.config/kokage/azure.json').read_text())
# Run only after idle/trace samples, so this observer cannot inflate the RAM budget.
try:
    uid=pwd.getpwnam(user).pw_uid
    session_environment={}
    for process in Path('/proc').glob('[0-9]*'):
        try:
            if process.stat().st_uid!=uid or (process/'comm').read_text().strip() not in ('lxqt-panel','plasmashell'):continue
            source=dict(item.split(b'=',1) for item in (process/'environ').read_bytes().split(b'\0') if b'=' in item)
            session_environment={key:source[key.encode()].decode() for key in ('DISPLAY','XAUTHORITY') if key.encode() in source}
            break
        except (OSError,ValueError):continue
    assert session_environment.get('DISPLAY')
    observed=subprocess.run(['runuser','-u',user,'--','env']+[f'{key}={value}' for key,value in session_environment.items()]+['python3',str(directory/'panel-geometry.py')],capture_output=True,text=True,timeout=10,check=True)
    record['panel_geometry']=json.loads(observed.stdout)
except (OSError,ValueError,AssertionError,subprocess.SubprocessError):
    record['panel_geometry']={'status':'NOT AVAILABLE','panels':[]}
(directory / 'extended.json').write_text(json.dumps(record), encoding='utf-8')
