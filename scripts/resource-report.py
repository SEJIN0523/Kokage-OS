"""Compare measured CI resources and exact package costs without hardware claims."""
import argparse
import collections
import json
import pathlib


def packages(path):
    data = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        parts = line.split()
        if len(parts) >= 2:
            data[parts[0].split(':')[0]] = parts[1]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=pathlib.Path)
    args = parser.parse_args()
    directory = args.directory
    records = []
    for path in directory.rglob('result-*.json'):
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('status') == 'PASS':
            records.append(data)
    baseline = next((item for item in records if item['mode'] == 'baseline'), None)
    comparison = {'scope': 'CI VM only; 60s settle, 3 x 10s idle samples; probe processes excluded',
                  'baseline': baseline, 'desktop': []}
    lines = ['# Phase 2 resource evidence', '', comparison['scope'], '',
             '| Mode | Firmware | RAM used MiB | PSS MiB | Available MiB | CPU % | System/user services | Root used bytes |',
             '|---|---|---:|---:|---:|---:|---|---:|']
    for record in sorted(records, key=lambda item: (item['mode'], item['firmware'])):
        used = f"{record['ram_used_kib_mean']/1024:.2f}" if 'ram_used_kib_mean' in record else 'NOT MEASURED'
        lines.append(f"| {record['mode']} | {record['firmware']} | {used} | {record['idle_pss_kib_mean']/1024:.2f} | {record['available_kib_mean']/1024:.2f} | {record['cpu_percent_mean']:.3f} | {record['system_services']}/{record['user_services']} | {record['root_used_bytes']} |")
        if record['mode'] != 'baseline':
            item = dict(record)
            if baseline:
                item['added_pss_kib'] = record['idle_pss_kib_mean'] - baseline['idle_pss_kib_mean']
                item['cpu_percent_delta'] = record['cpu_percent_mean'] - baseline['cpu_percent_mean']
            costs = collections.Counter()
            for line in record['pss_processes_tsv'].splitlines():
                name, value = line.rsplit('\t', 1)
                costs[name] += int(value)
            item['top_pss_kib'] = costs.most_common(20)
            comparison['desktop'].append(item)
    baseline_packages = list(directory.rglob('phase1-packages.tsv'))
    current_packages = list(directory.rglob('package-sizes.tsv'))
    if baseline_packages and current_packages:
        previous = packages(baseline_packages[0])
        current = packages(current_packages[0])
        added = sorted(set(current) - set(previous))
        removed = sorted(set(previous) - set(current))
        sizes = {line.split('\t')[0]: int(line.split('\t')[2]) for line in current_packages[0].read_text().splitlines()}
        comparison['packages'] = {'added': added, 'removed': removed,
                                  'version_changed': {name: [previous[name], current[name]] for name in sorted(set(current) & set(previous)) if previous[name] != current[name]},
                                  'added_installed_kib': sum(sizes[name] for name in added),
                                  'largest_added': sorted(((name, sizes[name]) for name in added), key=lambda item: item[1], reverse=True)[:30]}
        lines += ['', f'Added packages: {len(added)}; removed: {len(removed)}; added package Installed-Size: {comparison["packages"]["added_installed_kib"]} KiB.', '',
                  'Largest additions (package metadata, not filesystem usage):', '']
        lines += [f'- {name}: {size} KiB' for name, size in comparison['packages']['largest_added']]
    (directory / 'comparison.json').write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (directory / 'comparison.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
