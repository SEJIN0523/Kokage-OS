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
Depends: python3, pkexec, lxqt-policykit, apt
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
if [ "$1" = configure ] && [ -z "${DPKG_ROOT:-}" ] && [ -f /boot/grub/grub.cfg ] && command -v update-grub >/dev/null; then
    update-grub || echo "kokage-desktop: update-grub 실패 — 부팅 메뉴는 이전 상태로 유지됩니다." >&2
fi
exit 0
EOF
chmod 0755 "$stage/DEBIAN/postinst"
deb="$out/kokage-desktop_${version}_amd64.deb"
dpkg-deb --root-owner-group -Zxz --build "$stage" "$deb" >/dev/null
dpkg-deb --info "$deb" | sed -n '1,12p'
printf 'kokage-desktop %s: %s files\n' "$version" "$count"
