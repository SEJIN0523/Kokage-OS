#!/bin/sh
set -eu
bundle=/run/live/medium/kokage-ci
mkdir -p /run/kokage-ci
cp -a "$bundle"/. /run/kokage-ci/
chmod 1777 /run/kokage-ci
if [ -f /run/kokage-ci/stock-profile ]; then python3 /run/kokage-ci/stock-profile.py; fi
chmod +x /run/kokage-ci/*.sh /run/kokage-ci/gui-probe
mkdir -p /opt/kokage-ci
cp "$bundle/gui-probe" /opt/kokage-ci/gui-probe
cp "$bundle/gtk-probe" "$bundle/xrandr" /opt/kokage-ci/
chmod 0755 /opt/kokage-ci/*
if [ -f "$bundle/ui-scale" ] && [ ! -f /usr/share/kokage/design/kokage-ui-tokens.json ]; then
    scale=$(cat "$bundle/ui-scale")
    case "$scale" in 1|2) ;; *) exit 1 ;; esac
    printf 'QT_SCALE_FACTOR=%s\nGDK_SCALE=%s\n' "$scale" "$scale" >> /etc/environment
fi
# Reuse the existing /opt executable fixture path; /run is mounted noexec.
if [ -d "$bundle/tools" ]; then
    cp -a "$bundle/tools" /opt/kokage-ci/
    chmod 0755 /opt/kokage-ci/tools/xdotool /opt/kokage-ci/tools/xclip
fi
findmnt -n -o OPTIONS /run > /run/kokage-ci/run-mount.log
cp "$bundle/kokage-ci.service" /etc/systemd/system/
if [ "$(cat /run/kokage-ci/mode)" != baseline ]; then
    cp "$bundle/kokage-ci.desktop" /etc/xdg/autostart/
fi
if [ -f "$bundle/cold-theme" ] || { [ -f /usr/share/kokage/design/kokage-ui-tokens.json ] && [ -f "$bundle/ui-theme" ] && [ -f "$bundle/ui-scale" ]; }; then
    variant=$(cat "$bundle/ui-theme")
    scale=$(cat "$bundle/ui-scale")
    case "$variant" in light|dark) ;; *) exit 1 ;; esac
    case "$scale" in 1|1.25|1.5|2) ;; *) exit 1 ;; esac
    runuser -u live -- env HOME=/home/live DISPLAY= /usr/bin/kokage-azure "$variant" --scale "$scale"
fi
systemctl daemon-reload
systemctl enable --now --no-block kokage-ci.service
