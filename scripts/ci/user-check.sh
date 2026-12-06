#!/bin/sh
set -eu
trap 'touch /run/kokage-ci/user-finished' EXIT
for _attempt in $(seq 1 90); do
    state=$(fcitx5-remote 2>/dev/null || true)
    if [ "$state" = 1 ] || [ "$state" = 2 ]; then break; fi
    sleep 1
done
/run/kokage-ci/gui-probe &
probe_pid=$!
for _attempt in $(seq 1 60); do
    if [ -f /run/kokage-ci/input-ready ]; then break; fi
    sleep 1
done
fcitx5-remote -s hangul
fcitx5-remote -o
touch /run/kokage-ci/input-armed
wait "$probe_pid"
pcmanfm-qt "$HOME" >/run/kokage-ci/file-manager.log 2>&1 &
