#!/bin/bash
set -euo pipefail
# Runs in the Debian builder, not the target rootfs or Windows host.
apt-get install --yes --no-install-recommends autoconf automake autoconf-archive make \
    libpam0g-dev libcairo2-dev libfontconfig1-dev libev-dev libjpeg62-turbo-dev libgif-dev \
    libxcb1-dev libxcb-xkb-dev libxcb-xinerama0-dev libxcb-randr0-dev libxcb-composite0-dev \
    libxcb-image0-dev libxcb-util-dev libxcb-xrm-dev libxkbcommon-dev libxkbcommon-x11-dev
cd /workspace/native/i3lock-color
autoreconf --force --install
mkdir -p build
cd build
CFLAGS='-O2 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fPIE' \
LDFLAGS='-pie -Wl,-z,relro,-z,now' ../configure --disable-debug --disable-sanitizers
make -j2 i3lock
install -Dm755 i3lock /workspace/config/includes.chroot/usr/libexec/kokage/i3lock-color
# Do not run make install: keep the Debian package's /etc/pam.d/i3lock intact.
install -Dm644 ../LICENSE /workspace/config/includes.chroot/usr/share/doc/kokage-locker/copyright
for component in blur.c tinyexpr.c; do
    printf '\nComponent: %s\n' "$component" >> /workspace/config/includes.chroot/usr/share/doc/kokage-locker/copyright
    awk '1; /^[[:space:]]*\*\// {exit}' "../$component" >> /workspace/config/includes.chroot/usr/share/doc/kokage-locker/copyright
done
