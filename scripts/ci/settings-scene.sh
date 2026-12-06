#!/bin/sh
# Existing runner opens this scene after the independent app workflows.
set -eu
test -d /run/kokage-ci
touch /run/kokage-ci/settings-requested
if [ -f /usr/share/kokage/plasma-session ]; then exec kokage-control; fi
exec lxqt-config
