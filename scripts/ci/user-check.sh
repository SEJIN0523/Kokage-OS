#!/bin/sh
set -eu
exec > /run/kokage-ci/user.log 2>&1
if [ -f /run/kokage-ci/desktop-stack ]; then
    exec sh /run/kokage-ci/desktop-stack-user.sh
fi
printf '%s\n' "$XDG_SESSION_ID" > /run/kokage-ci/original-session
printf '%s\n' "$DISPLAY" > /run/kokage-ci/session-display
printf '%s\n' "${XAUTHORITY:-$HOME/.Xauthority}" > /run/kokage-ci/session-xauthority
trap 'touch /run/kokage-ci/user-finished' EXIT
for _attempt in $(seq 1 60); do
    if [ -f /usr/share/kokage/plasma-session ]; then
        if pgrep -x kwin_x11 >/dev/null && pgrep -x plasmashell >/dev/null; then break; fi
    elif pgrep -x openbox >/dev/null && pgrep -x lxqt-panel >/dev/null && pgrep -x pcmanfm-qt >/dev/null; then break; fi
    sleep 1
done
cut -d " " -f 1 /proc/uptime > /run/kokage-ci/session-ready
if [ -f /run/kokage-ci/ui-theme ]; then
    variant=$(cat /run/kokage-ci/ui-theme)
    case "$variant" in light|dark) ;; *) exit 1 ;; esac
fi
if [ -f /run/kokage-ci/ui-scale ]; then
    scale=$(cat /run/kokage-ci/ui-scale)
    case "$scale" in 1|2) ;; *) exit 1 ;; esac
    export QT_SCALE_FACTOR="$scale" GDK_SCALE="$scale"
    if [ "$scale" = 2 ]; then
        output=$(/opt/kokage-ci/xrandr --query | awk '/ connected/{print $1;exit}')
        /opt/kokage-ci/xrandr --output "$output" --mode 1920x1200
    fi
fi
if [ -f /run/kokage-ci/ui-theme ] && [ ! -f /run/kokage-ci/cold-theme ]; then kokage-azure "$variant" --scale "${scale:-1}"; fi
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
# End the Hangul verification before entering literal Latin launch commands.
fcitx5-remote -s keyboard-us
fcitx5-remote -c
fcitx5-remote > /run/kokage-ci/commands-ime-state
/opt/kokage-ci/gtk-probe > /run/kokage-ci/gtk.log 2>&1
if command -v kokage-diagnostics >/dev/null; then
    kokage-diagnostics --seconds 1 --interval 1 --output /run/kokage-ci/hardware
fi
python3 /run/kokage-ci/app-timing.py
if command -v kokage-files >/dev/null; then
    kokage-files --new-window "$HOME" >/run/kokage-ci/file-manager.log 2>&1 &
else
    pcmanfm-qt "$HOME" >/run/kokage-ci/file-manager.log 2>&1 &
fi

if command -v featherpad >/dev/null && command -v qpdfview >/dev/null; then
    touch /run/kokage-ci/essentials-available
fi
