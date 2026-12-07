#!/bin/sh
# Opens each Kokage surface in the real LXQt + KWin session and announces it on
# the serial console; the host takes a QMP screenshot for every marker.
# Read-only except for the session it runs in (disposable live image).
set -u
review=/run/kokage-review
# Markers and messages go to the CI-only second serial port (host reads it).
if [ -w /dev/ttyS1 ]; then exec >> /dev/ttyS1 2>&1; else exec >> "$review/serial" 2>&1; fi
echo "KOKAGE_LOG scenes started as $(id -un) on ${DISPLAY:-?}"
tool() { env LD_LIBRARY_PATH=/opt/kokage-review/tools /opt/kokage-review/tools/xdotool "$@"; }
mark() { printf 'KOKAGE_SCENE %s\n' "$1"; sleep "${2:-3}"; }
settle() { sleep "${1:-3}"; }
for _ in $(seq 1 90); do
    pgrep -x kwin_x11 >/dev/null && pgrep -x lxqt-panel >/dev/null && pgrep -x pcmanfm-qt >/dev/null && break
    sleep 1
done
if [ "$(cat $review/ui-scale)" = 2 ]; then
    output=$(/opt/kokage-review/xrandr --query | awk '/ connected/{print $1;exit}')
    /opt/kokage-review/xrandr --output "$output" --mode 1920x1200 || true
fi
settle 8
mark desktop
python3 "$review/panel-geometry.py" > "$review/panels.json" 2>&1 || true
dock=$(python3 -c "import json;p=json.load(open('$review/panels.json'))['panels'];d=max(p,key=lambda r:r['y']);print(d['x']+d['height']//2,d['y']+d['height']//2)" 2>/dev/null || true)
if [ -n "$dock" ]; then
    # shellcheck disable=SC2086
    tool mousemove $dock click 1
    settle 2; mark launcher; tool key Escape; settle 1
fi
for page in system display storage profiles appearance updates; do
    kokage-control --page "$page" & pid=$!
    settle 4; mark "control-$page" 2; kill "$pid" 2>/dev/null; settle 1
done
kokage-control --page system & pid=$!
settle 4
tool key --clearmodifiers Tab Tab; settle 1; mark control-keyboard-focus 2
kill "$pid" 2>/dev/null; settle 1
kokage-files "$HOME" & pid=$!
settle 4; mark files; kill "$pid" 2>/dev/null; settle 1
gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications \
    --method org.freedesktop.Notifications.Notify "화면 캡처" 0 "camera-photo" "캡처를 저장했습니다" \
    "사진/스크린샷-1.png" "[]" "{}" 8000 >/dev/null 2>&1 || true
settle 2; mark notification
: > "$review/ime.txt"
kokage-notes "$review/ime.txt" & pid=$!
settle 4
fcitx5-remote -o 2>/dev/null; fcitx5-remote -s hangul 2>/dev/null
tool type --delay 120 'gksrmf'; settle 1; mark ime-hangul 2
tool key F9; settle 1; mark ime-candidates 2
tool key Escape; fcitx5-remote -c 2>/dev/null; kill "$pid" 2>/dev/null; settle 1
for app in qterminal screengrab qalculate-qt lximage-qt; do
    command -v "$app" >/dev/null || continue
    "$app" & pid=$!
    settle 4; mark "app-$app" 2; kill "$pid" 2>/dev/null; settle 1
done
lxqt-leave & settle 3; mark leave-dialog 2; tool key Escape; settle 1
lxqt-config-appearance & pid=$!; settle 4; mark lxqt-appearance 2; kill "$pid" 2>/dev/null; settle 1
loginctl lock-session 2>/dev/null || kokage-lock 2>/dev/null &
settle 4; mark lock 2
tool type --delay 60 'wrong'; tool key Return; settle 2; mark lock-error 2
tool type --delay 60 'live'; tool key Return; settle 3
mark after-unlock 2
# Greeter on its own VT; this session keeps running in the background.
dm-tool switch-to-greeter 2>/dev/null && { settle 6; mark greeter 3; }
printf 'KOKAGE_SCENE shutdown\n'
# The host sends an ACPI power button press; logind powers off (shutdown splash).
sleep 30
systemctl poweroff
