#!/bin/bash
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && $EUID == 0 ]]
helper="$PWD/config/includes.chroot/usr/lib/kokage/security-firewall"
work=$(mktemp -d)
trap 'if [ -n "${http:-}" ]; then kill "$http" 2>/dev/null || true; fi; ip netns del kokage-test-peer 2>/dev/null || true; ip netns del kokage-test-host 2>/dev/null || true' EXIT
ip netns add kokage-test-host
ip netns add kokage-test-peer
ip link add kokage-test-a type veth peer name kokage-test-b
ip link set kokage-test-a netns kokage-test-host
ip link set kokage-test-b netns kokage-test-peer
for side in host peer; do ip -n "kokage-test-$side" link set lo up; done
ip -n kokage-test-host link set kokage-test-a up
ip -n kokage-test-peer link set kokage-test-b up
ip -n kokage-test-host address add 192.0.2.1/30 dev kokage-test-a
ip -n kokage-test-peer address add 192.0.2.2/30 dev kokage-test-b
ip -n kokage-test-host address add 2001:db8:1::1/64 dev kokage-test-a nodad
ip -n kokage-test-peer address add 2001:db8:1::2/64 dev kokage-test-b nodad
ip netns exec kokage-test-host nft add table inet other_owner
ip netns exec kokage-test-host python3 -m http.server 41823 --bind :: --directory "$work" > "$work/http.log" 2>&1 &
http=$!

apply() {
    ip netns exec kokage-test-host python3 - "$helper" "$work" "$@" <<'PY'
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
helper = SourceFileLoader('firewall', sys.argv[1]).load_module()
helper.STATE = Path(sys.argv[2]) / 'private'
helper.PUBLIC = Path(sys.argv[2]) / 'public'
helper.apply_command(sys.argv[3:])
PY
}

expect() {
    ip netns exec kokage-test-peer python3 - "$1" <<'PY'
import socket, sys
for host in ('192.0.2.1', '2001:db8:1::1'):
    allowed = False
    try:
        with socket.create_connection((host, 41823), timeout=1) as conn:
            conn.sendall(b'GET / HTTP/1.0\r\nHost: ci\r\n\r\n')
            allowed = conn.recv(30).startswith(b'HTTP/1.0 200')
    except (TimeoutError, ConnectionRefusedError):
        pass
    assert allowed == (sys.argv[1] == 'allow'), (host, allowed, sys.argv[1])
PY
}

for attempt in 1 2 3 4 5; do
    if expect allow 2>/dev/null; then break; fi
    sleep "$attempt"
done
expect allow
apply boot
expect block
apply edit tcp 41823 allow
expect allow
apply boot
expect allow
apply edit tcp 41823 block
expect block
apply reset
expect block
ip netns exec kokage-test-host nft list table inet other_owner
echo 'PASS: IPv4/IPv6 default deny, explicit allow/block, reload persistence, reset, foreign table retained'
