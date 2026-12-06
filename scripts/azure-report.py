"""Require paired regressions and report measured costs without power claims."""
import argparse
import collections
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('directory', type=Path)
directory = parser.parse_args().directory
records = {}
for path in (directory / 'evidence').rglob('result-*.json'):
    variant = next(part for part in path.parts if part in ('phase3', 'azure'))
    data = json.loads(path.read_text(encoding='utf-8'))
    assert data['input']['svg_supported'] and data['input']['logo_rendered'] and data['extended']['gtk']['logo_rendered']
    assert data['status'] == 'PASS' and data['network_audio'] == 'PASS'
    assert data['input']['input_matches'] and data['input']['font_korean']
    if data['mode'] == 'installed':
        assert data['graphical_login'] == 'PASS'
    records[(variant, data['mode'], data['firmware'])] = data
assert len(records) == 8, 'Need both firmwares, modes and variants'
lines = ['# Azure Alpha paired measurements', '',
         'Same runner per firmware, sequential Phase 3 then Azure; KVM 2 vCPU/2048 MiB.',
         'One boot per profile, 60s settle + 3x10s samples. No physical power conclusion.', '',
         '| Variant | Mode | Firmware | RAM MiB | PSS MiB | CPU % | Guest session-ready s | QTerminal median ms | PCManFM median ms |',
         '|---|---|---|---:|---:|---:|---:|---:|---:|']
comparisons = []
for key, record in sorted(records.items()):
    variant, mode, firmware = key
    ext = record['extended']
    apps = ext['apps']
    lines.append(f"| {variant} | {mode} | {firmware} | {record['ram_used_kib_mean']/1024:.2f} | {record['idle_pss_kib_mean']/1024:.2f} | {record['cpu_percent_mean']:.3f} | {float(ext['session_ready_uptime']):.2f} | {apps['qterminal']['median_ms']:.2f} | {apps['pcmanfm-qt']['median_ms']:.2f} |")
    if variant == 'azure':
        assert record['input']['svg_supported'] and record['input']['logo_rendered'] and ext['gtk']['logo_rendered']
        assert record['input']['window_color'] == '#0b1020'
        assert record['input']['text_color'] == '#eaf2fc'
        assert ext['gtk']['theme'] == 'Kokage-Azure-Dark'
        assert [round(channel*255) for channel in ext['gtk']['window_color'][:3]] == [11,16,32]
        assert ext['diagnostics']['schema'] == 1 and ext['diagnostics']['measurement']['status'] == 'OBSERVED'
        assert 'quicklaunch' not in re.search(r'^plugins=(.*)$', ext['panel'], re.M)[1], 'Empty drop target returned'
        assert ext['power_settings'].get('enablebatterywatcher') == 'false', 'VM battery default missing'
        previous = records[('phase3', mode, firmware)]
        comparisons.append({'mode': mode, 'firmware': firmware,
                            'same_cpu_model': record['cpu_model'] == previous['cpu_model'],
                            'ram_delta_mib': (record['ram_used_kib_mean']-previous['ram_used_kib_mean'])/1024,
                            'pss_delta_mib': (record['idle_pss_kib_mean']-previous['idle_pss_kib_mean'])/1024,
                            'cpu_delta_percent': record['cpu_percent_mean']-previous['cpu_percent_mean']})
        assert comparisons[-1]['same_cpu_model'], 'CPU model changed within pair'

packages = {}
dependencies = {}
for line in (directory / 'build/package-dependencies.tsv').read_text(encoding='utf-8').splitlines():
    name, version, size, depends, predepends, recommends = line.split('\t')
    packages[name] = {'version': version, 'installed_kib': int(size), 'depends': depends,
                      'pre_depends': predepends, 'recommends': recommends}
reverse = collections.defaultdict(set)
unresolved = {}
for name, record in packages.items():
    edges = set()
    for group in (record['depends'] + ',' + record['pre_depends']).split(','):
        alternatives = [re.match(r'\s*([a-z0-9.+-]+)', item) for item in group.split('|')]
        found = {item[1] for item in alternatives if item and item[1] in packages}
        edges.update(found)
        if group.strip() and not found:
            unresolved.setdefault(name, []).append(group.strip())
    dependencies[name] = sorted(edges)
    for target in edges:
        reverse[target].add(name)
previous = {}
for line in (directory / 'build/phase3-baseline/package-sizes.tsv').read_text(encoding='utf-8').splitlines():
    name, version, size = line.split('\t')
    previous[name] = {'version': version, 'installed_kib': int(size)}
changes = {'added': sorted(set(packages) - set(previous)), 'removed': sorted(set(previous) - set(packages)),
           'versions_changed': {name: [previous[name]['version'], packages[name]['version']]
                                for name in set(previous) & set(packages)
                                if previous[name]['version'] != packages[name]['version']}}
lines += ['', 'Package graph uses installed alternatives; virtual/unresolved dependencies are retained separately.',
          'Installed-Size is package metadata; shared closures are not added together.', '',
          '| Package | Installed KiB | Installed reverse dependencies |', '|---|---:|---|']
for name in sorted(packages, key=lambda name: packages[name]['installed_kib'], reverse=True)[:30]:
    lines.append(f"| {name} | {packages[name]['installed_kib']} | {', '.join(sorted(reverse[name]))} |")
lines += ['', f"Packages: {len(previous)} -> {len(packages)}; added {changes['added']}; removed {changes['removed']}",
          '', 'Interrupt/context-switch rates are wakeup proxies. cpu_idle exits require actual guest trace events; no events means unavailable, not zero.',
          'App timings end at the first new EWMH managed window; three observed launches, caches not dropped, not full rendering.',
          'Session-ready is guest kernel uptime when Openbox/panel/PCManFM are present; not the full VM check elapsed time.',
          'Inspect paired screenshots for warning/panel changes. Retain essential power/security/network services.',
          'UX cleanup is the intended benefit; one pair does not establish a statistically significant speed or power improvement.']
visual = []
for path in (directory / 'visual').rglob('result-*.json'):
    data = json.loads(path.read_text(encoding='utf-8'))
    tag = next(part for part in path.parts if part.startswith('azure-visual-'))
    theme, scale = tag.split('-')[2:4]
    expected = '#0b1020' if theme == 'dark' else '#f3f7fc'
    assert data['input']['svg_supported'] and data['input']['logo_rendered'] and data['extended']['gtk']['logo_rendered']
    assert data['status'] == 'PASS' and data['input']['window_color'] == expected
    assert data['input']['scale'] == int(scale) and data['extended']['gtk']['scale'] == int(scale)
    assert data['extended']['gtk']['theme'] == 'Kokage-Azure-'+theme.title()
    assert [round(value*255) for value in data['extended']['gtk']['window_color'][:3]] == [int(expected[i:i+2],16) for i in (1,3,5)]
    assert list(path.parent.glob('gtk-*.png')) and list(path.parent.glob('menu-*.png'))
    visual.append({'theme':theme, 'scale':int(scale), 'result':data})
assert len(visual) == 4, 'Need Light/Dark at 1x/2x'
report = {'visual': visual, 'records': {'/'.join(key): value for key, value in records.items()}, 'comparisons': comparisons,
          'packages': packages, 'dependency_graph': dependencies,
          'reverse_dependencies': {key: sorted(value) for key, value in reverse.items()},
          'virtual_or_unresolved': unresolved, 'package_changes': changes}
(directory / 'azure-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(directory / 'azure-report.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print('\n'.join(lines))
