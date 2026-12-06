#!/bin/sh
# CI-only: a separate read-only config CD selects disposable installed overlays.
set -eu
export LC_ALL=C SYSTEMD_COLORS=0 DEBIAN_FRONTEND=noninteractive
dir=/run/kokage-ci
# Invoked indirectly by EXIT, including errors before the first scene.
# shellcheck disable=SC2317
fail() {
    result=$?
    if [ "$result" -ne 0 ]; then
        if [ -f "$dir/stack-apt.log" ]; then tail -80 "$dir/stack-apt.log" > /dev/ttyS0; fi
        if [ -f "$dir/user.log" ]; then tail -40 "$dir/user.log" > /dev/ttyS0; fi
        journalctl -b -u lightdm -u kokage-ci --no-pager -n 40 > /dev/ttyS0 || true
        echo KOKAGE_STACK_FAILED > /dev/ttyS0
    fi
}
trap fail EXIT
profile=$(cat /run/kokage-stack-cd/profile)
case "$profile" in baseline|picom|kwin|plasma) ;; *) exit 1 ;; esac
printf '%s\n' "$profile" > "$dir/desktop-stack"
if [ ! -f /var/lib/kokage-ci/stack-ready ]; then
    echo KOKAGE_STACK_PREPARE_STARTED > /dev/ttyS0
    systemctl stop lightdm
    # shellcheck disable=SC2016
    dpkg-query -W -f='${Package}\t${Version}\t${Installed-Size}\n' > "$dir/packages-before.tsv"
    nm-online -q --timeout 60
    echo KOKAGE_STACK_APT_STARTED > /dev/ttyS0
    timeout 180 apt-get -o Acquire::Retries=1 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 update > "$dir/stack-apt.log" 2>&1
    packages=mesa-utils
    case "$profile" in
        picom) packages="$packages picom kde-style-breeze" ;;
        kwin) packages="$packages kwin-x11 kwin-style-breeze kde-style-breeze" ;;
        plasma) packages="$packages plasma-desktop plasma-workspace kwin-x11 kwin-style-breeze kde-style-breeze plasma-nm plasma-pa powerdevil polkit-kde-agent-1 systemsettings" ;;
    esac
    # Fixed literal package list, deliberately split.
    # shellcheck disable=SC2086
    if ! timeout 420 apt-get -o Acquire::Retries=1 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 install -y --no-install-recommends $packages >> "$dir/stack-apt.log" 2>&1; then
        cat "$dir/stack-apt.log" > /dev/ttyS0
        echo KOKAGE_STACK_FAILED > /dev/ttyS0
        exit 1
    fi
    python3 "$dir/desktop-stack-config.py" "$profile"
    # shellcheck disable=SC2016
    dpkg-query -W -f='${Package}\t${Version}\t${Installed-Size}\n' > "$dir/packages-after.tsv"
    printf 'KOKAGE_PACKAGES_BEFORE %s\n' "$(base64 -w0 "$dir/packages-before.tsv")" > /dev/ttyS0
    printf 'KOKAGE_PACKAGES_AFTER %s\n' "$(base64 -w0 "$dir/packages-after.tsv")" > /dev/ttyS0
    apt-get clean
    rm -f /var/lib/apt/lists/*Packages* /var/lib/apt/lists/*Translation*
    mkdir -p /var/lib/kokage-ci
    touch /var/lib/kokage-ci/stack-ready
    sync
    echo KOKAGE_STACK_PREPARED > /dev/ttyS0
    systemctl poweroff
    exit 0
fi
test "$(findmnt -n -o FSTYPE /)" = ext4
test -z "$(dpkg --verify i3lock)"
echo KOKAGE_DISK_BOOT_PASS > /dev/ttyS0
for _attempt in $(seq 1 240); do
    if pgrep -f '(^|/)lightdm-gtk-greeter($| )' >/dev/null; then
        echo KOKAGE_GREETER_READY > /dev/ttyS0
        break
    fi
    sleep 1
done
for _attempt in $(seq 1 240); do
    if [ -f "$dir/input-armed" ] && [ ! -f "$dir/input-signalled" ]; then
        echo KOKAGE_INPUT_READY > /dev/ttyS0; touch "$dir/input-signalled"
    fi
    if [ -f "$dir/gtk-ready" ] && [ ! -f "$dir/gtk-signalled" ]; then
        echo KOKAGE_GTK_READY > /dev/ttyS0; touch "$dir/gtk-signalled"
    fi
    if [ -f "$dir/stack-user-ready" ]; then break; fi
    sleep 1
done
test -f "$dir/stack-user-ready"
grep -q '"input_matches":true' "$dir/input-result.json"
grep -q '"font_korean":true' "$dir/input-result.json"
printf 'KOKAGE_INPUT_RESULT %s\n' "$(base64 -w0 "$dir/input-result.json")" > /dev/ttyS0
nmcli -t -f STATE general | grep -q '^connected'
getent ahostsv4 deb.debian.org >/dev/null
uid=$(id -u tester)
runuser -u tester -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" \
    sh -ec 'systemctl --user is-active pipewire pipewire-pulse wireplumber; wpctl inspect @DEFAULT_AUDIO_SINK@; pw-play /usr/share/sounds/alsa/Front_Center.wav' > "$dir/audio.log" 2>&1
echo KOKAGE_NETWORK_AUDIO_PASS > /dev/ttyS0
sleep 60
sh "$dir/metrics.sh" "$$" tester
touch "$dir/stack-metrics-ready"
previous=
for _attempt in $(seq 1 120); do
    if [ -f "$dir/stack-scene" ]; then
        scene=$(cat "$dir/stack-scene")
        if [ "$scene" != "$previous" ]; then printf 'KOKAGE_STACK_SCENE %s\n' "$scene" > /dev/ttyS0; previous=$scene; fi
    fi
    if [ -f "$dir/stack-result.json" ]; then
        printf 'KOKAGE_STACK_RESULT %s\n' "$(base64 -w0 "$dir/stack-result.json")" > /dev/ttyS0
        exit 0
    fi
    sleep 1
done
echo KOKAGE_STACK_FAILED > /dev/ttyS0
exit 1
