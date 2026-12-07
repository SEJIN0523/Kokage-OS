#!/usr/bin/python3
"""On-demand, allowlisted, read-only Linux diagnostics. Never tunes hardware."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import statistics
import shutil
import subprocess
import time


class Reader:
    def __init__(self, root=Path('/')):
        self.root = root

    def path(self, name):
        return self.root / name.lstrip('/\\')

    def read(self, name):
        try:
            value = self.path(name).read_text(encoding='utf-8').strip()
            return {'status': 'AVAILABLE', 'value': value} if value else {'status': 'NOT_AVAILABLE', 'reason': 'empty attribute'}
        except PermissionError:
            return {'status': 'PERMISSION_DENIED', 'reason': 'read requires additional permission; no automatic elevation'}
        except (FileNotFoundError, NotADirectoryError):
            return {'status': 'NOT_AVAILABLE', 'reason': 'interface not exposed by this kernel/device'}
        except (OSError, UnicodeError):
            return {'status': 'READ_ERROR', 'reason': 'attribute could not be read'}

    def glob(self, pattern):
        return sorted(self.root.glob(pattern.lstrip('/')))

    def attributes(self, directory, names):
        return {name: self.read(str(Path(directory) / name)) for name in names}


def number(record):
    if record.get('status') != 'AVAILABLE':
        return None
    try:
        value = float(record['value'])
        return value if value == value and abs(value) != float('inf') else None
    except (ValueError, TypeError):
        return None


def battery_values(attrs):
    def n(key):
        return number(attrs.get(key, {}))
    energy, full, design = n('energy_now'), n('energy_full'), n('energy_full_design')
    charge, voltage, current = n('charge_now'), n('voltage_now'), n('current_now')
    power = n('power_now')
    method = 'power_now' if power is not None else 'current_now * voltage_now'
    watts = abs(power) / 1e6 if power is not None else (abs(current * voltage) / 1e12 if current is not None and voltage is not None else None)
    health_method = 'energy_full / energy_full_design'
    if full is None or design is None:
        full, design = n('charge_full'), n('charge_full_design')
        health_method = 'charge_full / charge_full_design'
    return {'energy_wh': energy / 1e6 if energy is not None else None,
            'charge_based_energy_estimate_wh': charge * voltage / 1e12 if charge is not None and voltage is not None else None,
            'power_w': watts, 'power_method': method if watts is not None else 'NOT_AVAILABLE',
            'health_percent': 100 * full / design if full is not None and design is not None and design > 0 else None,
            'health_method': health_method if full is not None and design is not None and design > 0 else 'NOT_AVAILABLE'}


def snapshot(reader):
    supplies = []
    for path in reader.glob('/sys/class/power_supply/*'):
        base = '/' + str(path.relative_to(reader.root))
        attrs = reader.attributes(base, ('type', 'scope', 'status', 'present', 'online', 'capacity', 'cycle_count',
                                        'energy_now', 'energy_full', 'energy_full_design', 'power_now',
                                        'charge_now', 'charge_full', 'charge_full_design', 'current_now', 'voltage_now'))
        item = {'device': f'supply-{len(supplies)}', 'attributes': attrs}
        if attrs['type'].get('value') == 'Battery' and attrs['scope'].get('value') != 'Device':
            item['battery'] = battery_values(attrs)
        supplies.append(item)
    cpu = {}
    for path in reader.glob('/sys/devices/system/cpu/cpufreq/policy*'):
        base = '/' + str(path.relative_to(reader.root))
        cpu[path.name] = reader.attributes(base, ('scaling_driver', 'scaling_governor', 'scaling_available_governors',
                                                 'scaling_min_freq', 'scaling_max_freq', 'cpuinfo_min_freq', 'cpuinfo_max_freq',
                                                 'energy_performance_preference', 'energy_performance_available_preferences'))
    idle = {}
    for path in reader.glob('/sys/devices/system/cpu/cpu[0-9]*/cpuidle/state*'):
        base = '/' + str(path.relative_to(reader.root))
        idle[str(path.relative_to(reader.path('/sys/devices/system/cpu')))] = reader.attributes(base, ('name', 'desc', 'latency', 'residency', 'disable', 'usage', 'time'))
    gpu = []
    for path in reader.glob('/sys/class/drm/card[0-9]*'):
        if not re.fullmatch(r'card\d+', path.name):
            continue
        base = '/' + str(path.relative_to(reader.root)) + '/device'
        attrs = reader.attributes(base, ('vendor', 'device', 'power_dpm_force_performance_level', 'power_dpm_state',
                                        'gpu_busy_percent', 'mem_info_vram_total', 'mem_info_vram_used',
                                        'power/runtime_status', 'power/runtime_suspended_time'))
        driver = reader.path(base + '/driver')
        gpu.append({'device': path.name, 'driver': driver.resolve().name if driver.is_symlink() else 'NOT_AVAILABLE', 'attributes': attrs})
    energy = {}
    for path in reader.glob('/sys/class/powercap/*/energy_uj'):
        base = '/' + str(path.parent.relative_to(reader.root))
        energy[path.parent.name] = reader.attributes(base, ('name', 'energy_uj', 'max_energy_range_uj'))
    stat = reader.read('/proc/stat')
    counters = {}
    if stat['status'] == 'AVAILABLE':
        for line in stat['value'].splitlines():
            fields = line.split()
            if fields[0] == 'cpu':
                values = [int(value) for value in fields[1:9]]
                counters['cpu_total'] = sum(values)
                counters['cpu_busy'] = sum(values) - sum(values[3:5])
            elif fields[0] in ('intr', 'ctxt'):
                counters[fields[0]] = int(fields[1])
    memory = {}
    mem = reader.read('/proc/meminfo')
    if mem['status'] == 'AVAILABLE':
        for line in mem['value'].splitlines():
            if line.split(':')[0] in ('MemTotal', 'MemAvailable'):
                memory[line.split(':')[0] + '_kib'] = int(line.split()[1])
    data = {'monotonic_seconds': time.monotonic(), 'power_supplies': supplies,
            'cpufreq': cpu, 'cpu_idle': idle, 'gpu': gpu, 'package_energy': energy,
            'counters': counters, 'memory': memory}

    def availability(entries):
        statuses = [entry.get('status') for entry in entries]
        status = 'AVAILABLE' if 'AVAILABLE' in statuses else ('PERMISSION_DENIED' if 'PERMISSION_DENIED' in statuses else 'NOT_AVAILABLE')
        return {'status': status, 'reason': 'see attribute details; no interface is not a numeric zero'}
    batteries = [item for item in supplies if 'battery' in item]
    data['capabilities'] = {
        'system_battery': {'status': 'AVAILABLE' if batteries else 'NOT_AVAILABLE', 'reason': 'system battery detection; not a power validation'},
        'battery_power': availability([item['attributes'][key] for item in batteries for key in ('power_now', 'current_now')]),
        'cpufreq': availability([attrs['scaling_driver'] for attrs in cpu.values()]),
        'epp': availability([attrs['energy_performance_preference'] for attrs in cpu.values()]),
        'cpu_idle': availability([attrs['usage'] for attrs in idle.values()]),
        'gpu': availability([item['attributes']['vendor'] for item in gpu]),
        'package_energy': availability([attrs['energy_uj'] for attrs in energy.values()])}
    return data


def delta(before, after):
    elapsed = after['monotonic_seconds'] - before['monotonic_seconds']
    result = {'elapsed_seconds': elapsed, 'battery': {}, 'package_energy': {}, 'cpu_idle': {}}
    if elapsed <= 0:
        raise ValueError('non-positive measurement interval')
    first = {item['device']: item for item in before['power_supplies']}
    for item in after['power_supplies']:
        if 'battery' not in item or item['device'] not in first:
            continue
        previous = first[item['device']]
        start, end = previous.get('battery', {}).get('energy_wh'), item['battery']['energy_wh']
        discharging = all(value['attributes']['status'].get('value') == 'Discharging' for value in (previous, item))
        value = {'instantaneous_power_w': item['battery']['power_w'], 'status': 'NOT_AVAILABLE',
                 'reason': 'requires positive energy decrease and Discharging at both endpoints; power-source changes between samples remain unverified'}
        if discharging and start is not None and end is not None and start > end:
            value = {'status': 'OBSERVED', 'energy_used_wh': start-end, 'average_discharge_w': (start-end)*3600/elapsed,
                     'scope': 'battery energy estimate over sampled interval; not a device-by-device meter'}
        result['battery'][item['device']] = value
    for name, attrs in after['package_energy'].items():
        start = number(before['package_energy'].get(name, {}).get('energy_uj', {}))
        end = number(attrs.get('energy_uj', {}))
        result['package_energy'][name] = {'status': 'OBSERVED', 'average_package_w': (end-start)/1e6/elapsed} if start is not None and end is not None and end >= start else {'status': 'NOT_AVAILABLE', 'reason': 'counter absent, unreadable, reset or wrapped; not corrected speculatively'}
    for name, attrs in after['cpu_idle'].items():
        previous = before['cpu_idle'].get(name, {})
        values = {}
        for key in ('usage', 'time'):
            a, b = number(previous.get(key, {})), number(attrs.get(key, {}))
            values[key + '_delta'] = b-a if a is not None and b is not None and b >= a else None
        result['cpu_idle'][name] = values
    a, b = before['counters'], after['counters']
    total = b.get('cpu_total', 0) - a.get('cpu_total', 0)
    result['cpu_busy_percent'] = 100*(b['cpu_busy']-a['cpu_busy'])/total if total > 0 else None
    for key in ('intr', 'ctxt'):
        result[key + '_per_second_proxy'] = (b[key]-a[key])/elapsed if key in a and key in b and b[key] >= a[key] else None
    return result


def runtime_graphics(reader):
    """Bounded, on-demand upstream queries. No screenshots, policies or raw logs."""
    result={'opengl':{'status':'NOT_AVAILABLE'},'vaapi':{'status':'NOT_AVAILABLE'},
            'scope':'API capabilities only; real video playback/power requires a hardware test'}
    if reader.root != Path('/') or not os.environ.get('DISPLAY'):
        return result
    for key,args in (('opengl',['glxinfo','-B']),('vaapi',['vainfo'])):
        if not shutil.which(args[0]):continue
        try:
            proc=subprocess.run(args,capture_output=True,text=True,timeout=4,env={**os.environ,'LC_ALL':'C'})
            if proc.returncode:
                result[key]={'status':'QUERY_FAILED','reason':'upstream query failed; no automatic elevation'};continue
            if key=='opengl':
                lines=[line.strip() for line in proc.stdout.splitlines() if line.strip().startswith(('direct rendering:','OpenGL vendor string:','OpenGL renderer string:','Accelerated:'))]
                software=any(word in proc.stdout.lower() for word in ('llvmpipe','softpipe','swrast'))
                result[key]={'status':'AVAILABLE','acceleration':'SOFTWARE' if software else 'HARDWARE_REPORTED',
                             'summary':lines,'validation':'renderer report, not an energy benchmark'}
            else:
                # Decode entrypoints only; a codec profile alone may be encode-only.
                profiles=sorted(set(re.findall(r'(VAProfile[A-Za-z0-9_]+)\s*:\s*VAEntrypointVLD',proc.stdout)))
                result[key]={'status':'AVAILABLE' if profiles else 'NO_DECODE_PROFILES','decode_profiles':profiles,
                             'validation':'driver advertises decoding; real playback NOT TESTED'}
        except subprocess.TimeoutExpired:result[key]={'status':'TIMED_OUT'}
        except (OSError,UnicodeError):result[key]={'status':'READ_ERROR'}
    return result


def compressed_memory(reader):
    devices=[]
    swaps=reader.read('/proc/swaps')
    active={Path(line.split()[0]).name for line in swaps.get('value','').splitlines()[1:] if line.split() and re.fullmatch(r'/dev/zram\d+',line.split()[0])}
    for path in reader.glob('/sys/block/zram[0-9]*'):
        if not re.fullmatch(r'zram\d+',path.name):continue
        base='/'+str(path.relative_to(reader.root))
        attrs=reader.attributes(base,('disksize','comp_algorithm','mm_stat'))
        fields=attrs['mm_stat'].get('value','').split()
        numeric=[int(value) for value in fields] if fields and all(value.isdigit() for value in fields) else []
        used=numeric[2] if len(numeric)>=3 else None
        devices.append({'device':path.name,'active_swap':path.name in active,'attributes':attrs,
                        'original_bytes':numeric[0] if numeric else None,'memory_used_bytes':used,
                        'effective_ratio':numeric[0]/used if used and numeric else None})
    return {'status':'AVAILABLE' if devices else 'NOT_AVAILABLE','devices':devices,
            'swappiness':reader.read('/proc/sys/vm/swappiness'),
            'policy':'observed only; no swap size/compressor/swappiness changes'}


def collect(reader, seconds=0, interval=5):
    first = snapshot(reader)
    dmi = reader.attributes('/sys/class/dmi/id', ('sys_vendor', 'product_name', 'product_version', 'bios_vendor', 'bios_version', 'bios_date'))
    modules = reader.read('/proc/modules')
    wanted = {'amdgpu', 'i915', 'xe', 'nouveau', 'nvidia', 'amd_pstate',
              'ideapad_laptop', 'thinkpad_acpi', 'asus_wmi', 'dell_laptop', 'hp_wmi',
              'nvme', 'kvm', 'kvm_amd', 'kvm_intel'}
    loaded = [line.split()[0] for line in modules.get('value', '').splitlines() if line.split() and line.split()[0] in wanted]
    conservation = {}
    for path in reader.glob('/sys/bus/platform/devices/*/conservation_mode'):
        conservation[f'platform-{len(conservation)}'] = reader.read('/' + str(path.relative_to(reader.root)))
    identity = {}
    cpuinfo = reader.read('/proc/cpuinfo')
    for line in cpuinfo.get('value', '').splitlines():
        if ':' in line:
            key, value = (part.strip() for part in line.split(':', 1))
            if key in ('vendor_id', 'model name') and key not in identity:
                identity[key] = value
    nvme = []
    for path in reader.glob('/sys/class/nvme/nvme*'):
        base = '/' + str(path.relative_to(reader.root))
        nvme.append(reader.attributes(base, ('model', 'firmware_rev', 'state')))
    report = {'schema': 1, 'created_utc': datetime.now(timezone.utc).isoformat(),
              'privacy': 'allowlist; no hostname, username, serial, UUID, MAC, network addresses, kernel command line or raw journals',
              'policy': 'READ ONLY; no EPP/ASPM/boost/suspend/charge-limit writes, automatic root elevation, daemon or network requests',
              'cpu_identity': identity, 'nvme': nvme,
              'graphics_runtime':runtime_graphics(reader),'compressed_memory':compressed_memory(reader),
              'npu':{'status':'DETECTED_NOT_VALIDATED' if reader.glob('/dev/accel/accel[0-9]*') else 'NOT_AVAILABLE',
                     'note':'device node is not a successful inference test; no runtime/model installed'},
              'units': {'cpufreq': 'kHz', 'cpu_idle_time': 'microseconds', 'battery_energy': 'microWh raw / Wh converted', 'battery_power': 'microW raw / W converted'},
              'kernel': platform.release() if reader.root == Path('/') else 'FIXTURE', 'dmi': dmi,
              'firmware': {'validation': 'NOT_TESTED: version detection is not a firmware update/security audit'},
              'amd_pstate_status': reader.read('/sys/devices/system/cpu/amd_pstate/status'),
              'platform_profile': reader.read('/sys/firmware/acpi/platform_profile'),
              'platform_profile_choices': reader.read('/sys/firmware/acpi/platform_profile_choices'),
              'conservation_mode': conservation or {'status': 'NOT_AVAILABLE', 'reason': 'Lenovo interface not exposed'},
              'loaded_allowlisted_modules': loaded,
              'sleep': reader.attributes('/sys/power', ('state', 'mem_sleep', 'disk')),
              'suspend_resume_validation': 'NOT_TESTED: advertised states are not suspend/resume validation',
              'hardware_validation': 'NOT_TESTED: detected interfaces do not establish Lenovo/AMD model compatibility',
              'snapshot': first, 'measurement': {'status': 'NOT_REQUESTED', 'samples': []}}
    if seconds:
        start, previous = time.monotonic(), first
        samples = []
        while time.monotonic() - start < seconds:
            time.sleep(min(interval, max(0, seconds-(time.monotonic()-start))))
            current = snapshot(reader)
            samples.append(delta(previous, current))
            previous = current
        report['measurement'] = {'status': 'OBSERVED', 'requested_seconds': seconds, 'interval_seconds': interval,
                                 'scope': 'sampled host conditions; record display brightness/refresh, workload, AC state and battery health externally', 'samples': samples}
    return report


def markdown(report, include_json=True):
    lines = ['# Kokage 하드웨어 진단', '', report['policy'], '',
             '지원 상태는 AVAILABLE / NOT_AVAILABLE / PERMISSION_DENIED / READ_ERROR로 구분합니다.',
             '미지원은 0이 아닙니다. 인터페이스 존재는 실기기 검증 합격을 뜻하지 않습니다.',
             '보고서에는 식별자를 수집하지 않지만 공개 전 기종/펌웨어 및 측정 조건을 검토하세요.', '',
             '배터리 Wh·W는 커널 추정치이며 CPU 패키지 W와 전체 시스템 소비전력은 다릅니다.',
             'CPU idle usage/time 차이와 interrupt/context-switch 대체 지표를 구분합니다.',
             '화면 밝기/주사율·작업·네트워크·전원 상태는 비교 실험 시 별도로 기록하세요.', '',
             '## 인터페이스 상태', '']
    def shown(item):
        return json.dumps(item.get('value', item.get('status', 'NOT_AVAILABLE')), ensure_ascii=False)
    lines += ['', 'CPU: ' + json.dumps(report['cpu_identity'], ensure_ascii=False),
              '기종: ' + shown(report['dmi']['sys_vendor']) + ' / ' + shown(report['dmi']['product_name']),
              'BIOS: ' + shown(report['dmi']['bios_version']),
              'AMD pstate: ' + shown(report['amd_pstate_status']),
              'Platform profile: ' + shown(report['platform_profile']),
              'GL/영상 API: ' + json.dumps(report['graphics_runtime'],ensure_ascii=False),
              '압축 메모리: ' + json.dumps(report['compressed_memory'],ensure_ascii=False),
              'NPU: ' + report['npu']['status'] + ' (장치 인식과 추론 성공은 별도)',
              '절전 광고 상태: ' + shown(report['sleep']['mem_sleep']), '',
              '| 기능 | 상태 |', '|---|---|']
    lines += [f"| {name} | {value['status']} |" for name, value in report['snapshot']['capabilities'].items()]
    memory = report['snapshot']['memory']
    if 'MemTotal_kib' in memory and 'MemAvailable_kib' in memory:
        lines += ['', f"스냅샷 RAM used: {(memory['MemTotal_kib']-memory['MemAvailable_kib'])/1024:.2f} MiB (MemTotal-MemAvailable)."]
    for item in report['snapshot']['power_supplies']:
        if 'battery' in item:
            values = item['battery']
            lines += ['', f"배터리 {item['device']}: Wh={values['energy_wh']}, W={values['power_w']}, health %={values['health_percent']} ({values['power_method']})."]
    if include_json:
        lines += ['', '## 상세 데이터', '', '```json', json.dumps(report, ensure_ascii=False, indent=2), '```']
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description='Kokage 읽기 전용 하드웨어/배터리 진단 (정책 변경 없음)')
    parser.add_argument('--seconds', type=int, default=0, help='0=스냅샷, 1..3600=소비전력/CPU/idle 표본 수집')
    parser.add_argument('--interval', type=int, default=5, help='표본 간격 1..60초')
    parser.add_argument('--output', type=Path, help='출력 파일 접두사 (.json/.md 생성, 덮어쓰기 거부)')
    parser.add_argument('--interactive', action='store_true', help='메뉴 실행 후 결과를 읽을 수 있도록 Enter 대기')
    args = parser.parse_args()
    if not 0 <= args.seconds <= 3600 or not 1 <= args.interval <= 60:
        parser.error('seconds=0..3600, interval=1..60')
    report = collect(Reader(), args.seconds, args.interval)
    if args.output:
        paths = [Path(str(args.output)+suffix) for suffix in ('.json', '.md')]
        if any(path.exists() for path in paths):
            parser.error('출력 파일이 이미 있습니다. 다른 이름을 선택하세요.')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        for path, text in zip(paths, (json.dumps(report, ensure_ascii=False, indent=2)+'\n', markdown(report))):
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
                stream.write(text)
        print('진단 완료: JSON/Markdown 보고서를 저장했습니다. 전력 정책은 변경하지 않았습니다.')
    else:
        print(markdown(report, include_json=not args.interactive))
    if args.interactive:
        input('\n확인 후 Enter를 누르면 닫힙니다. ')


if __name__ == '__main__':
    main()
