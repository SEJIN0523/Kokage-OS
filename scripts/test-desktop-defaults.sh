#!/bin/bash
set -euo pipefail
# Hardware fixtures, never change the host /sys or user configuration.
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
mkdir -p "$fixture/power" "$fixture/user" "$fixture/input"
touch "$fixture/input/devices"
sed -e "s@/sys/class/power_supply@$fixture/power@g" \
    -e "s@/proc/bus/input/devices@$fixture/input/devices@g" \
    config/includes.chroot/etc/X11/Xsession.d/55kokage-desktop-defaults > "$fixture/session"
run_session() {
    HOME="$fixture/user" XDG_CONFIG_HOME="$fixture/user/.config" sh "$fixture/session"
}
config="$fixture/user/.config/lxqt/lxqt-powermanagement.conf"
run_session
grep -qx 'enableBatteryWatcher=false' "$config"
grep -qx 'enableIdlenessWatcher=true' "$config"
test "$(stat -c %a "$config")" = 600
printf '[General]\nenableBatteryWatcher=true\n' > "$config"
before=$(sha256sum "$config")
run_session
test "$before" = "$(sha256sum "$config")"
rm -- "$config"
mkdir "$fixture/power/BAT0"
echo Battery > "$fixture/power/BAT0/type"
echo Device > "$fixture/power/BAT0/scope"
run_session
grep -qx 'enableBatteryWatcher=false' "$config"
rm -- "$config"
echo System > "$fixture/power/BAT0/scope"
run_session
test ! -e "$config"
rm -- "$fixture/power/BAT0/type"
echo 'N: Name="Lid Switch"' > "$fixture/input/devices"
run_session
test ! -e "$config"
echo 'PASS: desktop defaults, permissions, existing user settings, battery and lid fixtures'
