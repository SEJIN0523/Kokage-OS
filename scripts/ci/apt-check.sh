#!/bin/sh
# Disposable guest only, after metrics and the normal authenticated GUI closes.
set -eu
dir=/run/kokage-ci
test "$(id -u)" -eq 0
test "$(cat "$dir/mode")" = installed
exec > "$dir/apt.log" 2>&1
stage=0
# shellcheck disable=SC2317
finish() {
    result=$?
    python3 - "$result" "$stage" <<'PY'
import base64,json,pathlib,sys
stage=int(sys.argv[2]);data={'status':'PASS' if sys.argv[1]=='0' else 'FAIL',
    'signed_index_refresh':'PASS' if stage>=1 else 'FAIL',
    'real_install_and_execute':'PASS' if stage>=2 else 'NOT TESTED',
    'remove_test_package':'PASS' if stage>=3 else 'NOT TESTED',
    'upgrade_plan':'PASS' if stage>=4 else 'NOT TESTED',
    'scope':'official configured APT sources; disposable guest hello package; no signature overrides or release policy changes'}
raw=json.dumps(data).encode();pathlib.Path('/run/kokage-ci/apt-result.json').write_bytes(raw)
with open('/dev/ttyS0','w') as stream:print('KOKAGE_APT_RESULT '+base64.b64encode(raw).decode(),file=stream)
PY
}
trap finish EXIT
timeout 60 apt-get -o APT::Update::Error-Mode=any update
stage=1
timeout 45 apt-get -o DPkg::Lock::Timeout=25 --yes --no-install-recommends install hello
LC_ALL=C hello | grep -Fxq 'Hello, world!'
stage=2
timeout 30 apt-get --yes remove hello
stage=3
apt-get --simulate upgrade > "$dir/upgrade-plan.log"
stage=4
