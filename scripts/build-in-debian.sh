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
    mtools dosfstools squashfs-tools file
dpkg-query -W > /out/builder-packages.tsv
lb --version > /out/live-build-version.txt
chmod +x auto/config config/hooks/live/*
lb config
lb build
mapfile -t images < <(find . -maxdepth 1 -name '*.iso' -type f)
test "${#images[@]}" -eq 1
cp "${images[0]}" /out/kokage-phase1-amd64.iso
cp -- *.packages /out/
cp -- config/{binary,bootstrap,chroot,common,source} /out/
cp chroot/etc/apt/sources.list /out/apt-sources.list
chroot chroot dpkg-query -W 'linux-image-*' > /out/kernel-packages.tsv
du -sb chroot > /out/rootfs-size.txt
du -sb binary/live/filesystem.squashfs > /out/squashfs-size.txt
stat -c '%s' /out/kokage-phase1-amd64.iso > /out/iso-size-bytes.txt
# Retain per-package redistribution notices in the filesystem, and list them.
find chroot/usr/share/doc -name copyright -printf '%P\n' | sort > /out/copyright-index.txt
test "$(stat -c '%s' /out/kokage-phase1-amd64.iso)" -lt 2147483648
(cd /out && sha256sum kokage-phase1-amd64.iso > SHA256SUMS)
xorriso -indev /out/kokage-phase1-amd64.iso -report_el_torito plain > /out/boot-catalog.txt 2>&1
grep -q BIOS /out/boot-catalog.txt
grep -q UEFI /out/boot-catalog.txt
test -s binary/install/vmlinuz
test -s binary/install/initrd.gz
