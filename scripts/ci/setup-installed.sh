#!/bin/sh
set -eu
# Invoked indirectly by EXIT before control transfers to the observer.
# shellcheck disable=SC2317
setup_failure() {
    setup_result=$?
    if [ "$setup_result" -ne 0 ]; then
        journalctl -b -u kokage-ci --no-pager -n 40 > /dev/ttyS0 || true
        echo KOKAGE_STACK_FAILED > /dev/ttyS0
    fi
}
trap setup_failure EXIT
echo KOKAGE_FIXTURE_SETUP_STARTED > /dev/ttyS0
mkdir -p /run/kokage-ci
cp -a /opt/kokage-ci/. /run/kokage-ci/
chmod 1777 /run/kokage-ci
if [ -f /run/kokage-ci/stock-profile ]; then python3 /run/kokage-ci/stock-profile.py; fi
chmod +x /run/kokage-ci/*.sh /run/kokage-ci/gui-probe
chmod 0755 /opt/kokage-ci/gui-probe /opt/kokage-ci/gtk-probe /opt/kokage-ci/xrandr
# Binaries and their shared library must stay on executable /opt, not /run.
if [ -d /opt/kokage-ci/tools ]; then
    chmod 0755 /opt/kokage-ci/tools/xdotool /opt/kokage-ci/tools/xclip
fi
findmnt -n -o OPTIONS /run > /run/kokage-ci/run-mount.log
echo installed > /run/kokage-ci/mode
if [ -e /dev/disk/by-label/KOKAGECFG ]; then
    mkdir -p /run/kokage-stack-cd
    mount -o ro /dev/disk/by-label/KOKAGECFG /run/kokage-stack-cd
    exec sh /run/kokage-ci/desktop-stack-root.sh
fi
exec sh /run/kokage-ci/root-check.sh
