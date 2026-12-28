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

# Runtime-only Firefox defaults. The service always produces harmless empty defaults
# on other hardware; the packaged links disappear on downgrade/removal.
mkdir -p "$stage/usr/lib/firefox-esr/defaults/pref" "$stage/usr/lib/systemd/system/graphical.target.wants"
ln -s /run/kokage-firefox-video/defaults.js "$stage/usr/lib/firefox-esr/defaults/pref/zz-kokage-firefox-video.js"
ln -s ../kokage-firefox-video.service "$stage/usr/lib/systemd/system/graphical.target.wants/kokage-firefox-video.service"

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
Depends: python3, pkexec, lxqt-policykit, apt, breeze-cursor-theme, python3-pyqt6, qt6-svg-plugins, libkf6iconthemes-bin, apparmor, nftables, unattended-upgrades, clamav, clamav-freshclam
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
    systemctl restart kokage-firefox-video.service || echo "kokage-desktop: Firefox video defaults will be checked again on boot." >&2
    if [ -r /sys/class/dmi/id/sys_vendor ] && [ -r /sys/class/dmi/id/product_name ] &&
       grep -qi '^Apple' /sys/class/dmi/id/sys_vendor &&
       grep -q '^MacBook' /sys/class/dmi/id/product_name &&
       [ -w /sys/devices/system/cpu/intel_pstate/no_turbo ]; then
        systemctl enable --now kokage-thermal.service ||
            echo "kokage-desktop: MacBook low-heat profile could not be applied. Retry with sudo kokage-thermal apply." >&2
    fi
    # Only restart an already selected fan profile. A fresh install keeps Apple automatic.
    if [ -f /var/lib/kokage-fan/profile ] && systemctl is-enabled --quiet kokage-fan.service; then
        systemctl restart kokage-fan.service ||
            echo "kokage-desktop: 팬 설정을 확인하세요. sudo journalctl -u kokage-fan" >&2
    fi
    # Security units (1.0.16): the ISO enables them in hook 0470, which never runs on an
    # installed system. Turn them on once when coming from an older version; later updates
    # only refresh the rules, so a user's own choice is kept.
    if [ -z "$2" ] || dpkg --compare-versions "$2" lt 1.0.16; then
        for unit in clamav-freshclam.service clamav-freshclam-once.service clamav-freshclam-once.timer; do
            systemctl disable --now "$unit" >/dev/null 2>&1 || true
            systemctl mask "$unit" >/dev/null 2>&1 || true
        done
        # Never stop nftables.service here: its ExecStop flushes every table on the host.
        if systemctl is-enabled --quiet nftables.service 2>/dev/null; then
            echo "kokage-desktop: 직접 켠 nftables.service를 유지합니다. 부팅 후 Kokage 방화벽 상태를 확인하세요." >&2
        else
            systemctl mask nftables.service >/dev/null 2>&1 || true
        fi
        systemctl enable apparmor.service apt-daily.timer apt-daily-upgrade.timer >/dev/null 2>&1 || true
        systemctl enable --now kokage-signatures.timer >/dev/null || true
        systemctl enable --now kokage-firewall.service >/dev/null ||
            echo "kokage-desktop: 방화벽을 켜지 못했습니다. 설정 → 보안 및 보호에서 확인하세요." >&2
    else
        systemctl try-restart kokage-firewall.service || true
    fi
fi
exit 0
EOF
chmod 0755 "$stage/DEBIAN/postinst"
# Removing the package, or rolling back to a version without the security units, must not
# leave an unmanaged firewall table or masked Debian units behind.
cat > "$stage/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
# Stop the transient video default generator before package removal or rollback.
if [ -z "${DPKG_ROOT:-}" ] && [ -d /run/systemd/system ] && command -v systemctl >/dev/null; then
    case "$1" in
        remove|deconfigure) systemctl stop kokage-firefox-video.service || true ;;
        upgrade) if [ -n "$2" ] && dpkg --compare-versions "$2" lt 1.0.18; then systemctl stop kokage-firefox-video.service || true; fi ;;
    esac
fi
# Stop while the old recovery helper is still on disk. Restore the SMC floor
# before removal/downgrade. Normal upgrades retain the user's selection.
if [ -z "${DPKG_ROOT:-}" ] && [ -d /run/systemd/system ] && command -v systemctl >/dev/null &&
   [ -f /var/lib/kokage-fan/profile ]; then
    case "$1" in
        remove|deconfigure) systemctl disable --now kokage-fan.service ;;
        upgrade)
            if [ -n "$2" ] && dpkg --compare-versions "$2" lt 1.0.17; then
                systemctl disable --now kokage-fan.service
            else
                systemctl stop kokage-fan.service
            fi ;;
    esac
fi
leaving=false
case "$1" in
    remove) leaving=true ;;
    upgrade) if [ -n "$2" ] && dpkg --compare-versions "$2" lt 1.0.16; then leaving=true; fi ;;
esac
if [ "$leaving" = true ] && [ -z "${DPKG_ROOT:-}" ] && [ -d /run/systemd/system ] && command -v systemctl >/dev/null; then
    systemctl disable --now kokage-firewall.service kokage-signatures.timer >/dev/null 2>&1 || true
    if command -v nft >/dev/null; then nft destroy table inet kokage_host || true; fi
    systemctl unmask nftables.service clamav-freshclam.service clamav-freshclam-once.service clamav-freshclam-once.timer >/dev/null 2>&1 || true
fi
exit 0
EOF
chmod 0755 "$stage/DEBIAN/prerm"
deb="$out/kokage-desktop_${version}_amd64.deb"
dpkg-deb --root-owner-group -Zxz --build "$stage" "$deb" >/dev/null
dpkg-deb --info "$deb" | sed -n '1,12p'
printf 'kokage-desktop %s: %s files\n' "$version" "$count"
