#!/bin/sh
set -eu
export LC_ALL=C SYSTEMD_COLORS=0
dir=/run/kokage-ci
if [ -f "$dir/diagnostic-once" ]; then
    exec python3 "$dir/lock-diag-guest.py"
fi
# This function is invoked by EXIT, including every explicit post-scene exit.
# shellcheck disable=SC2317
fail() {
    result=$?
    if [ "$result" -ne 0 ]; then
        systemctl --failed --no-pager > /dev/ttyS0 || true
        journalctl -b -u lightdm -u NetworkManager -n 60 --no-pager > /dev/ttyS0 || true
        printf 'KOKAGE_LOCK_FAILURE_STATE\n' > /dev/ttyS0
        cat /sys/class/tty/tty0/active > /dev/ttyS0 || true
        loginctl list-sessions --no-legend > /dev/ttyS0 || true
        loginctl seat-status seat0 --no-pager > /dev/ttyS0 || true
        for display_log in /var/log/lightdm/*.log; do
            if [ -f "$display_log" ]; then
                printf '\nDISPLAY_LOG %s\n' "$display_log" > /dev/ttyS0
                tail -80 "$display_log" > /dev/ttyS0 || true
            fi
        done
        for log in "$dir"/*.log /home/live/.xsession-errors /home/tester/.xsession-errors; do
            if [ -f "$log" ]; then tail -100 "$log" > /dev/ttyS0 || true; fi
        done
        if [ -f "$dir/input-result.json" ]; then cat "$dir/input-result.json" > /dev/ttyS0; fi
        printf 'KOKAGE_CI_FAIL exit=%s\n' "$result" > /dev/ttyS0
    fi
}
trap fail EXIT
mode=$(cat "$dir/mode")
if [ "$mode" = baseline ]; then
    sleep 60
    sh "$dir/metrics.sh" "$$" live
    echo KOKAGE_BASELINE_PASS > /dev/ttyS0
    exit 0
fi
greeter=0
input=0
gtk=0
for _attempt in $(seq 1 480); do
    if [ "$greeter" -eq 0 ] && pgrep -f '(^|/)lightdm-gtk-greeter($| )' >/dev/null; then
        echo KOKAGE_GREETER_READY > /dev/ttyS0; greeter=1
    fi
    if [ "$input" -eq 0 ] && [ -f "$dir/input-armed" ]; then
        echo KOKAGE_INPUT_READY > /dev/ttyS0; input=1
    fi
    if [ "$gtk" -eq 0 ] && [ -f "$dir/gtk-ready" ]; then echo KOKAGE_GTK_READY > /dev/ttyS0; gtk=1; fi
    if [ -f "$dir/input-result.json" ] && [ -f "$dir/user-finished" ]; then break; fi
    if [ -f "$dir/user-finished" ] && [ ! -f "$dir/input-result.json" ]; then exit 1; fi
    sleep 1
done
test -f "$dir/input-result.json"
grep -q '"input_matches":true' "$dir/input-result.json"
grep -q '"font_korean":true' "$dir/input-result.json"
if grep -q '"uid":0' "$dir/input-result.json"; then exit 1; fi
grep -q '"lang":"ko_KR' "$dir/input-result.json"
for process in lxqt-session lxqt-panel pcmanfm-qt openbox fcitx5; do pgrep -x "$process" >/dev/null; done
if [ "$mode" = installed ]; then user_name=tester; test "$greeter" -eq 1; else user_name=live; fi
uid=$(id -u "$user_name")
nmcli -t -f STATE general | grep -q '^connected'
ping -c 1 -W 5 10.0.2.2 >/dev/null
getent ahostsv4 deb.debian.org >/dev/null
runuser -u "$user_name" -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" \
    sh -ec 'systemctl --user is-active pipewire pipewire-pulse wireplumber; wpctl inspect @DEFAULT_AUDIO_SINK@; pw-play /usr/share/sounds/alsa/Front_Center.wav' > "$dir/audio.log" 2>&1
printf 'KOKAGE_INPUT_RESULT %s\n' "$(base64 -w0 "$dir/input-result.json")" > /dev/ttyS0
echo KOKAGE_NETWORK_AUDIO_PASS > /dev/ttyS0
sleep 60
sh "$dir/metrics.sh" "$$" "$user_name"
if [ -f "$dir/design-review" ]; then echo KOKAGE_LOCK_COVERAGE > /dev/ttyS0; fi
if [ "$mode" = installed ] && [ -f "$dir/shutdown-proof" ]; then echo KOKAGE_SHUTDOWN_COVERAGE > /dev/ttyS0; fi
if [ -f "$dir/scene-debug" ]; then
    python3 "$dir/scene-env.py" > /dev/ttyS0
    echo KOKAGE_SCENE_DEBUG > /dev/ttyS0
fi
echo KOKAGE_DESKTOP_PASS > /dev/ttyS0

# Post-metrics scene checks are CI only and never gate product boot.
session=
if [ "$mode" = installed ] && [ -f "$dir/design-review" ]; then
    session=$(loginctl list-sessions --no-legend | awk -v name="$user_name" '$3==name {print $1;exit}')
    test -n "$session"
fi
settings_seen=false
for _attempt in $(seq 1 90); do
    if [ "$settings_seen" = false ] && pgrep -u "$uid" -x lxqt-config >/dev/null; then
        echo KOKAGE_SETTINGS_READY > /dev/ttyS0
        settings_seen=true
        if [ -z "$session" ]; then exit 0; fi
    fi
    if [ -n "$session" ] && [ "$(loginctl show-session "$session" -p Active --value)" = no ]; then
        echo KOKAGE_LOCKED > /dev/ttyS0
        for _unlock in $(seq 1 40); do
            if [ "$(loginctl show-session "$session" -p Active --value)" = yes ]; then
                echo KOKAGE_UNLOCKED > /dev/ttyS0
                if [ -f "$dir/shutdown-proof" ]; then
                    # Test witness time after metrics/authentication; absent from production ISO.
                    sleep 3
                    echo KOKAGE_POWEROFF_REQUESTED > /dev/ttyS0
                    systemctl --no-block poweroff
                fi
                exit 0
            fi
            sleep 1
        done
        exit 1
    fi
    sleep 1
done
exit 1
