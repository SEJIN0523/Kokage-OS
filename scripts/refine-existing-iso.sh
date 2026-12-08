#!/bin/bash
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && $(id -u) == 0 ]]
repo=$(pwd)
base=${KOKAGE_BASE_COMMIT:?}
[[ $base =~ ^[0-9a-f]{40}$ && ${KOKAGE_BASE_HASH:?} =~ ^[0-9a-f]{64}$ && ${KOKAGE_BASE_RUN:?} =~ ^[0-9]+$ ]]
# Reuse packages/kernel/installer. Rebuild native code only when changed, and
# explicitly refresh the Live initrd only for the reviewed boot UI/font assets.
git merge-base --is-ancestor "$base" HEAD
git diff --exit-code "$base" HEAD -- auto config/package-lists config/includes.installer config/includes.chroot/usr/share/plymouth config/includes.chroot/etc/default/grub.d config/hooks/live/0100-kokage.hook.chroot config/hooks/live/0450-kokage-boot.hook.chroot scripts/ci-build.sh scripts/ci/gui-probe.cpp scripts/ci/gtk-probe.c ':(exclude)config/includes.chroot/usr/share/plymouth/themes/kokage/kokage.script'
# Permit only explicit wallpaper raster-size refinements in the full recipe.
# Every other builder change still requires a full build rather than silent reuse.
python3 - <<'PY'
import os, pathlib, re, subprocess
before=subprocess.check_output(['git','show',os.environ['KOKAGE_BASE_COMMIT']+':scripts/build-in-debian.sh']).decode()
after=pathlib.Path('scripts/build-in-debian.sh').read_text()
def normalize(text):
    # The style plugin build moved into build-native-style.sh (it links the UI
    # Kit); the on-demand tools (Capture, Snap) are compiled by build-tools.sh.
    # Same compiler and SDK packages; refine rebuilds native code itself.
    text=text.replace("""bash scripts/build-native-style.sh native/kokage-style
install -m0644 native/kokage-style/libkokage.so config/includes.chroot/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so""",
"""/usr/lib/qt6/libexec/moc native/kokage-style/kokage.cpp -o native/kokage-style/kokage.moc
read -r -a style_flags <<< "$(pkg-config --cflags --libs Qt6Widgets xcb)"
g++ -O2 -std=c++17 -fPIC -shared native/kokage-style/kokage.cpp -o config/includes.chroot/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so "${style_flags[@]}\"""")
    return re.sub(r'^(bash scripts/build-tools\.sh native/kokage-tools|install -m0755 native/kokage-tools/kokage-(capture|snap|clock) .*)\n', '', text, flags=re.M)
before, after = normalize(before), normalize(after)
assert after in (before,before.replace('rsvg-convert -w 2560 -h 1600','rsvg-convert -w 1920 -h 1200'),
                before.replace('rsvg-convert -w 1920 -h 1200 "config/includes.chroot/usr/share/backgrounds',
                               'rsvg-convert -w 3840 -h 2400 "config/includes.chroot/usr/share/backgrounds'))
PY
printf '%s  artifacts/base/kokage-amd64.iso\n' "$KOKAGE_BASE_HASH" | sha256sum --check -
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
# Copy overlays cannot remove retired assets. Prune only explicitly deleted
# generated SVGs inside the three icon themes, never arbitrary rootfs files.
while IFS= read -r -d '' retired; do
    [[ $retired =~ ^config/includes.chroot/usr/share/icons/Kokage-Azure(-Light|-Dark)?/scalable/(apps|places|devices|mimetypes)/[A-Za-z0-9_.-]+\.svg$ ]]
    rm -f -- "$root/${retired#config/includes.chroot/}"
    printf '%s\n' "$retired" >> "$out/retired-icon-assets.txt"
done < <(git diff --name-only -z --diff-filter=D "$base" HEAD -- config/includes.chroot)
# stage-design generates these inputs for the initramfs hook. Compare actual
# bytes, so unrelated greeter or UI Kit changes can reuse the verified initrd.
boot_inputs() {
    local file
    for file in usr/share/kokage/azure/logo.svg etc/fonts/conf.d/60-kokage-fonts.conf; do
        if [[ -f "$root/$file" ]]; then sha256sum "$root/$file"; else printf 'missing %s\n' "$file"; fi
    done
}
base_boot_inputs=$(boot_inputs)
cp -a config/includes.chroot/. "$root/"
if git diff --quiet "$base" HEAD -- native scripts/build-native-style.sh scripts/build-control.sh; then
    if [[ -f artifacts/base-build/style-builder-packages.tsv ]]; then
        cp artifacts/base-build/style-builder-packages.tsv "$out/"
    else
        # A full live-build records the same outer SDK under this name.
        cp artifacts/base-build/builder-packages.tsv "$out/style-builder-packages.tsv"
    fi
    printf 'Native sources unchanged; reused existing ELF\n' > "$out/native-reuse.txt"
else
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
    chroot "$sdk" /usr/bin/env DEBIAN_FRONTEND=noninteractive apt-get "${sdk_apt[@]}" install --yes --no-install-recommends g++ pkg-config qt6-base-dev libxcb1-dev
    mkdir -p "$sdk/tmp/kokage-style"
    cp native/kokage-style/* "$sdk/tmp/kokage-style/"
    # The style links the UI Kit painters (../kokage-ui relative to the style).
    cp -a native/kokage-ui "$sdk/tmp/"
    cp scripts/build-native-style.sh "$sdk/tmp/kokage-style/build.sh"
    chroot "$sdk" /bin/bash /tmp/kokage-style/build.sh /tmp/kokage-style
    chroot "$sdk" dpkg-query -W > "$out/style-builder-packages.tsv"
    cp "$sdk/tmp/kokage-style/libkokage.so" "$root/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/"
    mkdir -p "$sdk/tmp/kokage-control"
    cp -a native/kokage-ui "$sdk/tmp/"
    cp native/kokage-control/main.cpp "$sdk/tmp/kokage-control/"
    cp scripts/build-control.sh "$sdk/tmp/kokage-control/build.sh"
    chroot "$sdk" /bin/bash /tmp/kokage-control/build.sh /tmp/kokage-control
    cp scripts/check-native-kit.sh "$sdk/tmp/kokage-control/"
    chroot "$sdk" /bin/bash /tmp/kokage-control/check-native-kit.sh /tmp/kokage-control > "$out/qt-kit-check.log" 2>&1
    cp "$sdk/tmp/kokage-control/kokage-control" "$root/usr/bin/kokage-control"
    mkdir -p "$sdk/tmp/kokage-tools"
    cp native/kokage-tools/*.cpp native/kokage-tools/*.h "$sdk/tmp/kokage-tools/"
    cp scripts/build-tools.sh "$sdk/tmp/kokage-tools/build.sh"
    chroot "$sdk" /bin/bash /tmp/kokage-tools/build.sh /tmp/kokage-tools
    install -m0755 "$sdk/tmp/kokage-tools/kokage-capture" "$sdk/tmp/kokage-tools/kokage-snap" "$root/usr/bin/"
    install -m0755 "$sdk/tmp/kokage-tools/kokage-clock" "$root/usr/bin/kokage-desktop-clock"
    # Resolve against the deliverable's unchanged runtime, never the SDK.
    for binary in /usr/bin/kokage-control /usr/bin/kokage-capture /usr/bin/kokage-snap /usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so; do
        chroot "$root" ldd -r "$binary" >> "$out/native-runtime-check.txt" 2>&1
    done
    if grep -E 'not found|undefined symbol' "$out/native-runtime-check.txt"; then exit 1; fi
    sha256sum "$root/usr/bin/kokage-control" "$root/usr/bin/kokage-capture" "$root/usr/bin/kokage-snap" "$root/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so" | sed "s|$root||" > "$out/native-sha256.txt"
    while IFS= read -r target; do umount "$target"; done < <(findmnt --raw --noheadings --output TARGET | awk -v base="$sdk/" 'index($0,base)==1' | sort -r)
    [[ $(realpath "$sdk") == "$scratch/sdk" ]]
    rm -rf -- "$sdk"
fi
python3 scripts/stage-design.py "$root"
{
    chroot "$root" dpkg-query -W lxqt-session lxqt-panel kwin-x11 kwin-style-breeze lightdm-gtk-greeter xss-lock i3lock libqt6core6t64
    for family in "Pretendard Variable" "JetBrains Mono"; do
        chroot "$root" fc-match -f '%{family}: %{file}\n' "$family"
    done
    greeter=$(chroot "$root" dpkg-query -L lightdm-gtk-greeter | awk '/\/sbin\/lightdm-gtk-greeter$/{print; exit}')
    test -n "$greeter"
    for option in xft-dpi round-user-image '~layout'; do
        if grep -aFq -- "$option" "$root/$greeter"; then printf '%s: present in greeter binary\n' "$option"; else printf '%s: unconfirmed\n' "$option"; fi
    done
} > "$out/debian-ui-runtime.txt"
for variant in light dark; do
    rsvg-convert -w 1920 -h 1200 "$root/usr/share/kokage/azure/lock-$variant.svg" -o "$root/usr/share/kokage/azure/lock-$variant.png"
    rsvg-convert -w 3840 -h 2400 "$root/usr/share/backgrounds/kokage-azure/azure-$variant.svg" -o "$root/usr/share/backgrounds/kokage-azure/azure-$variant.png"
done
chroot "$root" /bin/sh -s < config/hooks/live/0400-kokage-tools.hook.chroot
if [ -f "$root/usr/share/kokage/plasma-session" ]; then
    chroot "$root" python3 /usr/lib/kokage/refresh-breeze-display.py --require > "$out/breeze-display.json"
fi
boot_ui=false
staged_boot_inputs=$(boot_inputs)
if [[ $base_boot_inputs != "$staged_boot_inputs" ]] || ! git diff --quiet "$base" HEAD -- config/includes.chroot/usr/share/plymouth config/includes.chroot/usr/share/fonts/truetype/kokage config/includes.chroot/etc/fonts config/includes.chroot/etc/initramfs-tools; then
    boot_ui=true
    rsvg-convert -w 96 -h 96 "$root/usr/share/kokage/azure/logo.svg" -o "$root/usr/share/plymouth/themes/kokage/logo.png"
    mapfile -t kernels < <(find "$root/lib/modules" -mindepth 1 -maxdepth 1 -type d -printf '%f\n')
    [[ ${#kernels[@]} == 1 && ${kernels[0]} == *amd64 ]]
    chmod 0755 "$root/etc/initramfs-tools/hooks/kokage-fonts"
    mount -t proc proc "$root/proc"
    mount --rbind /sys "$root/sys"; mount --make-rslave "$root/sys"
    mount --rbind /dev "$root/dev"; mount --make-rslave "$root/dev"
    mode=-c
    if [[ -f "$root/boot/initrd.img-${kernels[0]}" ]]; then mode=-u; fi
    # Generic Live image: never autodetect the runner's swap as a resume device.
    resume_config="$root/etc/initramfs-tools/conf.d/zzzz-kokage-build-resume"
    [[ ! -e $resume_config ]]
    mkdir -p "$(dirname "$resume_config")"
    printf 'RESUME=none\n' > "$resume_config"
    chroot "$root" /usr/bin/env HOME=/root RESUME=none update-initramfs "$mode" -k "${kernels[0]}" > "$out/initrd-refresh.log" 2>&1
    rm -f -- "$resume_config"
    cp "$root/boot/initrd.img-${kernels[0]}" "$scratch/initrd.img"
    chroot "$root" lsinitramfs "/boot/initrd.img-${kernels[0]}" > "$out/initrd-contents.txt"
    grep -q 'fonts/truetype/kokage/PretendardVariable.ttf' "$out/initrd-contents.txt"
    grep -q 'plymouth/themes/kokage/kokage.script' "$out/initrd-contents.txt"
    while IFS= read -r target; do umount "$target"; done < <(findmnt --raw --noheadings --output TARGET | awk -v base="$root/" 'index($0,base)==1' | sort -r)
    printf 'boot_ui=refreshed\nkernel=%s\ninstaller=unchanged\nresume_build_autodetection=disabled\n' "${kernels[0]}" > "$out/boot-ui.txt"
fi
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
replacements=(live/filesystem.squashfs "$scratch/filesystem.squashfs")
if [[ $boot_ui == true ]]; then
    maps+=(-map "$scratch/initrd.img" /live/initrd.img)
    replacements+=(live/initrd.img "$scratch/initrd.img")
fi
if [[ -f "$point/live/filesystem.size" ]]; then
    cut -f1 "$out/rootfs-size.txt" > "$scratch/filesystem.size"
    maps+=(-map "$scratch/filesystem.size" /live/filesystem.size)
    replacements+=(live/filesystem.size "$scratch/filesystem.size")
fi
# Refresh manifests for every replaced file, not just the squashfs.
for name in md5sum.txt sha256sum.txt sha512sum.txt SHA256SUMS; do
    if [[ -f "$point/$name" ]]; then
        cp "$point/$name" "$scratch/$name"
        python3 - "$scratch/$name" "${replacements[@]}" <<'PY'
import hashlib,pathlib,sys
p=pathlib.Path(sys.argv[1]);pairs=sys.argv[2:]
algo='md5' if p.name.startswith('md5') else 'sha512' if p.name.startswith('sha512') else 'sha256'
digests={}
for name,local in zip(pairs[::2],pairs[1::2]):
    with open(local,'rb') as stream:digests[name]=hashlib.file_digest(stream,algo).hexdigest()
lines=[]
for line in p.read_text().splitlines():
    fields=line.split()
    name=fields[-1].lstrip('*./') if fields else ''
    if name in digests:line=digests[name]+line[len(fields[0]):]
    lines.append(line)
p.write_text('\n'.join(lines)+'\n')
PY
        maps+=(-map "$scratch/$name" "/$name")
    fi
done
xorriso -indev "$repo/artifacts/base/kokage-amd64.iso" -outdev "$out/kokage-amd64.iso" -boot_image any replay "${maps[@]}"
umount "$point"
mount -o loop,ro "$out/kokage-amd64.iso" "$point"
for name in md5sum.txt sha256sum.txt sha512sum.txt SHA256SUMS; do
    if [[ -f "$point/$name" ]]; then
        case "$name" in md5*) tool=md5sum;; sha512*) tool=sha512sum;; *) tool=sha256sum;; esac
        (cd "$point" && "$tool" --check "$name") >> "$out/iso-content-checksums.log"
    fi
done
umount "$point"
stat -c '%s' "$scratch/filesystem.squashfs" > "$out/squashfs-size.txt"
stat -c '%s' "$out/kokage-amd64.iso" > "$out/iso-size-bytes.txt"
(cd "$out" && sha256sum kokage-amd64.iso > SHA256SUMS)
xorriso -indev "$out/kokage-amd64.iso" -report_el_torito plain > "$out/boot-catalog.txt" 2>&1
grep -q BIOS "$out/boot-catalog.txt"
grep -q UEFI "$out/boot-catalog.txt"
printf 'commit=%s\nbase_commit=%s\nbase_run=%s\nboot_ui_refreshed=%s\nmethod=unchanged packages; native rebuilt only on source change; static assets overlay\n' "$KOKAGE_SOURCE_COMMIT" "$base" "$KOKAGE_BASE_RUN" "$boot_ui" > "$out/build-info.txt"
