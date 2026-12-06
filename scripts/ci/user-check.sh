#!/bin/sh
set -eu
exec > /run/kokage-ci/user.log 2>&1
trap 'touch /run/kokage-ci/user-finished' EXIT
printf '%s\n' "$XDG_SESSION_ID" > /run/kokage-ci/original-session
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
fcitx5-remote -s keyboard-us
fcitx5-remote -c
touch /run/kokage-ci/user-finished
for _attempt in $(seq 1 90); do
    if [ -f /run/kokage-ci/request-lock ]; then
        pgrep -x light-locker >/dev/null
        touch /run/kokage-ci/lock-requested
        result=0
        light-locker-command -l > /run/kokage-ci/lock-command.log 2>&1 || result=$?
        printf '%s\n' "$result" > /run/kokage-ci/lock-exit
        exit "$result"
    fi
    sleep 1
done
exit 1
