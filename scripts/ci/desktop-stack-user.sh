#!/bin/sh
set -eu
dir=/run/kokage-ci
profile=$(cat "$dir/desktop-stack")
/opt/kokage-ci/xrandr --output "$(/opt/kokage-ci/xrandr --query | awk '/ connected/{print $1;exit}')" --mode 1280x800
printf '%s\n' "$XDG_SESSION_ID" > "$dir/original-session"
case "$profile" in
    plasma) processes='plasmashell kwin_x11' ;;
    kwin) processes='lxqt-panel pcmanfm-qt kwin_x11' ;;
    *) processes='lxqt-panel pcmanfm-qt openbox' ;;
esac
for process in $processes; do
    for _attempt in $(seq 1 60); do
        if pgrep -u "$(id -u)" -x "$process" >/dev/null; then break; fi
        sleep 1
    done
    pgrep -u "$(id -u)" -x "$process" >/dev/null
done
cut -d ' ' -f 1 /proc/uptime > "$dir/session-ready"
if [ "$profile" = plasma ]; then python3 "$dir/desktop-stack-scenes.py" plasma --layout; fi
# Reuse the existing real input probes and identical warmup for every stack.
for _attempt in $(seq 1 60); do
    state=$(fcitx5-remote 2>/dev/null || true)
    if [ "$state" = 1 ] || [ "$state" = 2 ]; then break; fi
    sleep 1
done
/opt/kokage-ci/gui-probe &
probe=$!
for _attempt in $(seq 1 60); do
    if [ -f "$dir/input-ready" ]; then break; fi
    sleep 1
done
test -f "$dir/input-ready"
fcitx5-remote -s hangul
fcitx5-remote -o
touch "$dir/input-armed"
wait "$probe"
fcitx5-remote -s keyboard-us
fcitx5-remote -c
/opt/kokage-ci/gtk-probe > "$dir/gtk.log" 2>&1
python3 "$dir/app-timing.py"
touch "$dir/stack-user-ready"
for _attempt in $(seq 1 200); do
    if [ -f "$dir/stack-metrics-ready" ]; then break; fi
    sleep 1
done
test -f "$dir/stack-metrics-ready"
exec python3 "$dir/desktop-stack-scenes.py" "$profile"
