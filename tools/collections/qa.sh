#!/bin/bash
# Only in the disposable Debian CI container, after the qa user is created.
set -euo pipefail
test -f /.dockerenv
test "$(id -u)" = 0
mapfile -t bases < <(find artifacts/baseline-build -type f -name 'kokage-desktop_*.deb')
[[ ${#bases[@]} = 1 ]]
base=${bases[0]}
test "$(dpkg-deb -f "$base" Version)" = 1.0.11
out=artifacts/ui-polish/collections
mkdir -p "$out"
dpkg-deb -x "$base" /tmp/collection-base
python3 tools/collections/build.py /tmp/collection-base "$out"
deb=$(realpath "$out"/kokage-collections-preview_*.deb)
dpkg-deb -x "$deb" /tmp/collection-test
python3 tools/collections/check.py /tmp/collection-test
apt-get install --yes --no-install-recommends "$(realpath "$base")" "$deb"
dpkg-query -W kokage-collections-preview python3-pyqt6
mkdir -p "$out/screens"
chown qa:qa "$out/screens"
for scale in 1 2; do
    runuser -u qa -- env QT_SCALE_FACTOR="$scale" LANG=ko_KR.UTF-8 PYTHONDONTWRITEBYTECODE=1 \
        python3 tools/collections/check_gui.py / "$out/screens/${scale}x"
done
(cd "$out" && sha256sum ./*.deb > SHA256SUMS)
apt-get remove -y kokage-collections-preview
test ! -e /usr/bin/kokage-themes-preview
test -x /usr/bin/kokage-files
apt-get remove -y kokage-desktop
# Restore the staged desktop code and artwork for the real-app tests.
cp -a /tmp/qa-stage/usr/. /usr/
chmod +x /usr/bin/kokage-* /usr/lib/kokage/azure.py
install -D native/kokage-style/libkokage.so /usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so
