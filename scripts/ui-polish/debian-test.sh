#!/bin/bash
# Disposable Debian13 on a standard Actions Ubuntu runner; no host mounts required here.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install --yes --no-install-recommends git g++ pkg-config qt6-base-dev libqt6svg6 libxcb1-dev \
    xvfb xauth openbox xdotool xclip dbus-x11 lxqt-qtplugin pcmanfm-qt pcmanfm-qt-l10n libfm-qt-l10n \
    qterminal qterminal-l10n lximage-qt lximage-qt-l10n qt6-translations-l10n \
    breeze-icon-theme fonts-noto-cjk python3-pil python3 ca-certificates locales
sed -i 's/^# ko_KR.UTF-8/ko_KR.UTF-8/' /etc/locale.gen
locale-gen
bash scripts/build-native-style.sh native/kokage-style
bash scripts/build-control.sh native/kokage-control
bash scripts/check-native-kit.sh native/kokage-control
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -std=c++17 -O2 -fPIC -shared -I native/kokage-style -I native/kokage-ui \
    scripts/ui-polish/inspect.cpp -o /tmp/kokage-inspect.so "${flags[@]}"
mkdir -p /usr/lib/x86_64-linux-gnu/qt6/plugins/styles
install native/kokage-style/libkokage.so /usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so
install native/kokage-control/kokage-control /usr/local/bin/kokage-control
cp -a config/includes.chroot/usr/. /usr/
mkdir -p /tmp/qa-stage
cp -a config/includes.chroot/. /tmp/qa-stage/
python3 scripts/stage-design.py /tmp/qa-stage
cp -a /tmp/qa-stage/usr/. /usr/
chmod +x /usr/bin/kokage-* /usr/lib/kokage/azure.py
useradd --create-home --shell /bin/bash qa
if [[ ${KOKAGE_COLLECTIONS_QA:-0} = 1 ]]; then
    bash tools/collections/qa.sh
fi
mkdir -p /run/kokage-ci/denied
chmod 0700 /run/kokage-ci/denied
mkdir -p artifacts/ui-polish/debian
chown -R qa:qa artifacts/ui-polish
for scale in 1 2; do
    pixels=1440x900
    if [ "$scale" = 2 ]; then pixels=2880x1800; fi
    runuser -u qa -- env QT_SCALE_FACTOR="$scale" QT_STYLE_OVERRIDE=Kokage QT_QPA_PLATFORMTHEME=lxqt KOKAGE_LXQT_KWIN=1 LANG=ko_KR.UTF-8 \
        xvfb-run -a -s "-screen 0 ${pixels}x24" dbus-run-session -- python3 scripts/ui-polish/real-apps.py --scale "$scale"
done
dpkg-query -W > artifacts/ui-polish/debian/packages.tsv

# Reached only after both actual-app/DPR sessions completed successfully.
bash scripts/ui-polish/candidate-package.sh
chown -R qa:qa artifacts/ui-polish/package
runuser -u qa -- env QT_QPA_PLATFORM=xcb LANG=ko_KR.UTF-8 \
    xvfb-run -a -s '-screen 0 1440x900x24' dbus-run-session -- python3 scripts/ui-polish/performance.py
