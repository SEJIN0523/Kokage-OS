#!/bin/sh
# live-config hook for the CI-only GUI review image. Never part of the product.
set -u
exec > /dev/ttyS0 2>&1 || true
echo "KOKAGE_SETUP start"
bundle=/run/live/medium/kokage-review
mkdir -p /run/kokage-review /opt/kokage-review
cp -a "$bundle"/. /run/kokage-review/
chmod 1777 /run/kokage-review
touch /run/kokage-review/serial
chmod 0666 /run/kokage-review/serial
# Second serial port: the session user writes scene markers here directly.
chmod 0666 /dev/ttyS1 2>/dev/null || echo "KOKAGE_SETUP no ttyS1"
# /run is noexec: helper binaries from the existing CI fixture live in /opt.
cp -a "$bundle/tools" "$bundle/xrandr" /opt/kokage-review/
chmod 0755 /opt/kokage-review/xrandr /opt/kokage-review/tools/*
variant=$(cat "$bundle/ui-theme")
scale=$(cat "$bundle/ui-scale")
case "$variant" in light|dark) ;; *) exit 1 ;; esac
case "$scale" in 1|2) ;; *) exit 1 ;; esac
runuser -u live -- env HOME=/home/live DISPLAY= /usr/bin/kokage-azure "$variant" --scale "$scale" || echo "KOKAGE_SETUP theme failed"
cat > /etc/systemd/system/kokage-review-serial.service <<'UNIT'
[Unit]
Description=CI-only scene markers to the serial console
[Service]
ExecStart=/bin/sh -c 'tail -F -n +1 /run/kokage-review/serial > /dev/ttyS0'
RuntimeMaxSec=1200
UNIT
cp "$bundle/kokage-review.desktop" /etc/xdg/autostart/
systemctl daemon-reload
systemctl start --no-block kokage-review-serial.service || echo "KOKAGE_SETUP serial service failed"
echo "KOKAGE_SETUP done"
