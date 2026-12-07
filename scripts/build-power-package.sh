#!/bin/bash
# Build Debian's power manager with two optional KIdleTime alarms in the existing process.
set -euo pipefail
repo=$(pwd)
printf 'deb-src https://deb.debian.org/debian trixie main\n' > /etc/apt/sources.list.d/kokage-power-source.list
apt-get update
apt-get --yes --no-install-recommends install dpkg-dev patch
apt-get --yes --no-install-recommends build-dep lxqt-powermanagement
mkdir -p /tmp/kokage-power-src
cd /tmp/kokage-power-src
apt-get source lxqt-powermanagement
cd lxqt-powermanagement-*/
patch -p1 --fuzz=0 < "$repo/scripts/packaging/independent-idle.patch"
version=$(dpkg-parsechangelog -S Version)
printf 'lxqt-powermanagement (%s+kokage1) unstable; urgency=medium\n\n  * Independent opt-in screen-off and suspend deadlines for Kokage.\n\n -- Kokage OS <build@localhost>  %s\n\n' "$version" "$(date -Ru)" > debian/changelog.kokage
cat debian/changelog >> debian/changelog.kokage
mv debian/changelog.kokage debian/changelog
DEB_BUILD_OPTIONS="nocheck parallel=2" dpkg-buildpackage -b -us -uc
mkdir -p "$repo/config/packages.chroot"
# Keep source identity and the exact patch in the build evidence.
dpkg-parsechangelog -S Version > /out/power-package-version.txt
cp "$repo/scripts/packaging/independent-idle.patch" /out/
cp ../lxqt-powermanagement_*.deb ../lxqt-powermanagement-l10n_*.deb "$repo/config/packages.chroot/"
