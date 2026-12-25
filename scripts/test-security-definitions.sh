#!/bin/bash
set -euo pipefail
[[ ${KOKAGE_SECURITY_TEST_CONTAINER:-} == 1 && -f /.dockerenv && $EUID == 0 ]]
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates clamav clamav-freshclam python3 procps time
install -Dm0755 /src/config/includes.chroot/usr/bin/kokage-security /usr/bin/kokage-security
install -Dm0644 /src/config/includes.chroot/usr/lib/kokage/security_policy.py /usr/lib/kokage/security_policy.py
install -Dm0644 /src/config/includes.chroot/etc/clamav/kokage-freshclam.conf /etc/clamav/kokage-freshclam.conf
fixture=$(mktemp -d)
chmod 0755 "$fixture"
printf 'Kokage clean file\n' > "$fixture/clean.txt"
# EICAR includes literal dollar signs and a backslash.
# shellcheck disable=SC2016
printf '%s' 'X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*' > "$fixture/eicar.txt"
test "$(wc -c < "$fixture/eicar.txt")" -eq 68

run_scan() {
    /usr/bin/time -v runuser -u nobody -- kokage-security scan custom "$1"
}

clamscan --version
if ! compgen -G '/var/lib/clamav/daily.c?d' >/dev/null; then
    code=0
    run_scan "$fixture/clean.txt" || code=$?
    test "$code" -eq 2
    echo 'PASS: missing database rejected before invoking the scanner'
fi

code=0
timeout 150 runuser -u clamav -- freshclam --stdout --config-file=/etc/clamav/kokage-freshclam.conf || code=$?
if [ "$code" -ne 0 ]; then
    printf 'BLOCKED: official ClamAV definitions update returned %s\n' "$code"
    exit 0
fi
clamscan --version
test "$(runuser -u nobody -- clamscan --version)" != ''
run_scan "$fixture/clean.txt"
code=0
run_scan "$fixture/eicar.txt" || code=$?
test "$code" -eq 1
test -f "$fixture/eicar.txt"
printf 'permission fixture\n' > "$fixture/denied.txt"
chmod 000 "$fixture/denied.txt"
code=0
run_scan "$fixture/denied.txt" || code=$?
test "$code" -eq 2
echo 'PASS: official definitions detect EICAR, clean files complete, and unreadable files fail'

code=0
timeout --kill-after=3 0.3 runuser -u nobody -- kokage-security scan custom "$fixture/clean.txt" || code=$?
if [ "$code" -eq 124 ]; then
    if pgrep -x clamscan; then echo 'FAIL: scan process remained after cancellation'; exit 1; fi
    echo 'PASS: cancellation left no scanner process'
else
    echo "NOT TESTED: scan finished before cancellation (exit $code)"
fi
