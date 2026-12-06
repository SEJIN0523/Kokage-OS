#!/bin/sh
set -eu
export LC_ALL=C SYSTEMD_COLORS=0
dir=/run/kokage-ci
# Short, one-way lines: open/write/close for every message, as in Phase 3.
emit() {
    printf '%s\n' "$*" >> "$dir/pair-local.log"
    if ! timeout 3 sh -c 'printf "%s\n" "$1" > /dev/ttyS0' sh "$*"; then
        touch "$dir/collection-error"
        logger -t kokage-ci 'pair serial write failed; local log preserved'
    fi
}
collect() {
    label=$1
    {
        cat /proc/uptime || true
        cat /sys/class/tty/tty0/active || touch "$dir/collection-error"
        timeout 3 loginctl show-seat seat0 --no-pager || touch "$dir/collection-error"
        for sid in $(loginctl list-sessions --no-legend | awk '{print $1}'); do
            timeout 3 loginctl show-session "$sid" -p Id -p User -p Class -p Type -p Seat -p VTNr -p Display -p Active -p State -p LockedHint || printf 'Session disappeared or unavailable: %s\n' "$sid"
        done
        ps -eo pid,uid,tty,comm | grep -E 'Xorg|lightdm|light-locker|lxqt-session' || true
        timeout 3 systemctl show serial-getty@ttyS0.service -p ActiveState -p ActiveEnterTimestampMonotonic -p TTYVHangup || printf 'Getty state unavailable\n'
        for path in /sys/class/drm/card*-*/status /sys/class/drm/card*-*/enabled /sys/class/drm/card*-*/dpms; do
            if [ -r "$path" ]; then printf '%s ' "$path"; cat "$path" || true; fi
        done
    } > "$dir/state.log" 2>&1
    timeout 5 journalctl -b -u lightdm -u kokage-ci --no-pager -o short-monotonic -n 100 > "$dir/journal.log" 2>&1 || touch "$dir/collection-error"
    for path in "$dir/state.log" "$dir/journal.log" "$dir/pair-local.log" "$dir/user.log" "$dir/lock-command.log" /var/log/lightdm/*.log /var/log/Xorg.*.log; do
        if [ -f "$path" ]; then
            tail -c 8192 "$path" > "$dir/transfer.txt"
            emit "KOKAGE_PAIR_FILE $label-$(basename "$path") $(base64 -w0 "$dir/transfer.txt")"
        fi
    done
}
# shellcheck disable=SC2317
finish() {
    result=$?
    trap - EXIT
    collect final
    collection=PASS
    if [ -f "$dir/collection-error" ]; then collection=FAIL; fi
    emit "KOKAGE_PAIR_DONE result=$result collection=$collection"
}
greeter_ready() {
    active=$(timeout 3 loginctl show-seat seat0 -p ActiveSession --value) || return 1
    [ -n "$active" ] || return 1
    state=$(timeout 3 loginctl show-session "$active" -p Id -p User -p Class -p Active -p Seat -p VTNr -p Display) || return 1
    printf '%s\n' "$state" | grep -qx Class=greeter || return 1
    printf '%s\n' "$state" | grep -qx Active=yes || return 1
    printf '%s\n' "$state" | grep -qx Seat=seat0 || return 1
    vt=$(printf '%s\n' "$state" | sed -n 's/^VTNr=//p')
    [ "$(cat /sys/class/tty/tty0/active)" = "tty$vt" ] || return 1
    greeter_uid=$(printf '%s\n' "$state" | sed -n 's/^User=//p')
    pgrep -u "$greeter_uid" -f '(^|/)lightdm-gtk-greeter($| )' >/dev/null
}
rejections() {
    timeout 5 journalctl -b -u lightdm --no-pager -o cat -n 150 > "$dir/pam.log" 2>&1 || touch "$dir/collection-error"
    grep -c 'pam_unix(lightdm:auth): authentication failure;.*user=tester' "$dir/pam.log" || true
}
successes() { grep -c 'Authentication complete with return value 0: Success' /var/log/lightdm/lightdm.log || true; }
trap finish EXIT
test "$(findmnt -n -o FSTYPE /)" = ext4
grep -q '^13\.' /etc/debian_version
emit KOKAGE_PAIR_BOOT
collect boot
mode=$(cat "$dir/mode")
if [ "$mode" = baseline ]; then
    sleep 60
    sh "$dir/metrics.sh" "$$" live
    echo KOKAGE_BASELINE_PASS > /dev/ttyS0
    exit 0
fi
greeter=0
input=0
for _attempt in $(seq 1 120); do
    if [ "$greeter" -eq 0 ] && greeter_ready; then
        emit KOKAGE_GREETER_READY; greeter=1
    fi
    if [ "$input" -eq 0 ] && [ -f "$dir/input-armed" ]; then
        emit KOKAGE_INPUT_READY; input=1
    fi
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
session=$(cat "$dir/original-session")
case "$session" in *[!a-zA-Z0-9]*|'') exit 1 ;; esac
state=$(loginctl show-session "$session" -p User -p Class -p Type -p Active -p Seat)
for field in User=1000 Class=user Type=x11 Active=yes Seat=seat0; do printf '%s\n' "$state" | grep -qx "$field"; done
collect before-lock
emit "KOKAGE_PAIR_LOGIN $session"
reject_before=$(rejections)
# CI-only witness window for the independent host camera; no product delay.
sleep 2
touch "$dir/request-lock"
for _attempt in $(seq 1 10); do [ -f "$dir/lock-exit" ] && break; sleep 1; done
test -f "$dir/lock-exit"
emit "KOKAGE_PAIR_LOCK_REQUEST exit=$(cat "$dir/lock-exit") session=$session"
test "$(cat "$dir/lock-exit")" = 0
announced=false
rejected=false
for _attempt in $(seq 1 100); do
    if greeter_ready && [ "$(loginctl show-session "$session" -p Active --value)" = no ]; then
        if [ "$announced" = false ]; then
            collect greeter
            success_before=$(successes)
            emit "KOKAGE_PAIR_LOCK_GREETER $active session=$session"
            announced=true
        fi
        if [ "$rejected" = false ] && [ "$(rejections)" -gt "$reject_before" ]; then
            collect rejected
            emit "KOKAGE_PAIR_REJECTED session=$session"
            rejected=true
        fi
    fi
    if [ "$rejected" = true ] && [ "$(loginctl show-session "$session" -p Active --value)" = yes ] && [ "$(successes)" -gt "$success_before" ]; then
        pgrep -u "$uid" -x lxqt-session >/dev/null
        collect unlocked
        emit "KOKAGE_PAIR_UNLOCKED session=$session pam_success=yes"
        exit 0
    fi
    sleep 1
done
emit KOKAGE_PAIR_LOCK_TIMEOUT
exit 1
