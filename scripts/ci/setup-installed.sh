#!/bin/sh
set -eu
mkdir -p /run/kokage-ci
cp -a /opt/kokage-ci/. /run/kokage-ci/
chmod 1777 /run/kokage-ci
chmod +x /run/kokage-ci/*.sh /run/kokage-ci/gui-probe
echo installed > /run/kokage-ci/mode
exec sh /run/kokage-ci/root-check.sh
