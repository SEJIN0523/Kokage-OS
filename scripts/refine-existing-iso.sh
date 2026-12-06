#!/bin/bash
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && $(id -u) == 0 ]]
repo=$(pwd)
base=407d941f22792f485b0752d66d0bbed0a38d2c35
# This path reuses all packages, boot files and installer. Rebuild only native style/assets.
git diff --exit-code "$base" HEAD -- auto config/package-lists config/includes.chroot/usr/share/plymouth config/includes.chroot/etc/default/grub.d config/hooks/live/0450-kokage-boot.hook.chroot scripts/build-in-debian.sh scripts/ci-build.sh scripts/ci/gui-probe.cpp scripts/ci/gtk-probe.c
echo 'e112125386fbc098bd7ba6f965844063d7b6d4248bc2ddfc387633a76c156b44  artifacts/base/kokage-amd64.iso' | sha256sum --check -
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install --yes --no-install-recommends squashfs-tools xorriso librsvg2-bin
scratch=$(mktemp -d "${RUNNER_TEMP:?}/kokage-refine.XXXXXX")
[[ $(realpath "$scratch") == "$RUNNER_TEMP"/kokage-refine.* ]]
root="$scratch/root"
sdk="$scratch/sdk"
point="$scratch/iso"
out="$repo/artifacts/result"
mkdir -p "$point" "$out"
cleanup() {
    code=$?
    trap - EXIT
    while IFS= read -r target; do umount "$target" || true; done < <(findmnt --raw --noheadings --output TARGET | awk -v base="$scratch/" 'index($0,base)==1' | sort -r)
    chown -R "${SUDO_UID:-0}:${SUDO_GID:-0}" "$repo/artifacts"
    exit "$code"
}
trap cleanup EXIT
mount -o loop,ro "$repo/artifacts/base/kokage-amd64.iso" "$point"
unsquashfs -s "$point/live/filesystem.squashfs" > "$out/base-squashfs.txt"
unsquashfs -d "$root" "$point/live/filesystem.squashfs"
# Isolated SDK clone: APT can never alter the deliverable root through hard links.
cp -a --reflink=auto "$root" "$sdk"
rm -f "$sdk/usr/sbin/policy-rc.d" "$sdk/etc/resolv.conf"
printf '#!/bin/sh\nexit 101\n' > "$sdk/usr/sbin/policy-rc.d"
chmod 0755 "$sdk/usr/sbin/policy-rc.d"
cp -L /etc/resolv.conf "$sdk/etc/resolv.conf"
mount -t proc proc "$sdk/proc"
mount --rbind /sys "$sdk/sys"
mount --make-rslave "$sdk/sys"
mount --rbind /dev "$sdk/dev"
mount --make-rslave "$sdk/dev"
# The Live-only file:/run/live/medium index is unavailable in an SDK clone.
# Use a separate signed official source list; do not edit the deliverable root.
printf 'deb https://deb.debian.org/debian trixie main non-free-firmware\ndeb https://deb.debian.org/debian trixie-updates main non-free-firmware\ndeb https://security.debian.org/debian-security trixie-security main non-free-firmware\n' > "$sdk/tmp/kokage-sdk.sources.list"
sdk_apt=(-o Dir::Etc::sourcelist=/tmp/kokage-sdk.sources.list -o Dir::Etc::sourceparts=-)
chroot "$sdk" /usr/bin/env DEBIAN_FRONTEND=noninteractive apt-get "${sdk_apt[@]}" update
chroot "$sdk" /usr/bin/env DEBIAN_FRONTEND=noninteractive apt-get "${sdk_apt[@]}" install --yes --no-install-recommends g++ pkg-config qt6-base-dev
mkdir -p "$sdk/tmp/kokage-style"
cp native/kokage-style/* "$sdk/tmp/kokage-style/"
cp scripts/build-native-style.sh "$sdk/tmp/kokage-style/build.sh"
chroot "$sdk" /bin/bash /tmp/kokage-style/build.sh /tmp/kokage-style
chroot "$sdk" dpkg-query -W > "$out/style-builder-packages.tsv"
cp -a config/includes.chroot/. "$root/"
cp "$sdk/tmp/kokage-style/libkokage.so" "$root/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/"
while IFS= read -r target; do umount "$target"; done < <(findmnt --raw --noheadings --output TARGET | awk -v base="$sdk/" 'index($0,base)==1' | sort -r)
[[ $(realpath "$sdk") == "$scratch/sdk" ]]
rm -rf -- "$sdk"
for variant in light dark; do
    rsvg-convert -w 2560 -h 1600 "$root/usr/share/backgrounds/kokage-azure/azure-$variant.svg" -o "$root/usr/share/backgrounds/kokage-azure/azure-$variant.png"
done
chroot "$root" /bin/sh -s < config/hooks/live/0400-kokage-tools.hook.chroot
python3 scripts/assert-clean-image.py "$root" > "$out/iso-safety.json"
chroot "$root" dpkg-query -W -f="\${Package}\t\${Version}\t\${Installed-Size}\t\${db:Status-Status}\n" | awk -F '\t' '$4=="installed"{print $1 "\t" $2 "\t" $3}' > "$out/package-sizes.tsv"
cmp artifacts/base-build/package-sizes.tsv "$out/package-sizes.tsv"
cp artifacts/base-build/package-dependencies.tsv "$out/"
cp artifacts/base-build/kernel-packages.tsv "$out/"
printf '%s\tchroot\n' "$(du -sb "$root" | cut -f1)" > "$out/rootfs-size.txt"
compression=$(awk '/^Compression /{print $2}' "$out/base-squashfs.txt")
block=$(awk '/^Block size /{print $3}' "$out/base-squashfs.txt")
[[ $compression =~ ^(xz|zstd|gzip|lz4|lzo)$ && $block =~ ^[0-9]+$ ]]
mksquashfs "$root" "$scratch/filesystem.squashfs" -noappend -comp "$compression" -b "$block" -processors 2
maps=(-map "$scratch/filesystem.squashfs" /live/filesystem.squashfs)
# Preserve boot catalog and refresh every available top-level checksum manifest.
for name in md5sum.txt sha256sum.txt sha512sum.txt SHA256SUMS; do
    if [[ -f "$point/$name" ]]; then
        cp "$point/$name" "$scratch/$name"
        python3 - "$scratch/$name" "$scratch/filesystem.squashfs" <<'PY'
import hashlib,pathlib,sys
p=pathlib.Path(sys.argv[1]);image=pathlib.Path(sys.argv[2])
algo='md5' if p.name.startswith('md5') else 'sha512' if p.name.startswith('sha512') else 'sha256'
with image.open('rb') as stream:digest=hashlib.file_digest(stream,algo).hexdigest()
lines=[]
for line in p.read_text().splitlines():
    if line.split() and line.split()[-1].lstrip('./')=='live/filesystem.squashfs':
        line=digest+line[len(line.split()[0]):]
    lines.append(line)
p.write_text('\n'.join(lines)+'\n')
PY
        maps+=(-map "$scratch/$name" "/$name")
    fi
done
if [[ -f "$point/live/filesystem.size" ]]; then
    cut -f1 "$out/rootfs-size.txt" > "$scratch/filesystem.size"
    maps+=(-map "$scratch/filesystem.size" /live/filesystem.size)
fi
xorriso -indev "$repo/artifacts/base/kokage-amd64.iso" -outdev "$out/kokage-amd64.iso" -boot_image any replay "${maps[@]}"
umount "$point"
stat -c '%s' "$scratch/filesystem.squashfs" > "$out/squashfs-size.txt"
stat -c '%s' "$out/kokage-amd64.iso" > "$out/iso-size-bytes.txt"
(cd "$out" && sha256sum kokage-amd64.iso > SHA256SUMS)
xorriso -indev "$out/kokage-amd64.iso" -report_el_torito plain > "$out/boot-catalog.txt" 2>&1
grep -q BIOS "$out/boot-catalog.txt"
grep -q UEFI "$out/boot-catalog.txt"
printf 'commit=%s\nbase_commit=%s\nbase_run=47618784335\nmethod=unchanged packages and initrd; Debian SDK style compile; static assets overlay\n' "$KOKAGE_SOURCE_COMMIT" "$base" > "$out/build-info.txt"
