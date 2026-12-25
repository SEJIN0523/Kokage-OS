#!/bin/bash
# Real systemd upgrade path of an installed PC: published 1.0.15 -> candidate -> 1.0.15.
# Runs only on a disposable GitHub runner. $1 holds old.deb and new.deb.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true ]]
debs=$(realpath "$1")
printf 'FROM debian:13\nRUN apt-get update && apt-get install -y --no-install-recommends systemd systemd-sysv dbus\nCMD ["/sbin/init"]\n' |
    docker build -q -t kokage-systemd - >/dev/null
docker run -d --name kokage-upgrade --privileged --cgroupns=private --tmpfs /run --tmpfs /tmp -v "$debs:/in:ro" kokage-systemd >/dev/null
trap 'docker rm -f kokage-upgrade >/dev/null' EXIT
for _ in $(seq 30); do
    state=$(docker exec kokage-upgrade systemctl is-system-running 2>/dev/null || true)
    case "$state" in running|degraded) break ;; esac
    sleep 1
done
docker exec -i kokage-upgrade bash -euo pipefail <<'IN'
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
fail() { echo "FAIL: $*"; systemctl --no-pager status kokage-firewall.service || true; nft list ruleset || true; exit 1; }
# Read fully before matching: under pipefail, grep -q closing the pipe early looks like a failure.
has() { local text; text=$("${@:2}"); grep -q -- "$1" <<< "$text"; }
version() { dpkg-query -W -f='${Version}' kokage-desktop; }
secured() {
    has 'policy drop' nft list chain inet kokage_host input || fail "firewall policy missing"
    for unit in kokage-firewall.service kokage-signatures.timer; do
        systemctl is-active --quiet "$unit" || fail "$unit not active"
        systemctl is-enabled --quiet "$unit" || fail "$unit not enabled"
    done
    systemctl is-enabled --quiet apt-daily-upgrade.timer || fail "apt timer"
    for unit in clamav-freshclam.service nftables.service; do
        [ "$(systemctl is-enabled "$unit" || true)" = masked ] || fail "$unit not masked"
    done
    has 'APT::Periodic::Unattended-Upgrade "1"' apt-config dump || fail "security updates off"
}
apt-get update -qq
apt-get install -y -qq --no-install-recommends /in/old.deb >/dev/null
[ "$(version)" = 1.0.15 ]
if command -v nft >/dev/null; then fail "1.0.15 unexpectedly has nftables"; fi
apt-get install -y -qq --no-install-recommends /in/new.deb
new=$(version)
secured
echo "PASS: 1.0.15 -> $new turned on the firewall and security updates"
# An unrelated table and the user's port rule must survive reapplying the policy.
nft add table inet user_table
/usr/lib/kokage/security-firewall edit tcp 22 allow
apt-get install -y -qq --reinstall --no-install-recommends /in/new.deb >/dev/null
secured
has 'tcp dport 22 counter.*accept' nft list chain inet kokage_host input || fail "user port rule lost"
systemctl disable --now kokage-signatures.timer
apt-get install -y -qq --reinstall --no-install-recommends /in/new.deb >/dev/null
if systemctl is-enabled --quiet kokage-signatures.timer; then fail "user choice overwritten"; fi
echo "PASS: reinstall keeps port rules and the user's own unit choice"
apt-get install -y -qq --allow-downgrades --no-install-recommends /in/old.deb >/dev/null
[ "$(version)" = 1.0.15 ]
if nft list table inet kokage_host >/dev/null 2>&1; then fail "firewall table left behind"; fi
nft list table inet user_table >/dev/null || fail "unrelated table removed"
[ "$(systemctl is-enabled nftables.service || true)" != masked ] || fail "nftables still masked"
echo "PASS: rollback to 1.0.15 removed the Kokage firewall only"
apt-get install -y -qq --no-install-recommends /in/new.deb >/dev/null
secured
echo KOKAGE_SECURITY_UPGRADE_PASS
IN
