#!/bin/sh
set -eu
export LC_ALL=C SYSTEMD_COLORS=0
dir=/run/kokage-ci
# This function is invoked by EXIT, including every explicit post-scene exit.
# shellcheck disable=SC2317
fail() {
    result=$?
    if [ "$result" -ne 0 ]; then
        systemctl --failed --no-pager > /dev/ttyS0 || true
        journalctl -b -u lightdm -u NetworkManager -u kokage-ci -n 60 --no-pager > /dev/ttyS0 || true
        if [ -n "${uid:-}" ]; then
            journalctl -b "_UID=$uid" -n 80 --no-pager > /dev/ttyS0 || true
            ps -u "$uid" -o pid=,comm=,args= > /dev/ttyS0 || true
        fi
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
plasma=false
if [ -f /usr/share/kokage/plasma-session ]; then
    plasma=true
    echo KOKAGE_PLASMA_SESSION > /dev/ttyS0
fi
locker_pid() {
    if [ "$plasma" = true ]; then
        # KLibexec may return /lib on a merged-/usr Debian installation.
        pgrep -o -u "$uid" -f '^(/usr)?/lib/x86_64-linux-gnu/libexec/kscreenlocker_greet( |$)'
    else
        pgrep -o -u "$uid" -x i3lock-color || pgrep -o -u "$uid" -x i3lock
    fi
}
locker_running() { locker_pid >/dev/null; }
session_unlocked() {
    # Process exit and the logind LockedHint notification are asynchronous.
    for _state in $(seq 1 25); do
        if [ "$plasma" != true ] || [ "$(loginctl show-session "$session" -p LockedHint --value)" = no ]; then break; fi
        sleep .2
    done
    test "$(loginctl show-session "$session" -p Active --value)" = yes
    if [ "$plasma" = true ]; then test "$(loginctl show-session "$session" -p LockedHint --value)" = no; fi
}
if [ "$(cat /run/kokage-ci/mode)" = installed ]; then
    test "$(findmnt -n -o FSTYPE /)" = ext4
    echo KOKAGE_DISK_BOOT_PASS > /dev/ttyS0
    if [ "$plasma" = true ]; then pam_package=libkscreenlocker6; else pam_package=i3lock; fi
    test -z "$(dpkg --verify "$pam_package")"
    echo KOKAGE_DEBIAN_PAM_PASS > /dev/ttyS0
fi
# v1 system pieces (feat/v1-system). Reported, never fatal: the established gates stay as they are.
if [ "$(cat /run/kokage-ci/mode)" = installed ]; then
    v1_fail=""
    pkaction --action-id org.kokage.update.install >/dev/null 2>&1 || v1_fail="$v1_fail polkit-update"
    pkaction --action-id org.kokage.battery >/dev/null 2>&1 || v1_fail="$v1_fail polkit-battery"
    dpkg -s pkexec lxqt-policykit os-prober efibootmgr exfatprogs >/dev/null 2>&1 || v1_fail="$v1_fail packages"
    [ "$(systemctl --global is-enabled kokage-update-notify.timer 2>/dev/null)" = enabled ] || v1_fail="$v1_fail notify-timer"
    [ "$(systemctl is-enabled kokage-battery-restore.service 2>/dev/null)" = enabled ] || v1_fail="$v1_fail battery-restore"
    systemctl is-enabled apt-daily.timer >/dev/null 2>&1 || v1_fail="$v1_fail apt-daily"
    grep -q "BEGIN /etc/grub.d/35_kokage_other_efi" /boot/grub/grub.cfg 2>/dev/null || v1_fail="$v1_fail grub-other-efi"
    grep -q "Kokage OS 1.0" /etc/kokage-release || v1_fail="$v1_fail release"
    runuser -u tester -- kokage-update status > "$dir/v1-update.json" 2>/dev/null || v1_fail="$v1_fail update-status"
    runuser -u tester -- kokage-battery status > "$dir/v1-battery.json" 2>/dev/null || v1_fail="$v1_fail battery-status"
    grep -q "^1=Alt_R" /etc/skel/.config/fcitx5/config || v1_fail="$v1_fail fcitx-ralt"
    printf 'KOKAGE_V1_UPDATE %s\n' "$(base64 -w0 "$dir/v1-update.json" 2>/dev/null)" > /dev/ttyS0
    # Old-account simulation: drop the Kokage keys from tester's shortcut file before the
    # first login, so the login-time migration (not /etc/skel) has to bring them back.
    keys_file=/home/tester/.config/lxqt/globalkeyshortcuts.conf
    if [ -f /usr/share/kokage/kwin-session ] && [ -f "$keys_file" ]; then
        # Reproduce the reported installed 1.0.9 account: both completion markers
        # exist even though the actual shortcuts were lost.
        install -d -o tester -g tester /home/tester/.config/kokage
        printf 'config\n' > /home/tester/.config/kokage/input-migrated-6
        printf '\n' > /home/tester/.config/kokage/shortcuts-migrated-6
        chown tester:tester /home/tester/.config/kokage/input-migrated-6 /home/tester/.config/kokage/shortcuts-migrated-6
        # /etc/skel too: an updated laptop keeps its install-time skel (1.0.8 compared with it).
        python3 -I - "$keys_file" /etc/skel/.config/lxqt/globalkeyshortcuts.conf <<'PY' && echo KOKAGE_OLD_SHORTCUTS_SIMULATED > /dev/ttyS0
import re, sys
drop = {"Print", "Meta%2BI", "Super_L", "Alt%2BF4"}
for path in sys.argv[1:]:
    out, skip = [], False
    for line in open(path, encoding="utf-8").read().splitlines():
        m = re.match(r"^\[(.+)\.\d+\]$", line)
        if m:
            skip = m.group(1) in drop
        if not skip:
            out.append(line)
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
PY
    fi
    if [ -z "$v1_fail" ]; then echo KOKAGE_V1_SYSTEM_PASS > /dev/ttyS0
    else printf 'KOKAGE_V1_SYSTEM_FAIL%s\n' "$v1_fail" > /dev/ttyS0; fi
fi
mode=$(cat "$dir/mode")
if [ -x /usr/bin/kokage-security ]; then
    security_fail=""
    nft list chain inet kokage_host input | grep -q 'policy drop' || security_fail="$security_fail nft-policy"
    systemctl is-active --quiet kokage-firewall.service || security_fail="$security_fail firewall-unit"
    systemctl is-active --quiet apt-daily-upgrade.timer || security_fail="$security_fail apt-timer"
    systemctl is-active --quiet kokage-signatures.timer || security_fail="$security_fail signatures-timer"
    if systemctl is-active --quiet clamav-freshclam.service; then security_fail="$security_fail freshclam-daemon"; fi
    if systemctl is-active --quiet clamav-freshclam-once.timer; then security_fail="$security_fail vendor-signatures-timer"; fi
    if systemctl is-active --quiet clamav-daemon.service; then security_fail="$security_fail clamd"; fi
    if ! aa-status --enabled; then security_fail="$security_fail apparmor"; fi
    if [ "$mode" = installed ]; then
        aa_fixture="$dir/apparmor-test-profile"
        printf 'profile kokage-ci-test flags=(attach_disconnected) {\n  file,\n  deny /run/kokage-ci/apparmor-denied r,\n}\n' > "$aa_fixture"
        printf 'ci-fixture\n' > "$dir/apparmor-denied"
        if apparmor_parser -a "$aa_fixture"; then
            if ! aa-exec -p kokage-ci-test -- /usr/bin/true; then security_fail="$security_fail apparmor-exec"; fi
            if aa-exec -p kokage-ci-test -- /usr/bin/cat "$dir/apparmor-denied" >/dev/null 2>&1; then
                security_fail="$security_fail apparmor-deny"
            fi
            apparmor_parser -R "$aa_fixture" || security_fail="$security_fail apparmor-cleanup"
        else
            security_fail="$security_fail apparmor-load"
        fi
    fi
    if [ -z "$security_fail" ]; then echo KOKAGE_SECURITY_BOOT_PASS > /dev/ttyS0
    else printf 'KOKAGE_SECURITY_BOOT_FAIL%s\n' "$security_fail" > /dev/ttyS0; fi
fi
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
    # A failed CI display-setup must report its error immediately, not spend
    # eight minutes waiting for a greeter which cannot start.
    if systemctl is-failed --quiet lightdm; then exit 1; fi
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
if [ "$plasma" = true ]; then processes='plasmashell kwin_x11 pcmanfm-qt fcitx5'
elif [ -f /usr/share/kokage/kwin-session ]; then
    processes='lxqt-session lxqt-panel pcmanfm-qt kwin_x11 fcitx5'
    echo KOKAGE_KWIN_LXQT_SESSION > /dev/ttyS0
else processes='lxqt-session lxqt-panel pcmanfm-qt openbox fcitx5'; fi
for process in $processes; do pgrep -x "$process" >/dev/null; done
if [ "$mode" = installed ]; then user_name=tester; test "$greeter" -eq 1; else user_name=live; fi
uid=$(id -u "$user_name")
if [ "$plasma" = true ] || [ -f /usr/share/kokage/kwin-session ]; then
    # The stock provider is needed on real battery-equipped systems as well.
    busctl --system --timeout=5 get-property org.freedesktop.UPower /org/freedesktop/UPower org.freedesktop.UPower DaemonVersion > "$dir/upower.log"
fi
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
if [ -f "$dir/essentials-available" ]; then echo KOKAGE_ESSENTIALS_AVAILABLE > /dev/ttyS0; fi
echo KOKAGE_DESKTOP_PASS > /dev/ttyS0
touch "$dir/metrics-finished"

# Post-metrics scene checks are CI only and never gate product boot.
session=
if [ "$mode" = installed ] && [ -f "$dir/design-review" ]; then
    session=$(cat "$dir/original-session")
    test "$(loginctl show-session "$session" -p Class --value)" = user
    if [ "$plasma" = true ]; then
        if pgrep -u "$uid" -x xss-lock >/dev/null; then exit 1; fi
    else
        test "$(pgrep -u "$uid" -xc xss-lock)" = 1
    fi
    if pgrep -u "$uid" -x light-locker >/dev/null; then exit 1; fi
    test -n "$session"
fi
mkdir -p "$dir/denied"
chmod 0700 "$dir/denied"
settings_seen=false
lock_wait=0
apt_pid=
functional_seen=false
functional_scene=
if [ "$mode" = installed ] && command -v kokage-control >/dev/null; then
    test -x /opt/kokage-ci/tools/xdotool
    test -x /opt/kokage-ci/tools/xclip
    echo KOKAGE_FUNCTIONS_AVAILABLE > /dev/ttyS0
fi
apps_seen=" "
procs_up=" "
for _attempt in $(seq 1 360); do
    # Shortcut evidence for the host: report each start/stop of the key targets.
    for proc_name in kokage-capture kokage-control lxqt-leave; do
        if pgrep -u "$uid" -x "$proc_name" >/dev/null; then
            case "$procs_up" in *" $proc_name "*) ;; *)
                echo "KOKAGE_PROC_UP $proc_name" > /dev/ttyS0; procs_up="$procs_up$proc_name " ;; esac
        else
            case "$procs_up" in *" $proc_name "*)
                echo "KOKAGE_PROC_DOWN $proc_name" > /dev/ttyS0; procs_up=$(printf '%s' "$procs_up" | sed "s/ $proc_name / /") ;; esac
        fi
    done
    if [ -f "$dir/functional-scene" ]; then
        current_scene=$(cat "$dir/functional-scene")
        if [ "$current_scene" != "$functional_scene" ]; then
            printf 'KOKAGE_FUNCTION_SCENE %s\n' "$current_scene" > /dev/ttyS0
            functional_scene=$current_scene
        fi
    fi
    if [ "$functional_seen" = false ] && [ -f "$dir/functional-result.json" ]; then
        printf 'KOKAGE_FUNCTION_RESULT %s\n' "$(base64 -w0 "$dir/functional-result.json")" > /dev/ttyS0
        if [ "$mode" = installed ]; then sh "$dir/apt-check.sh" & apt_pid=$!; fi
        functional_seen=true
    fi
    for app_name in featherpad lximage-qt qpdfview lxqt-archiver firefox-esr; do
        case "$apps_seen" in *" $app_name "*) continue ;; esac
        if pgrep -u "$uid" -x "$app_name" >/dev/null && runuser -u "$user_name" -- \
            env DISPLAY="$(cat "$dir/session-display")" XAUTHORITY="$(cat "$dir/session-xauthority")" \
            python3 "$dir/app-timing.py" --wait-window "$app_name"; then
            echo "KOKAGE_APP_READY $app_name" > /dev/ttyS0
            apps_seen="$apps_seen$app_name "
        fi
    done
    if [ "$plasma" = true ]; then settings_app=kokage-control; else settings_app=lxqt-config; fi
    settings_allowed=true
    if { [ "$plasma" = true ] || [ -f /usr/share/kokage/kwin-session ]; } && [ "$mode" = installed ] && [ ! -f "$dir/functional-result.json" ]; then settings_allowed=false; fi
    if [ "$settings_seen" = false ] && [ "$settings_allowed" = true ] && pgrep -u "$uid" -x "$settings_app" >/dev/null && runuser -u "$user_name" -- \
        env DISPLAY="$(cat "$dir/session-display")" XAUTHORITY="$(cat "$dir/session-xauthority")" \
        python3 "$dir/app-timing.py" --wait-window "$settings_app"; then
        echo KOKAGE_SETTINGS_READY > /dev/ttyS0
        settings_seen=true
        if [ -z "$session" ]; then exit 0; fi
    fi
    if [ -n "$session" ] && [ "$settings_seen" = true ] && ! locker_running; then
        lock_wait=$((lock_wait + 1))
        # Emit the existing failure evidence before the host tears down the
        # guest when the requested manual lock has not become observable.
        if [ "$lock_wait" -ge 25 ]; then exit 1; fi
    fi
    if [ -n "$session" ] && locker_running; then
        # Upstream has a normal raise-window helper child, even with --nofork.
        primary_locker=$(locker_pid)
        if [ "$plasma" = true ]; then
            for _state in $(seq 1 25); do
                if [ "$(loginctl show-session "$session" -p LockedHint --value)" = yes ]; then break; fi
                sleep .2
            done
            test "$(loginctl show-session "$session" -p LockedHint --value)" = yes
            pam_service=kde
            locker_binary=/usr/lib/x86_64-linux-gnu/libexec/kscreenlocker_greet
        else
            pam_service=i3lock
            locker_binary=/usr/libexec/kokage/i3lock-color
        fi
        # Optional cost evidence must never abort the password checks.
        if locker_pss=$(ps -p "$primary_locker" -o pss= | awk '{sum+=$1}END{print sum+0}') &&
            locker_bytes=$(stat -c %s "$locker_binary"); then
            printf 'KOKAGE_LOCKER_COST pss_kib=%s binary_bytes=%s\n' "$locker_pss" "$locker_bytes" > /dev/ttyS0
        fi
        echo KOKAGE_LOCKED > /dev/ttyS0
        rejected=false
        retry_ready=false
        for _unlock in $(seq 1 30); do
            if [ "$rejected" = false ] && journalctl -b --no-pager -o cat -n 150 | grep -q "pam_unix($pam_service:auth): authentication failure;.*user=tester"; then
                test "$(loginctl show-session "$session" -p Active --value)" = yes
                kill -0 "$primary_locker"
                if [ "$plasma" = true ]; then test "$(loginctl show-session "$session" -p LockedHint --value)" = yes; fi
                echo KOKAGE_WRONG_PASSWORD_REJECTED > /dev/ttyS0
                rejected=true
            fi
            if [ "$plasma" = true ] && [ "$rejected" = true ] && [ "$retry_ready" = false ]; then
                if journalctl -b --no-pager -o cat -n 250 | awk '
                    index($0,"[PAM worker kde]") && /Authenticate: Authentication done, result code: [1-9]/ {failed=1}
                    failed && index($0,"[PAM worker kde] Starting nested event loop to await response") {ready=1}
                    END {exit ready ? 0 : 1}'; then
                    echo KOKAGE_PASSWORD_RETRY_READY > /dev/ttyS0
                    retry_ready=true
                fi
            fi
            if [ "$rejected" = true ] && ! locker_running; then
                session_unlocked
                if [ "$plasma" = true ] || [ -f /usr/share/kokage/kwin-session ]; then touch "$dir/arm-idle-requested"; fi
                echo KOKAGE_UNLOCKED > /dev/ttyS0
                # The host now shortens the actual desktop idle policy in this VM.
                for _auto in $(seq 1 40); do
                    if locker_running; then
                        echo KOKAGE_AUTO_LOCKED > /dev/ttyS0
                        break
                    fi
                    sleep 1
                done
                locker_running
                for _auto in $(seq 1 40); do
                    if ! locker_running; then break; fi
                    sleep 1
                done
                if locker_running; then exit 1; fi
                session_unlocked
                echo KOKAGE_AUTO_UNLOCKED > /dev/ttyS0
                suspend_before=$(cat /sys/power/suspend_stats/success)
                if systemctl --no-block suspend; then
                    for _sleep in $(seq 1 60); do
                        # A locker PID exists before sleep; it does not prove
                        # that the kernel and devices have completed resume.
                        if [ "$(cat /sys/power/suspend_stats/success)" -gt "$suspend_before" ]; then
                            echo KOKAGE_KERNEL_RESUMED > /dev/ttyS0
                            locker_running
                            echo KOKAGE_SUSPEND_LOCKED > /dev/ttyS0
                            break
                        fi
                        sleep 1
                    done
                    for _sleep in $(seq 1 60); do
                        if ! locker_running; then break; fi
                        sleep 1
                    done
                    if locker_running; then exit 1; fi
                    session_unlocked
                    echo KOKAGE_SUSPEND_UNLOCKED > /dev/ttyS0
                else
                    echo KOKAGE_SUSPEND_UNSUPPORTED > /dev/ttyS0
                fi
                if [ -n "$apt_pid" ]; then wait "$apt_pid" || true; fi
                if [ -f "$dir/shutdown-proof" ]; then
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
