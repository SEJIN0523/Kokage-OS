#!/bin/bash
set -euo pipefail
test -f /.dockerenv
test "$KOKAGE_DOCK_TEST" = isolated-xvfb
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install --yes --no-install-recommends g++ pkg-config qt6-base-dev qt6-svg-plugins libxcb1-dev \
    xvfb xauth openbox xdotool x11-utils dbus-x11 lxqt-panel lxqt-qtplugin \
    breeze-icon-theme python3-pil python3-pyqt6 fonts-noto-cjk locales \
    pcmanfm-qt pcmanfm-qt-l10n libfm-qt-l10n lxqt-panel-l10n qterminal qt6-translations-l10n
sed -i 's/^# ko_KR.UTF-8/ko_KR.UTF-8/' /etc/locale.gen
locale-gen
bash scripts/build-native-style.sh native/kokage-style
install -D native/kokage-style/libkokage.so /usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so
mkdir -p /tmp/dock-stage
cp -a config/includes.chroot/. /tmp/dock-stage/
python3 scripts/stage-design.py /tmp/dock-stage
cp -a /tmp/dock-stage/usr/. /usr/
useradd --create-home --shell /bin/bash qa
mkdir -p artifacts/dock
chown qa:qa artifacts/dock
for scale in 1 2; do
    pixels=1440x900
    if [ "$scale" = 2 ]; then pixels=2880x1800; fi
    runuser -u qa -- env KOKAGE_DOCK_TEST=isolated-xvfb \
        xvfb-run -a -s "-screen 0 ${pixels}x24" dbus-run-session -- \
        python3 tools/collections/dock_qa.py "$scale" "artifacts/dock/${scale}x"
done
