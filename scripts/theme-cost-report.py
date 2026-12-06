"""Compare only appearance using identical ISO/package/tooling on each runner."""
import json
from pathlib import Path
import statistics
import sys

directory = Path(sys.argv[1])
records = {}
light_install = []
for path in directory.rglob('result-*.json'):
    profile = next(part for part in path.parts if part in ('stock', 'light', 'dark'))
    data = json.loads(path.read_text(encoding='utf-8'))
    assert data['status'] == data['network_audio'] == 'PASS'
    assert data['input']['input_matches'] and data['input']['font_korean']
    assert data['extended']['diagnostics']['measurement']['status'] == 'OBSERVED'
    expected = {'stock': '#efefef', 'light': '#f3f7fc', 'dark': '#0b1020'}[profile]
    assert data['input']['svg_supported'] and data['input']['logo_rendered'] and data['extended']['gtk']['logo_rendered']
    assert data['input']['window_color'] == expected
    if profile != 'stock':
        assert data['extended']['gtk']['theme'] == 'Kokage-Azure-'+profile.title()
        assert [round(channel*255) for channel in data['extended']['gtk']['window_color'][:3]] == [int(expected[i:i+2],16) for i in (1,3,5)]
    if data['mode'] == 'installed':
        assert profile == 'light' and data['graphical_login'] == 'PASS'
        light_install.append(data)
    else:
        records[(profile, data['firmware'])] = data
assert len(records) == 6 and len(light_install) == 2
lines = ['# Azure appearance cost, identical Alpha ISO', '',
         'One runner per firmware: stock -> dark -> light, same ISO/packages/tools, KVM 2 vCPU/2048 MiB.',
         'One boot/profile, 60s settle and 3x10s samples; not statistical speed or physical power evidence.', '',
         '| Appearance | Firmware | RAM MiB | PSS MiB | CPU % | System/user services | Guest idle exits/s |',
         '|---|---|---:|---:|---:|---|---:|']
comparisons = []
for (profile, firmware), record in sorted(records.items()):
    baseline = records[('stock', firmware)]
    assert record['cpu_model'] == baseline['cpu_model']
    wakeups = record['extended']['wakeups']
    exits = [sample.get('idle_exit_events_per_second') for sample in wakeups['samples']]
    mean_exit = statistics.mean(exits) if all(value is not None for value in exits) else None
    value = f'{mean_exit:.2f}' if mean_exit is not None else 'NOT AVAILABLE'
    lines.append(f"| {profile} | {firmware} | {record['ram_used_kib_mean']/1024:.2f} | {record['idle_pss_kib_mean']/1024:.2f} | {record['cpu_percent_mean']:.3f} | {record['system_services']}/{record['user_services']} | {value} |")
    comparisons.append({'profile': profile, 'firmware': firmware,
                        'pss_delta_mib': (record['idle_pss_kib_mean']-baseline['idle_pss_kib_mean'])/1024,
                        'ram_delta_mib': (record['ram_used_kib_mean']-baseline['ram_used_kib_mean'])/1024,
                        'cpu_delta_percent': record['cpu_percent_mean']-baseline['cpu_percent_mean']})
(directory / 'theme-cost.json').write_text(json.dumps({'light_install': light_install, 'records': {'/'.join(key): data for key,data in records.items()}, 'comparisons': comparisons}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(directory / 'theme-cost.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print('\n'.join(lines))
