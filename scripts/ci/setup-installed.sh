#!/bin/sh
set -eu
mkdir -p /run/kokage-ci
cp -a /opt/kokage-ci/. /run/kokage-ci/
chmod 1777 /run/kokage-ci
if [ -f /run/kokage-ci/stock-profile ]; then python3 /run/kokage-ci/stock-profile.py; fi
chmod +x /run/kokage-ci/*.sh /run/kokage-ci/gui-probe
chmod 0755 /opt/kokage-ci/gui-probe /opt/kokage-ci/gtk-probe /opt/kokage-ci/xrandr
findmnt -n -o OPTIONS /run > /run/kokage-ci/run-mount.log
echo installed > /run/kokage-ci/mode
exec sh /run/kokage-ci/root-check.sh
