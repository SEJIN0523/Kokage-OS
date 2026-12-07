#!/bin/sh
# live-config hook for the CI-only GUI review image. Never part of the product.
set -u
exec > /dev/ttyS0 2>&1 || true
echo "KOKAGE_SETUP start"
# CI-only probe while the boot splash is up: a message meant for people must
# stay visible next to the unit status line (host boot frames show it).
plymouth display-message --text="확인 필요: 저장장치 점검 (CI 시험 문구)" 2>/dev/null && sleep 6 || true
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
case "$scale" in 1|1.25|1.5|1.75|2) ;; *) exit 1 ;; esac
runuser -u live -- env HOME=/home/live DISPLAY= /usr/bin/kokage-azure "$variant" --scale "$scale" || echo "KOKAGE_SETUP theme failed"
cat > /etc/systemd/system/kokage-review-serial.service <<'UNIT'
[Unit]
Description=CI-only scene markers to the serial console
[Service]
ExecStart=/bin/sh -c 'tail -F -n +1 /run/kokage-review/serial > /dev/ttyS0'
RuntimeMaxSec=1700
UNIT
# CI-only: at shutdown, send one human message and one unit-style status so the
# host frames show which text the splash displays.
cat > /etc/systemd/system/kokage-review-plymouth.service <<'UNIT'
[Unit]
Description=CI-only Plymouth message check at shutdown
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/true
ExecStop=/bin/sh -c 'plymouth display-message --text="확인 필요: 저장장치를 검사해야 합니다 (CI 시험 문구)"; sleep 5; plymouth update --status=kokage-ci-test.service; sleep 4'
TimeoutStopSec=20
UNIT
cp "$bundle/kokage-review.desktop" /etc/xdg/autostart/
systemctl daemon-reload
systemctl start --no-block kokage-review-plymouth.service || true
systemctl start --no-block kokage-review-serial.service || echo "KOKAGE_SETUP serial service failed"
echo "KOKAGE_SETUP done"
