"""Synthetic sysfs unit/unsupported/privacy tests; never touch hardware controls."""
import importlib.util
from pathlib import Path
import tempfile
from unittest.mock import patch

source = Path(__file__).resolve().parents[1] / 'config/includes.chroot/usr/lib/kokage/diagnostics.py'
spec = importlib.util.spec_from_file_location('diagnostics', source)
diagnostics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostics)


def attrs(**values):
    return {name: {'status': 'AVAILABLE', 'value': str(value)} for name, value in values.items()}


values = diagnostics.battery_values(attrs(energy_now=40000000, energy_full=45000000, energy_full_design=50000000, power_now=12500000))
assert values['energy_wh'] == 40 and values['health_percent'] == 90 and values['power_w'] == 12.5
assert diagnostics.battery_values(attrs(current_now=1000000, voltage_now=12000000))['power_w'] == 12
assert diagnostics.battery_values({})['power_w'] is None
assert diagnostics.battery_values(attrs(power_now=0))['power_w'] == 0
with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    battery = root / 'sys/class/power_supply/hid-AA-BB-CC-DD-EE-FF-battery'
    battery.mkdir(parents=True)
    for key, value in {'type': 'Battery', 'scope': 'System', 'status': 'Discharging', 'energy_now': '40000000', 'power_now': '10000000'}.items():
        (battery / key).write_text(value)
    (root / 'proc').mkdir()
    (root / 'proc/stat').write_text('cpu 10 0 10 80 0 0 0 0\nintr 20\nctxt 30\n')
    before = {str(path): path.read_bytes() for path in root.rglob('*') if path.is_file()}
    reader = diagnostics.Reader(root)
    report = diagnostics.collect(reader)
    import json
    assert 'AA-BB' not in json.dumps(report)
    assert report['snapshot']['capabilities']['system_battery']['status'] == 'AVAILABLE'
    assert report['snapshot']['capabilities']['cpufreq']['status'] == 'NOT_AVAILABLE'
    assert '## 인터페이스 상태' in diagnostics.markdown(report, include_json=False)
    assert report['amd_pstate_status']['status'] == 'NOT_AVAILABLE'
    assert before == {str(path): path.read_bytes() for path in root.rglob('*') if path.is_file()}
    with patch.object(Path, 'read_text', side_effect=PermissionError):
        assert reader.read('/sys/protected')['status'] == 'PERMISSION_DENIED'
    first = diagnostics.snapshot(reader)
    last = diagnostics.snapshot(reader)
    first['monotonic_seconds'], last['monotonic_seconds'] = 1, 361
    last['power_supplies'][0]['battery']['energy_wh'] = 39
    result = diagnostics.delta(first, last)['battery']['supply-0']
    assert result['status'] == 'OBSERVED' and result['average_discharge_w'] == 10
    last['power_supplies'][0]['attributes']['status']['value'] = 'Charging'
    assert diagnostics.delta(first, last)['battery']['supply-0']['status'] == 'NOT_AVAILABLE'
print('PASS: micro-unit conversions, discharge interval, missing/zero, permission, privacy allowlist and no sysfs writes')
