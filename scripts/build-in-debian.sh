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
    mtools dosfstools squashfs-tools sbsigntool file python3 librsvg2-bin libxcb1-dev g++ pkg-config qt6-base-dev qt6-l10n-tools gnupg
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
# Keep Claude's sources intact. GRUB consumes PNG slices and Latin PF2 fonts.
grub_theme=config/includes.chroot/boot/grub/themes/kokage
mkdir -p "$grub_theme" config/includes.binary/boot/grub/themes/kokage
# GRUB adds positions as written; pre-sum the percentages it cannot combine.
sed -e 's/12%+120+56%+4/68%+124/' -e 's/12%+120+56%+40/68%+160/' \
    -e '/^terminal-box:/d' themes/grub/kokage/theme.txt > "$grub_theme/theme.txt"
for source in themes/grub/kokage/src/*.svg; do
    name=$(basename "$source" .svg)
    rsvg-convert "$source" -o "$grub_theme/$name.png"
done
for spec in Regular:14 Regular:16 Bold:16; do
    face=${spec%:*}
    size=${spec#*:}
    # Latin from JetBrains Mono, Hangul (menu entries are translated on a Korean
    # system, and the theme's own labels) from Pretendard; the first font wins.
    grub-mkfont --range=0x20-0x7e,0xb7-0xb7,0x2190-0x2193,0x3131-0x318e,0xac00-0xd7a3 -s "$size" -o "$grub_theme/$face-$size.pf2" \
        "config/includes.chroot/usr/share/fonts/truetype/kokage/JetBrainsMono-$face.ttf" \
        config/includes.chroot/usr/share/fonts/truetype/kokage/PretendardVariable.ttf
done
# Installed systems get theme updates from kokage-desktop (postinst copies it to /boot).
mkdir -p config/includes.chroot/usr/share/kokage/grub-theme
cp -a "$grub_theme/." config/includes.chroot/usr/share/kokage/grub-theme/
cp -a "$grub_theme/." config/includes.binary/boot/grub/themes/kokage/
for variant in light dark; do
    rsvg-convert -w 3840 -h 2400 "config/includes.chroot/usr/share/backgrounds/kokage-azure/azure-$variant.svg" -o "config/includes.chroot/usr/share/backgrounds/kokage-azure/azure-$variant.png"
    rsvg-convert -w 1920 -h 1200 "config/includes.chroot/usr/share/kokage/azure/lock-$variant.svg" -o "config/includes.chroot/usr/share/kokage/azure/lock-$variant.png"
done
# Compiler lives only in the outer builder, never the target rootfs.
mkdir -p config/includes.chroot/usr/lib/x86_64-linux-gnu/qt6/plugins/styles
bash scripts/build-native-style.sh native/kokage-style
install -m0644 native/kokage-style/libkokage.so config/includes.chroot/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so
mkdir -p config/includes.chroot/usr/share/plymouth/themes/kokage
rsvg-convert -w 96 -h 96 config/includes.chroot/usr/share/kokage/azure/logo.svg -o config/includes.chroot/usr/share/plymouth/themes/kokage/logo.png
rsvg-convert design/preview/overview.svg -o /out/design-reference.png
mkdir -p config/includes.chroot/usr/share/nm-tray
/usr/lib/qt6/bin/lrelease translations/nm-tray_ko.ts -qm config/includes.chroot/usr/share/nm-tray/nm-tray_ko.qm
bash scripts/build-control.sh native/kokage-control
install -m0755 native/kokage-control/kokage-control config/includes.chroot/usr/bin/kokage-control
bash scripts/build-tools.sh native/kokage-tools
install -m0755 native/kokage-tools/kokage-capture config/includes.chroot/usr/bin/kokage-capture
install -m0755 native/kokage-tools/kokage-snap config/includes.chroot/usr/bin/kokage-snap
install -m0755 native/kokage-tools/kokage-clock config/includes.chroot/usr/bin/kokage-desktop-clock
if [ ! -f config/includes.chroot/usr/share/kokage/plasma-session ]; then bash scripts/build-locker.sh; fi
bash scripts/build-power-package.sh
chmod 0755 config/includes.chroot/usr/bin/kokage-{audio,display,input,power,bluetooth,network,default-apps,updates}
# Kokage's own files become kokage-desktop_<version>.deb so installed systems update through
# the signed Kokage APT repository. The public key is committed; the private key never enters the build.
if [ -f config/kokage-apt/kokage-archive-keyring.asc ]; then
    # The source is enabled only on the installed system (finish-install → installer_apt.py):
    # during this build the repository may not be published yet, and the live session never updates.
    mkdir -p config/includes.chroot/usr/share/keyrings config/includes.chroot/usr/share/kokage/defaults
    gpg --batch --yes --dearmor -o config/includes.chroot/usr/share/keyrings/kokage-archive-keyring.gpg config/kokage-apt/kokage-archive-keyring.asc
    install -m0644 config/kokage-apt/kokage.sources config/includes.chroot/usr/share/kokage/defaults/kokage.sources
    echo enabled > /out/kokage-apt-source.txt
else
    echo 'disabled (no public key committed)' > /out/kokage-apt-source.txt
fi
# Firefox ESR 확장: 가운데 버튼 잡아 끌기 스크롤 (2026-12-09, Hiyori OS와 같은 확장 — 사용자 요청).
# Firefox 프로그램 폴더에 서명 없이 둠: ESR은 xpinstall.signatures.required=false를 받아들이고(kokage.js),
# 이 자리(APPLICATION 범위)만 처음부터 켜지게 함. 이름에 kokage가 들어가 kokage-desktop에 실려 온라인 업데이트로도 전달.
python3 - <<'PY'
import json, os, zipfile
src = "config/includes.chroot/usr/share/kokage/firefox/grab-scroll"
json.load(open(os.path.join(src, "manifest.json")))
dst_dir = "config/includes.chroot/usr/lib/firefox-esr/browser/extensions"
os.makedirs(dst_dir, exist_ok=True)
with zipfile.ZipFile(os.path.join(dst_dir, "grab-scroll@kokage.xpi"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(src)):
        z.write(os.path.join(src, f), f)
PY

mkdir -p config/packages.chroot
bash scripts/build-kokage-package.sh config/includes.chroot config/packages.chroot
cp config/packages.chroot/kokage-desktop_*.deb /out/
lb config
lb build
mapfile -t images < <(find . -maxdepth 1 -name '*.iso' -type f)
test "${#images[@]}" -eq 1
cp "${images[0]}" /out/kokage-amd64.iso
cp -- *.packages /out/
cp -- config/{binary,bootstrap,chroot,common,source} /out/
# Inspect exactly the filesystem that will boot. live-build may restore its
# temporary chroot after packing, and Debian supports both APT source formats.
root=$(mktemp -d /tmp/kokage-packed-root.XXXXXX)
mount -t squashfs -o loop,ro binary/live/filesystem.squashfs "$root"
trap 'umount "$root"' EXIT
{
    for source in "$root"/etc/apt/sources.list "$root"/etc/apt/sources.list.d/*.{list,sources}; do
        if [ -f "$source" ]; then
            printf '# %s\n' "${source#"$root"}"
            cat "$source"
            printf '\n'
        fi
    done
} > /out/apt-sources.list
test -s "$root/usr/share/kokage/defaults/debian.sources"
chroot "$root" dpkg-query -W 'linux-image-*' > /out/kernel-packages.tsv
chroot "$root" dpkg-query -W -f="\${Package}\t\${Version}\t\${Installed-Size}\t\${db:Status-Status}\n" | awk -F '\t' '$4=="installed"{print $1 "\t" $2 "\t" $3}' > /out/package-sizes.tsv
chroot "$root" dpkg-query -W -f="\${Package}\t\${Version}\t\${Installed-Size}\t\${Depends}\t\${Pre-Depends}\t\${Recommends}\t\${db:Status-Status}\n" | awk -F '\t' '$7=="installed"{print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6}' > /out/package-dependencies.tsv
# Inspect the shipped kernel and firmware, independently of emulated hardware.
kernel=$(basename "$(find "$root"/lib/modules/ -mindepth 1 -maxdepth 1 -type d -print -quit)")
for module in amdgpu i915 xe iwlwifi btusb snd_hda_intel snd_sof_pci_intel_tgl nvme; do
    chroot "$root" modinfo -k "$kernel" -F filename "$module"
done > /out/hardware-modules.txt
for driver in radeonsi iris; do
    test -e "$root/usr/lib/x86_64-linux-gnu/dri/${driver}_dri.so"
done
find "$root"/usr/lib/firmware -type f -printf '%P\n' | sort > /out/firmware-files.txt
du -sb "$root" > /out/rootfs-size.txt
du -sb binary/live/filesystem.squashfs > /out/squashfs-size.txt
stat -c '%s' /out/kokage-amd64.iso > /out/iso-size-bytes.txt
# Retain per-package redistribution notices in the filesystem, and list them.
find "$root"/usr/share/doc -name copyright -printf '%P\n' | sort > /out/copyright-index.txt
# Development image size is measured, not an OS quality gate.
# Hosting limits are checked separately before an approved public release.
(cd /out && sha256sum kokage-amd64.iso > SHA256SUMS)
xorriso -indev /out/kokage-amd64.iso -report_el_torito plain > /out/boot-catalog.txt 2>&1
grep -q BIOS /out/boot-catalog.txt
grep -q UEFI /out/boot-catalog.txt
test -s binary/install/vmlinuz
test -s binary/install/initrd.gz
python3 scripts/assert-clean-image.py "$root" > /out/iso-safety.json
python3 scripts/audit-boot-signatures.py binary > /out/secure-boot.json
test ! -e binary/preseed.cfg
test ! -e binary/kokage-ci
umount "$root"
trap - EXIT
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
