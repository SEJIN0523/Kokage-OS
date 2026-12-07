#!/bin/bash
set -euo pipefail
cd /workspace
mkdir -p /out
exec > >(tee /out/live-build.log) 2>&1
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install --yes --no-install-recommends \
    live-build debootstrap debian-archive-keyring ca-certificates \
    xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin \
    mtools dosfstools squashfs-tools sbsigntool file python3 librsvg2-bin g++ pkg-config qt6-base-dev qt6-l10n-tools
# Check explicit app names against the signed Debian index before live-build.
for package_list in config/package-lists/*.list.chroot; do
    while IFS= read -r package; do
        case "$package" in ''|\#*) continue ;; esac
        if ! apt-cache show --no-all-versions "$package" >/dev/null; then
            printf 'Missing explicit package: %s (from %s)\n' "$package" "$package_list" >&2
            exit 1
        fi
    done < "$package_list"
done
dpkg-query -W > /out/builder-packages.tsv
lb --version > /out/live-build-version.txt
chmod +x auto/config config/hooks/live/*
chmod 0755 config/includes.installer/usr/lib/finish-install.d/20kokage-apt-sources
python3 scripts/stage-design.py config/includes.chroot
for variant in light dark; do
    rsvg-convert -w 3840 -h 2400 "config/includes.chroot/usr/share/backgrounds/kokage-azure/azure-$variant.svg" -o "config/includes.chroot/usr/share/backgrounds/kokage-azure/azure-$variant.png"
    rsvg-convert -w 1920 -h 1200 "config/includes.chroot/usr/share/kokage/azure/lock-$variant.svg" -o "config/includes.chroot/usr/share/kokage/azure/lock-$variant.png"
done
# Compiler lives only in the outer builder, never the target rootfs.
mkdir -p config/includes.chroot/usr/lib/x86_64-linux-gnu/qt6/plugins/styles
/usr/lib/qt6/libexec/moc native/kokage-style/kokage.cpp -o native/kokage-style/kokage.moc
read -r -a style_flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -O2 -std=c++17 -fPIC -shared native/kokage-style/kokage.cpp -o config/includes.chroot/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so "${style_flags[@]}"
mkdir -p config/includes.chroot/usr/share/plymouth/themes/kokage
rsvg-convert -w 96 -h 96 config/includes.chroot/usr/share/kokage/azure/logo.svg -o config/includes.chroot/usr/share/plymouth/themes/kokage/logo.png
rsvg-convert design/preview/overview.svg -o /out/design-reference.png
mkdir -p config/includes.chroot/usr/share/nm-tray
/usr/lib/qt6/bin/lrelease translations/nm-tray_ko.ts -qm config/includes.chroot/usr/share/nm-tray/nm-tray_ko.qm
bash scripts/build-control.sh native/kokage-control
install -m0755 native/kokage-control/kokage-control config/includes.chroot/usr/bin/kokage-control
if [ ! -f config/includes.chroot/usr/share/kokage/plasma-session ]; then bash scripts/build-locker.sh; fi
lb config
lb build
mapfile -t images < <(find . -maxdepth 1 -name '*.iso' -type f)
test "${#images[@]}" -eq 1
cp "${images[0]}" /out/kokage-amd64.iso
cp -- *.packages /out/
cp -- config/{binary,bootstrap,chroot,common,source} /out/
cp chroot/etc/apt/sources.list /out/apt-sources.list
chroot chroot dpkg-query -W 'linux-image-*' > /out/kernel-packages.tsv
chroot chroot dpkg-query -W -f="\${Package}\t\${Version}\t\${Installed-Size}\t\${db:Status-Status}\n" | awk -F '\t' '$4=="installed"{print $1 "\t" $2 "\t" $3}' > /out/package-sizes.tsv
chroot chroot dpkg-query -W -f="\${Package}\t\${Version}\t\${Installed-Size}\t\${Depends}\t\${Pre-Depends}\t\${Recommends}\t\${db:Status-Status}\n" | awk -F '\t' '$7=="installed"{print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6}' > /out/package-dependencies.tsv
du -sb chroot > /out/rootfs-size.txt
du -sb binary/live/filesystem.squashfs > /out/squashfs-size.txt
stat -c '%s' /out/kokage-amd64.iso > /out/iso-size-bytes.txt
# Retain per-package redistribution notices in the filesystem, and list them.
find chroot/usr/share/doc -name copyright -printf '%P\n' | sort > /out/copyright-index.txt
# Development image size is measured, not an OS quality gate.
# Hosting limits are checked separately before an approved public release.
(cd /out && sha256sum kokage-amd64.iso > SHA256SUMS)
xorriso -indev /out/kokage-amd64.iso -report_el_torito plain > /out/boot-catalog.txt 2>&1
grep -q BIOS /out/boot-catalog.txt
grep -q UEFI /out/boot-catalog.txt
test -s binary/install/vmlinuz
test -s binary/install/initrd.gz
python3 scripts/assert-clean-image.py chroot > /out/iso-safety.json
python3 scripts/audit-boot-signatures.py binary > /out/secure-boot.json
test ! -e binary/preseed.cfg
test ! -e binary/kokage-ci
# Compiler and test program belong only to the disposable builder / CI artifact.
apt-get install --yes --no-install-recommends g++ pkg-config qt6-base-dev libgtk-3-dev x11-xserver-utils xdotool xclip ffmpeg
mkdir -p /out/ci-bundle
cp -a scripts/ci/. /out/ci-bundle/
read -r -a qt_flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -O2 -std=c++17 scripts/ci/gui-probe.cpp -o /out/ci-bundle/gui-probe "${qt_flags[@]}"
dpkg-query -W > /out/probe-builder-packages.tsv

read -r -a gtk_flags <<< "$(pkg-config --cflags --libs gtk+-3.0)"
gcc -O2 scripts/ci/gtk-probe.c -o /out/ci-bundle/gtk-probe "${gtk_flags[@]}"
cp /usr/bin/xrandr /out/ci-bundle/xrandr
mkdir -p /out/ci-bundle/tools
cp /usr/bin/xdotool /usr/bin/xclip /out/ci-bundle/tools/
cp -L /usr/lib/x86_64-linux-gnu/libxdo.so.3 /out/ci-bundle/tools/
ldd /usr/bin/xdotool /usr/bin/xclip > /out/ci-tool-libraries.txt

# Synthetic H.264/AAC fixture, never a bundled user media asset.
ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=128x72:rate=12 -f lavfi -i sine=frequency=440:sample_rate=48000 -t 2 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest -movflags +faststart -y /out/ci-bundle/ci-media.mp4
