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
# The target laptop panel (1920x1200, or 2560x1600 for the high-density check).
resolution=$(cat "$review/ui-resolution" 2>/dev/null || echo 1920x1200)
output=$(/opt/kokage-review/xrandr --query | awk '/ connected/{print $1;exit}')
if ! /opt/kokage-review/xrandr --output "$output" --mode "$resolution"; then
    # CVT reduced-blanking mode for sizes the virtual EDID does not list.
    w=${resolution%x*}; h=${resolution#*x}
    clock=$(( (w + 160) * (h + 35) * 60 / 1000 ))
    /opt/kokage-review/xrandr --newmode "$resolution" "$(( clock / 1000 )).$(( clock % 1000 / 10 ))" \
        "$w" $((w + 48)) $((w + 80)) $((w + 160)) "$h" $((h + 3)) $((h + 9)) $((h + 35)) +hsync -vsync || true
    /opt/kokage-review/xrandr --addmode "$output" "$resolution" || true
    /opt/kokage-review/xrandr --output "$output" --mode "$resolution" || echo "KOKAGE_LOG mode $resolution unavailable"
fi
echo "KOKAGE_LOG screen $(/opt/kokage-review/xrandr --query | awk '/\*/{print $1;exit}')"
settle 8
# Window decoration actually configured (Aurorae Kokage theme or Breeze fallback).
sed -n '/^\[org.kde.kdecoration2\]/,/^\[/p' "$HOME/.config/kwinrc" | sed 's/^/KOKAGE_LOG kwinrc /'
ls "$HOME/.local/share/aurorae/themes/Kokage" 2>&1 | tr '\n' ' ' | sed 's/^/KOKAGE_LOG aurorae /'; echo
ls /usr/lib/x86_64-linux-gnu/qt6/plugins/org.kde.kdecoration*/ 2>&1 | tr '\n' ' ' | sed 's/^/KOKAGE_LOG decoplugins /'; echo
mark desktop
# --- idle cost of the session (same steps on the base and refined images) ---
metric() { printf 'KOKAGE_METRIC %s %s\n' "$1" "$2"; }
# Idle-with-apps cost: CPU time (ms, utime+stime) of the panel, X server and
# KWin over 60 s while pinned and unpinned applications are open — the
# 1.0.0/1.0.1 panel show/hide loop showed up exactly here.
busy_apps() {
    hz=$(getconf CLK_TCK)
    ticks() { pid=$(pgrep -x "$1" | head -1); [ -n "$pid" ] && awk '{print $14+$15}' "/proc/$pid/stat" || echo -1; }
    p0=$(ticks lxqt-panel); x0=$(ticks Xorg); k0=$(ticks kwin_x11)
    sleep 60
    p1=$(ticks lxqt-panel); x1=$(ticks Xorg); k1=$(ticks kwin_x11)
    metric "cpu_ms_60s_$1_lxqt-panel" $(( (p1 - p0) * 1000 / hz ))
    metric "cpu_ms_60s_$1_Xorg" $(( (x1 - x0) * 1000 / hz ))
    metric "cpu_ms_60s_$1_kwin_x11" $(( (k1 - k0) * 1000 / hz ))
}
settle 20
read -r _ u1 n1 s1 i1 w1 q1 o1 _ < /proc/stat
sleep 30
read -r _ u2 n2 s2 i2 w2 q2 o2 _ < /proc/stat
busy=$(( (u2+n2+s2+q2+o2) - (u1+n1+s1+q1+o1) )); total=$(( busy + (i2+w2) - (i1+w1) ))
metric cpu_busy_permille_30s $(( total > 0 ? busy * 1000 / total : -1 ))
metric mem_used_kib $(awk '/MemTotal/{t=$2}/MemAvailable/{a=$2}END{print t-a}' /proc/meminfo)
pss=0; count=0
for f in /proc/[0-9]*/smaps_rollup; do
    v=$(awk '/^Pss:/{print $2}' "$f" 2>/dev/null) || continue
    [ -n "$v" ] && { pss=$((pss + v)); count=$((count + 1)); }
done
metric session_pss_kib "$pss"
metric session_processes "$count"
metric processes_all "$(ls -d /proc/[0-9]* | wc -l)"
for name in lxqt-panel pcmanfm-qt kwin_x11 lxqt-notificationd fcitx5; do
    pid=$(pgrep -x -u "$(id -u)" "$name" | head -1)
    [ -n "$pid" ] && metric "pss_kib_$name" "$(awk '/^Pss:/{print $2}' /proc/$pid/smaps_rollup)"
done
start=$(date +%s%N)
kokage-control --page system & pid=$!
timeout 20 env LD_LIBRARY_PATH=/opt/kokage-review/tools /opt/kokage-review/tools/xdotool search --sync --onlyvisible --pid "$pid" >/dev/null 2>&1
metric control_visible_ms $(( ($(date +%s%N) - start) / 1000000 ))
sleep 3
metric control_pss_kib "$(awk '/^Pss:/{print $2}' /proc/$pid/smaps_rollup)"
kill "$pid" 2>/dev/null; settle 1
geom() {
    eval "$(tool getactivewindow getwindowgeometry --shell 2>/dev/null)" || return
    printf 'KOKAGE_GEOM %s window=%s,%s,%s,%s dock=%s\n' "$1" "${X:-?}" "${Y:-?}" "${WIDTH:-?}" "${HEIGHT:-?}" "${dock:-?}"
}
python3 "$review/panel-geometry.py" > "$review/panels.json" 2>&1 || true
dock=$(python3 -c "import json;p=json.load(open('$review/panels.json'))['panels'];d=max(p,key=lambda r:r['y']);print(d['x'],d['y'],d['width'],d['height'],sep=',')" 2>/dev/null || true)
dockclick=$(echo "$dock" | awk -F, '{print int($1+$4*0.55), int($2+$4/2)}')
echo "KOKAGE_LOG taskbar $dock"
if [ -e "$review/rc-review" ]; then
    # Retain the original 20+30s measurement above, before any writes or probes.
    for page in display audio input power; do
        kokage-control --page "$page" & pid=$!
        settle 3
        geom "control-$page"
        mark "control-$page" 2
        kill "$pid"
        wait "$pid" || true
    done
    if [ "$(cat "$review/ui-scale")" = 1 ]; then
        # Writes and recovery are exercised once; 150% needs the GUI regression.
        if python3 "$review/rc-backends.py"; then echo KOKAGE_RC_PASS; else echo KOKAGE_RC_FAIL; fi
    else
        echo KOKAGE_RC_GUI_ONLY
    fi
    echo 'KOKAGE_SCENE shutdown'
    sleep 3
    systemctl poweroff
    exit
fi
mark taskbar-idle 2
if [ -n "$dock" ]; then
    # shellcheck disable=SC2086
    tool mousemove $dockclick click 1
    settle 2; mark launcher; tool key Escape; settle 1
fi
# One icon per application: pinned Files/terminal run on their pinned icons;
# the calculator (not pinned) gets its own task button.
kokage-files "$HOME" & files_pid=$!
qterminal & term_pid=$!
command -v qalculate-qt >/dev/null && { qalculate-qt & calc_pid=$!; }
# The pinned browser: on the laptop its duplicate icon flickered.
browser=$(command -v chromium || command -v firefox-esr); [ -n "$browser" ] && { "$browser" about:blank >/dev/null 2>&1 & fox_pid=$!; }
settle 12
mark taskbar-running 2
# 60 s with Files, terminal (pinned) and the calculator (not pinned) open.
busy_apps apps
mark taskbar-after-60s 1
# Firefox default prefs actually installed / used (title bar in tabs).
grep -rHs 'inTitlebar\|bookmarks.visibility' /etc/firefox-esr /usr/lib/firefox-esr/defaults/pref | sed 's/^/KOKAGE_LOG ffpref /'
grep -hs 'inTitlebar\|bookmarks.visibility' "$HOME"/.mozilla/firefox/*/prefs.js | sed 's/^/KOKAGE_LOG ffprofile /'
ls -la /usr/lib/firefox-esr/defaults/pref 2>&1 | sed 's/^/KOKAGE_LOG ffdir /'
pgrep -a kokage-desktop | sed 's/^/KOKAGE_LOG clock /'
# Snap layouts: picker, then the terminal left half and Files right half.
# Window lookups are bounded: Files may be served by the desktop process.
activate() { timeout 5 env LD_LIBRARY_PATH=/opt/kokage-review/tools /opt/kokage-review/tools/xdotool search --onlyvisible --class "$1" 2>/dev/null | tail -1 | xargs -r -I{} timeout 5 env LD_LIBRARY_PATH=/opt/kokage-review/tools /opt/kokage-review/tools/xdotool windowactivate --sync {} 2>/dev/null; settle 1; }
if command -v kokage-snap >/dev/null; then
    activate qterminal
    kokage-snap & snap_pid=$!; settle 3; mark snap-picker 2; tool key Escape; settle 1; kill "$snap_pid" 2>/dev/null
    activate qterminal; timeout 10 kokage-snap --apply 0:0; settle 2
    activate pcmanfm-qt; timeout 10 kokage-snap --apply 0:1; settle 2
    mark snap-halves 2
    activate qterminal; timeout 10 kokage-snap --apply 4:0; settle 1
    activate pcmanfm-qt; timeout 10 kokage-snap --apply 4:1; settle 1
    activate qalculate; timeout 10 kokage-snap --apply 4:3; settle 2
    mark snap-quarters 2
fi
# Live theme switch with applications open: nothing is closed or restarted.
kokage-notes "$review/ime.txt" & notes_pid=$!
kokage-control --page appearance & live_pid=$!
settle 5
mark theme-before 2
other=$([ "$(cat "$review/ui-theme")" = dark ] && echo light || echo dark)
timeout 30 kokage-azure "$other" >/dev/null 2>&1; settle 4
mark theme-live 2
for pid in "$files_pid" "$term_pid" "$notes_pid" "$live_pid"; do kill -0 "$pid" 2>/dev/null && echo "KOKAGE_LOG live-theme still-running $pid"; done
# A second family, live: Sakura in the same mode.
timeout 30 kokage-azure "$other" --theme sakura >/dev/null 2>&1; settle 4
mark theme-family-live 2
timeout 30 kokage-azure "$(cat "$review/ui-theme")" --theme azure >/dev/null 2>&1 || timeout 30 kokage-azure "$(cat "$review/ui-theme")" >/dev/null 2>&1; settle 3
kill "$notes_pid" "$live_pid" "$files_pid" "$term_pid" ${calc_pid:+"$calc_pid"} ${fox_pid:+"$fox_pid"} 2>/dev/null; settle 2
# Kokage Capture: region overlay, editor, marks.
if command -v kokage-capture >/dev/null; then
    kokage-capture --mode region & cap_pid=$!; settle 4
    mark capture-overlay 2
    eval "$(timeout 5 env LD_LIBRARY_PATH=/opt/kokage-review/tools /opt/kokage-review/tools/xdotool getdisplaygeometry --shell 2>/dev/null | sed 's/^/D_/')"
    x0=$(( ${D_WIDTH:-1920} / 5 )); y0=$(( ${D_HEIGHT:-1200} / 5 )); x1=$(( ${D_WIDTH:-1920} * 3 / 5 )); y1=$(( ${D_HEIGHT:-1200} * 3 / 5 ))
    tool mousemove "$x0" "$y0" mousedown 1 mousemove $(( (x0 + x1) / 2 )) $(( (y0 + y1) / 2 )) mousemove "$x1" "$y1"; settle 1
    mark capture-drag 1
    tool mouseup 1; settle 3
    mark capture-editor 2
    ls "$HOME"/사진/스크린샷/ "$HOME"/Pictures/스크린샷/ 2>/dev/null | sed 's/^/KOKAGE_LOG saved /'
    kill "$cap_pid" 2>/dev/null; settle 1
    # Global shortcuts from the new-user defaults: Print and Win+Z.
    tool key Print; settle 4; mark shortcut-print 2; tool key Escape; settle 2
    pkill -x kokage-capture 2>/dev/null
    activate qterminal; tool key super+z; settle 3; mark shortcut-win-z 2; tool key Escape; settle 1
fi
for page in system display storage profiles appearance updates; do
    kokage-control --page "$page" & pid=$!
    settle 4; geom "control-$page"; mark "control-$page" 2; kill "$pid" 2>/dev/null; settle 1
done
kokage-control --page system & pid=$!
settle 4
tool key --clearmodifiers Tab Tab; settle 1; mark control-keyboard-focus 2
kill "$pid" 2>/dev/null; settle 1
kokage-files "$HOME" & pid=$!
settle 4; geom files; mark files; kill "$pid" 2>/dev/null; settle 1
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
