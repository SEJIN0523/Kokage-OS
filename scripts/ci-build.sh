#!/bin/bash
set -euo pipefail
# Only a disposable standard GitHub-hosted Ubuntu runner may run this script.
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
[[ ${RUNNER_OS:-} == Linux && $(id -u) == 0 ]]
[[ ${KOKAGE_SOURCE_COMMIT:?} =~ ^[0-9a-f]{40}$ ]]
[[ ${KOKAGE_SOURCE_EPOCH:?} =~ ^[0-9]+$ ]]
repo=$(pwd)
builder=$(mktemp -d "${RUNNER_TEMP:?}/kokage-builder.XXXXXX")
out="$repo/artifacts"
mkdir -p "$out" "$repo/cache"
exec > >(tee "$out/builder.log") 2>&1
cleanup() {
    result=$?
    trap - EXIT
    # All mount targets are descendants of the unique disposable builder.
    while IFS= read -r point; do
        umount "$point" || true
    done < <(findmnt --raw --noheadings --output TARGET | awk -v base="$builder/" 'index($0, base) == 1' | sort -r)
    chown -R "${SUDO_UID:-0}:${SUDO_GID:-0}" "$out" "$repo/cache"
    exit "$result"
}
trap cleanup EXIT
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install --yes --no-install-recommends debootstrap ca-certificates curl gpgv
# Ubuntu 24.04 may predate the Debian 13 signing keys. Extract a pinned official
# keyring locally; never disable debootstrap/APT signature checks.
keydeb="$repo/cache/debian-archive-keyring_2025.1_all.deb"
if [ ! -f "$keydeb" ]; then
    curl --fail --location --retry 2 \
        https://deb.debian.org/debian/pool/main/d/debian-archive-keyring/debian-archive-keyring_2025.1_all.deb \
        -o "$keydeb"
fi
echo "9ea7778e443144ca490668737a8ab22dd3e748bb99e805e22ec055abeb3c7fac  $keydeb" | sha256sum --check -
dpkg-deb --extract "$keydeb" "$builder/keyring"
debootstrap --variant=minbase --arch=amd64 --include=ca-certificates \
    --keyring="$builder/keyring/usr/share/keyrings/debian-archive-keyring.gpg" \
    trixie "$builder" https://deb.debian.org/debian /usr/share/debootstrap/scripts/sid
mount -t proc proc "$builder/proc"
mount --rbind /sys "$builder/sys"
mount --make-rslave "$builder/sys"
mount --rbind /dev "$builder/dev"
mount --make-rslave "$builder/dev"
cp -L /etc/resolv.conf "$builder/etc/resolv.conf"
# Match the target's official components for explicit firmware preflight.
# This is the disposable builder only; signature verification stays enabled.
printf '%s\n' \
    'deb https://deb.debian.org/debian trixie main non-free-firmware' \
    'deb https://deb.debian.org/debian trixie-updates main non-free-firmware' \
    'deb https://security.debian.org/debian-security trixie-security main non-free-firmware' \
    > "$builder/etc/apt/sources.list"
mkdir -p "$builder/workspace" "$builder/out"
cp -a auto config scripts native design themes tools translations "$builder/workspace/"
mount --bind "$out" "$builder/out"
printf 'commit=%s\nsource_date_epoch=%s\nrunner_os=%s\nrunner_arch=%s\n' \
    "$KOKAGE_SOURCE_COMMIT" "$KOKAGE_SOURCE_EPOCH" \
    "$RUNNER_OS" "$RUNNER_ARCH" > "$out/build-info.txt"
chroot "$builder" /usr/bin/env \
    SOURCE_DATE_EPOCH="$KOKAGE_SOURCE_EPOCH" \
    /bin/bash /workspace/scripts/build-in-debian.sh
