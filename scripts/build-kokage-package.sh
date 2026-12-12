#!/bin/bash
# Move Kokage's own files out of the live-build includes into one Debian package,
# kokage-desktop_<version>_amd64.deb, so an installed system can update them
# through APT (the signed Kokage repository on GitHub Pages).
#
#   bash scripts/build-kokage-package.sh <includes.chroot> <output-dir>
#
# Packaged: files under usr/ or etc/ whose path has a component starting with
# "kokage"/"Kokage"/"org.kokage", or whose file name contains "kokage"
# (e.g. the Qt style plugin libkokage.so). Not packaged: /etc/skel defaults,
# the live-only check, /usr/local, /boot — they stay ISO-only includes.
# /etc files are Kokage-managed scripts, not conffiles: an update replaces them.
set -euo pipefail
includes=$(realpath "$1")
out=$(realpath "$2")
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$includes/usr/share/kokage/release.json")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(\+[a-z0-9.]+)?$ ]]
stage=$(mktemp -d /tmp/kokage-package.XXXXXX)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/DEBIAN" "$out"

python3 "$(dirname "$0")/../tools/collections/files_package.py" "$includes"
count=0
while IFS= read -r -d '' file; do
    rel=${file#"$includes"/}
    case "$rel" in
        usr/*|etc/*) ;;
        *) continue ;;
    esac
    case "$rel" in
        etc/skel/*|usr/local/*|etc/systemd/system/kokage-live-check.service|*/__pycache__/*) continue ;;
    esac
    owned=false
    IFS=/ read -r -a parts <<< "$rel"
    for part in "${parts[@]}"; do
        case "$part" in kokage*|Kokage*|org.kokage*) owned=true ;; esac
    done
    case "$(basename "$rel")" in *kokage*|*Kokage*) owned=true ;; esac
    [ "$owned" = true ] || continue
    mkdir -p "$stage/$(dirname "$rel")"
    mv "$file" "$stage/$rel"
    count=$((count + 1))
done < <(find "$includes" \( -type f -o -type l \) -print0)
test "$count" -gt 50
# /etc/skel stays ISO-only, but the login-time migration needs today's defaults on
# updated systems too: ship copies (1.0.9: Print · Win+I · Windows · Alt+F4 never
# reached accounts because the migration compared with the install-time skel file).
install -D -m0644 "$includes/etc/skel/.config/lxqt/globalkeyshortcuts.conf" \
    "$stage/usr/share/kokage/defaults/globalkeyshortcuts.conf"
# Modes: the ISO gets execute bits from chroot hooks (0400/0460), which never run on an
# installed system, so set them here. Scripts (#!) and ELF files are 0755, the rest 0644.
# Without this an update left kokage-profile, kokage-lock and others non-executable.
while IFS= read -r -d '' file; do
    magic=$(head -c 4 "$file" | od -An -c | tr -d ' ')
    case "$file" in
        "$stage"/usr/bin/*|"$stage"/usr/sbin/*|"$stage"/usr/libexec/*) chmod 0755 "$file" ;;
        *) case "$magic" in '#!'*|177ELF) chmod 0755 "$file" ;; *) chmod 0644 "$file" ;; esac ;;
    esac
done < <(find "$stage" -path "$stage/DEBIAN" -prune -o -type f -print0)
# Remove directories the move left empty (never directories still holding ISO-only files).
find "$includes" -depth -type d -empty -delete

changes=$(python3 - "$stage/usr/share/kokage/changelog.json" "$version" <<'PY'
import json, sys
entries = json.load(open(sys.argv[1], encoding="utf-8"))
entry = next((e for e in entries if e.get("version") == sys.argv[2]), {"items": []})
# Description continuation lines: one change per line, read back by kokage-update.
print("\n".join(" - " + item.replace("\n", " ") for item in entry.get("items", [])) or " - Kokage OS " + sys.argv[2])
PY
)
size=$(du -sk "$stage" | cut -f1)
cat > "$stage/DEBIAN/control" <<EOF
Package: kokage-desktop
Version: $version
Architecture: amd64
Maintainer: Kokage OS <noreply@users.noreply.github.com>
Installed-Size: $size
Depends: python3, pkexec, lxqt-policykit, apt, breeze-cursor-theme, python3-pyqt6, qt6-svg-plugins, libkf6iconthemes-bin
Breaks: kokage-files-preview, kokage-collections-preview
Replaces: kokage-files-preview, kokage-collections-preview
Section: x11
Priority: optional
Homepage: https://github.com/SEJIN0523/Kokage-OS
Description: Kokage OS desktop — settings, tools, themes and session scripts
$changes
EOF
# GRUB settings and /etc/grub.d scripts ship in this package; regenerate the
# menu so an update reaches the boot menu. update-grub only reads other disks
# (os-prober) and writes /boot/grub/grub.cfg — never the ESP or other systems.
cat > "$stage/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
# Refresh the boot menu theme only where the installer put Kokage's (never the ESP).
if [ "$1" = configure ] && [ -z "${DPKG_ROOT:-}" ] && [ -f /boot/grub/themes/kokage/theme.txt ] && [ -f /usr/share/kokage/grub-theme/theme.txt ]; then
    cp -a /usr/share/kokage/grub-theme/. /boot/grub/themes/kokage/ || true
fi
if [ "$1" = configure ] && [ -z "${DPKG_ROOT:-}" ] && [ -f /boot/grub/grub.cfg ] && command -v update-grub >/dev/null; then
    update-grub || echo "kokage-desktop: update-grub 실패 — 부팅 메뉴는 이전 상태로 유지됩니다." >&2
fi
if [ "$1" = configure ] && [ -z "${DPKG_ROOT:-}" ] && [ -d /run/systemd/system ] && command -v systemctl >/dev/null; then
    systemctl daemon-reload || true
    if [ -r /sys/class/dmi/id/sys_vendor ] && [ -r /sys/class/dmi/id/product_name ] &&
       grep -qi '^Apple' /sys/class/dmi/id/sys_vendor &&
       grep -q '^MacBook' /sys/class/dmi/id/product_name &&
       [ -w /sys/devices/system/cpu/intel_pstate/no_turbo ]; then
        systemctl enable --now kokage-thermal.service ||
            echo "kokage-desktop: MacBook low-heat profile could not be applied. Retry with sudo kokage-thermal apply." >&2
    fi
fi
exit 0
EOF
chmod 0755 "$stage/DEBIAN/postinst"
deb="$out/kokage-desktop_${version}_amd64.deb"
dpkg-deb --root-owner-group -Zxz --build "$stage" "$deb" >/dev/null
dpkg-deb --info "$deb" | sed -n '1,12p'
printf 'kokage-desktop %s: %s files\n' "$version" "$count"
