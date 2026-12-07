#!/usr/bin/python3
"""One-shot read-only settings data; no background polling or policy writes."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from diagnostics import Reader, collect, number


def text(record):
    return record.get('value', {'NOT_AVAILABLE': '지원되지 않음 / 정보 없음',
                                'PERMISSION_DENIED': '읽기 권한 없음'}.get(record.get('status'), '읽기 실패'))


def energy(attrs, key):
    value = number(attrs.get(key, {}))
    return f'{value / 1e6:.2f} Wh' if value is not None else '정보 없음 (기기 미지원)'


def hardware():
    report = collect(Reader())
    snap = report['snapshot']
    memory = snap['memory']
    rows = [('운영체제', 'Kokage OS · Debian 13 Stable'), ('커널', report['kernel']),
            ('지원 아키텍처', 'AMD / Intel x86-64'),
            ('제조사 / 모델', text(report['dmi']['sys_vendor']) + ' / ' + text(report['dmi']['product_name'])),
            ('CPU', report['cpu_identity'].get('model name', '정보 없음')),
            ('메모리', f"{memory['MemTotal_kib']/1024/1024:.2f} GiB" if 'MemTotal_kib' in memory else '정보 없음'),
            ('사용 가능한 메모리', f"{memory['MemAvailable_kib']/1024:.0f} MiB" if 'MemAvailable_kib' in memory else '정보 없음'),
            ('펌웨어', text(report['dmi']['bios_version']))]
    sections = [{'title': '시스템', 'rows': rows}]
    first_cpu = next(iter(snap['cpufreq'].values()), {})
    power = [('CPU 전원 드라이버', text(first_cpu.get('scaling_driver', {}))),
             ('플랫폼 전원 모드', text(report['platform_profile'])),
             ('지원 절전 방식', text(report['sleep']['mem_sleep'])),
             ('CPU Idle 정보', '지원됨' if snap['capabilities']['cpu_idle']['status']=='AVAILABLE' else '인터페이스가 노출되지 않음'),
             ('GPU 정보', '지원됨' if snap['capabilities']['gpu']['status']=='AVAILABLE' else '인터페이스가 노출되지 않음')]
    if report['cpu_identity'].get('vendor_id') == 'AuthenticAMD':
        power.append(('AMD P-state', text(report['amd_pstate_status'])))
    for name, attrs in snap['cpufreq'].items():
        power += [(name + ' 드라이버', text(attrs['scaling_driver'])),
                  (name + ' EPP', text(attrs['energy_performance_preference']))]
        if len(power) >= 9:
            break
    for item in snap['gpu']:
        power += [('GPU ' + item['device'], item['driver']),
                  ('GPU 전원 상태', text(item['attributes']['power/runtime_status']))]
    gl=report['graphics_runtime']['opengl'];video=report['graphics_runtime']['vaapi']
    power += [('그래픽 합성 / 가속',gl.get('acceleration',gl['status'])),
              ('OpenGL 장치',' / '.join(gl.get('summary',[])) or '정보 없음 / 미지원'),
              ('영상 디코딩 API',', '.join(video.get('decode_profiles',[])) or video['status']),
              ('NPU', '장치 감지 · 실제 추론 미검증' if report['npu']['status']=='DETECTED_NOT_VALIDATED' else '장치 정보 없음 / 미지원')]
    sections.append({'title': '전원 · GPU', 'rows': power})
    compressed=report['compressed_memory'];compression=[]
    for item in compressed['devices']:
        used=item['memory_used_bytes'];ratio=item['effective_ratio']
        compression.append((item['device'],('swap 사용 중' if item['active_swap'] else 'swap 비활성')+
            (f' · 실제 RAM {used/1024/1024:.1f} MiB' if used is not None else ' · 사용량 정보 없음')+
            (f' · 실효 압축 {ratio:.2f}:1' if ratio is not None else '')))
    sections.append({'title':'압축 메모리 · 기존 정책 유지','rows':compression or [('zram','비활성 / 정보 없음 · 자동 활성화하지 않음')]})
    batteries = []
    for item in snap['power_supplies']:
        if 'battery' not in item:
            continue
        attrs, battery = item['attributes'], item['battery']
        health = battery['health_percent']
        watts = battery['power_w']
        capacity = number(attrs.get('capacity', {}))
        status = text(attrs['status'])
        status = {'Charging':'충전 중','Discharging':'배터리 사용 중','Full':'충전 완료','Not charging':'충전 대기','Unknown':'알 수 없음'}.get(status,status)
        rows = [('상태', status), ('충전량', f'{capacity:g}%' if capacity is not None else '정보 없음'),
                ('설계 용량', energy(attrs, 'energy_full_design')),
                ('완전 충전 용량', energy(attrs, 'energy_full')),
                ('건강도', f'{health:.1f}%' if health is not None else '정보 없음'),
                ('충전 사이클', text(attrs['cycle_count'])),
                ('순간 전력', f'{watts:.2f} W (커널 추정)' if watts is not None else '정보 없음')]
        if number(attrs.get('charge_full', {})) is not None:
            rows.append(('전하량', text(attrs['charge_full']) + ' µAh / 설계 ' + text(attrs['charge_full_design']) + ' µAh'))
        batteries.append({'title': '배터리', 'rows': rows})
    sections += batteries or [{'title': '배터리', 'rows': [('지원 상태', '배터리가 감지되지 않았습니다. 데스크톱 PC이거나 기기에서 배터리 정보를 제공하지 않을 수 있습니다.')]}]
    return {'sections': sections, 'note': '시스템이 제공하는 정보를 표시합니다. 새로 고침 시 업데이트되며, 이 화면에서 전원 정책이나 충전 제한을 변경하지 않습니다.'}


def storage():
    data = subprocess.run(['lsblk', '--json', '--bytes', '--output',
                           'PATH,TYPE,SIZE,FSTYPE,MOUNTPOINTS,RM,RO,TRAN,MODEL'],
                          check=True, capture_output=True, text=True, timeout=8)
    result = []

    def system_volume(device):
        home = str(Path.home())
        for mount in device.get('mountpoints', []):
            if not mount:
                continue
            if mount in ('/', '/home', '/usr', '/var', '/boot', '/run', '/etc', '/opt', '/tmp', '/dev', '/sys', '/proc') or mount.startswith(('/boot/', '/usr/', '/var/', '/run/live/')) or home == mount or home.startswith(mount.rstrip('/') + '/'):
                return True
        return any(system_volume(child) for child in device.get('children', []))

    def visit(device, inherited=''):
        kind = device.get('type')
        if kind in ('loop', 'rom'):
            return
        # QEMU and some older PCs expose an empty floppy controller as a
        # fictitious 4 KiB drive. Show real inserted media, omit empty slots.
        if device['path'].startswith('/dev/fd') and not device.get('fstype') and not any(device.get('mountpoints', [])):
            return
        transport = device.get('tran') or inherited
        mounts = [p for p in device.get('mountpoints', []) if p and p.startswith('/')]
        available = total = None
        for mount in mounts:
            try:
                usage = shutil.disk_usage(mount)
                available, total = usage.free, usage.total
                break
            except OSError:
                pass
        result.append({'device': device['path'], 'kind': kind, 'size': device.get('size'),
                       'filesystem': device.get('fstype') or '파일시스템 없음', 'mounts': mounts,
                       'available': available, 'total': total, 'removable': bool(device.get('rm')),
                       'readonly': bool(device.get('ro')), 'transport': transport,
                       'model': (device.get('model') or '').strip(), 'system': system_volume(device)})
        for child in device.get('children', []):
            visit(child, transport)
    for device in json.loads(data.stdout)['blockdevices']:
        visit(device)
    return {'volumes': result, 'note': '마운트와 안전 제거는 UDisks2/Polkit를 사용합니다. 루트·홈·시스템 볼륨은 이 화면에서 해제하지 않습니다. 느린 장치는 취소할 수 있습니다.'}


def recovery():
    rows = []
    for title, args, empty in (
            ("시스템 서비스", ["systemctl", "--failed", "--no-legend", "--plain", "--no-pager"], "실패한 서비스 없음"),
            ("패키지 상태", ["dpkg", "--audit"], "미완료 패키지 없음")):
        result = subprocess.run(args, capture_output=True, text=True, timeout=4)
        rows.append((title, (result.stdout.strip() or empty) if result.returncode == 0 else "상태 조회 실패"))
    return {"sections": [{"title": "복구 상태 확인", "rows": rows}]}


def network():
    result = subprocess.run(['nmcli', '-t', '-f', 'DEVICE,TYPE,STATE', 'device'],
                            capture_output=True, text=True, timeout=6)
    bluetooth = Path('/sys/class/bluetooth')
    return {'sections': [{'title': '네트워크 장치', 'rows': [('연결 상태', result.stdout.strip().replace('disconnected', '연결 안 됨').replace('connected', '연결됨').replace('ethernet', '유선').replace('wifi', 'Wi-Fi') or 'NetworkManager 정보를 읽을 수 없습니다.'),
                              ('Bluetooth', '어댑터 감지됨' if bluetooth.exists() and list(bluetooth.iterdir()) else '어댑터가 없거나 드라이버가 지원하지 않습니다.')]}],
            'note': 'Wi-Fi 연결은 상단 네트워크 아이콘 또는 연결 설정에서 관리합니다. MAC·IP 주소는 이 요약에서 수집하지 않습니다.'}


if __name__ == '__main__':
    try:
        value = {'hardware': hardware, 'storage': storage, 'network': network, 'updates': recovery}[sys.argv[1]]()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        value = {'error': '정보를 읽을 수 없습니다. 장치 연결과 지원 상태를 확인하세요.', 'reason': type(error).__name__}
    print(json.dumps(value, ensure_ascii=False))
