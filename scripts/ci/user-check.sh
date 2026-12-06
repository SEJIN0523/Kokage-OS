#!/bin/sh
set -eu
exec > /run/kokage-ci/user.log 2>&1
trap 'touch /run/kokage-ci/user-finished' EXIT
for _attempt in $(seq 1 60); do
    if pgrep -x openbox >/dev/null && pgrep -x lxqt-panel >/dev/null && pgrep -x pcmanfm-qt >/dev/null; then break; fi
    sleep 1
done
cut -d " " -f 1 /proc/uptime > /run/kokage-ci/session-ready
sleep 3
for _attempt in $(seq 1 90); do
    state=$(fcitx5-remote 2>/dev/null || true)
    if [ "$state" = 1 ] || [ "$state" = 2 ]; then break; fi
    sleep 1
done
/opt/kokage-ci/gui-probe &
probe_pid=$!
for _attempt in $(seq 1 60); do
    if [ -f /run/kokage-ci/input-ready ]; then break; fi
    sleep 1
done
test -f /run/kokage-ci/input-ready
fcitx5-remote -s hangul
fcitx5-remote -o
touch /run/kokage-ci/input-armed
wait "$probe_pid"
python3 /run/kokage-ci/app-timing.py
pcmanfm-qt "$HOME" >/run/kokage-ci/file-manager.log 2>&1 &
