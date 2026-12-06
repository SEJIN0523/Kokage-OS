#!/bin/sh
set -eu
bundle=/run/live/medium/kokage-ci
mkdir -p /run/kokage-ci
cp -a "$bundle"/. /run/kokage-ci/
chmod 1777 /run/kokage-ci
chmod +x /run/kokage-ci/*.sh /run/kokage-ci/gui-probe
mkdir -p /opt/kokage-ci
cp "$bundle/gui-probe" /opt/kokage-ci/gui-probe
chmod 0755 /opt/kokage-ci/gui-probe
findmnt -n -o OPTIONS /run > /run/kokage-ci/run-mount.log
cp "$bundle/kokage-ci.service" /etc/systemd/system/
if [ "$(cat /run/kokage-ci/mode)" != baseline ]; then
    cp "$bundle/kokage-ci.desktop" /etc/xdg/autostart/
fi
systemctl daemon-reload
systemctl enable --now --no-block kokage-ci.service
