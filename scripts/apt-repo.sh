#!/bin/bash
# Add kokage-desktop packages to a signed APT repository tree and (re)sign it.
#
#   KOKAGE_APT_KEY=<key id or fingerprint in the current GNUPGHOME> \
#   bash scripts/apt-repo.sh <repo-root> [package.deb ...]
#
# Layout (served by GitHub Pages under /apt):
#   <repo-root>/apt/pool/main/k/kokage-desktop/kokage-desktop_<ver>_amd64.deb
#   <repo-root>/apt/dists/stable/{InRelease,Release,Release.gpg}
#   <repo-root>/apt/dists/stable/main/binary-amd64/{Packages,Packages.gz}
#   <repo-root>/apt/kokage-archive-keyring.asc   (public key, for reference)
# A version that is already published is never replaced (APT clients would see a
# hash mismatch). The newest 5 versions are kept so rollback can fetch the previous one.
set -euo pipefail
root=$(realpath "$1"); shift
: "${KOKAGE_APT_KEY:?signing key id}"
pool="$root/apt/pool/main/k/kokage-desktop"
dist="$root/apt/dists/stable"
mkdir -p "$pool" "$dist/main/binary-amd64"
for deb in "$@"; do
    test "$(dpkg-deb -f "$deb" Package)" = kokage-desktop
    version=$(dpkg-deb -f "$deb" Version)
    target="$pool/kokage-desktop_${version}_amd64.deb"
    if [ -e "$target" ]; then
        if cmp -s "$deb" "$target"; then
            echo "already published: $version"
            continue
        fi
        echo "REFUSED: kokage-desktop $version is already published with different content. Raise the version in usr/share/kokage/release.json." >&2
        exit 2
    fi
    install -m0644 "$deb" "$target"
    echo "added: $version"
done
# Keep the newest 5 versions.
mapfile -t versions < <(for f in "$pool"/kokage-desktop_*_amd64.deb; do dpkg-deb -f "$f" Version; done | sort -V)
while [ "${#versions[@]}" -gt 5 ]; do
    rm -f "$pool/kokage-desktop_${versions[0]}_amd64.deb"
    echo "pruned: ${versions[0]}"
    versions=("${versions[@]:1}")
done
(cd "$root/apt" && apt-ftparchive packages pool > dists/stable/main/binary-amd64/Packages)
gzip -9nkf "$dist/main/binary-amd64/Packages"
apt-ftparchive \
    -o APT::FTPArchive::Release::Origin="Kokage OS" \
    -o APT::FTPArchive::Release::Label="Kokage OS" \
    -o APT::FTPArchive::Release::Suite=stable \
    -o APT::FTPArchive::Release::Codename=stable \
    -o APT::FTPArchive::Release::Architectures=amd64 \
    -o APT::FTPArchive::Release::Components=main \
    -o APT::FTPArchive::Release::Description="Kokage OS components (Debian 13)" \
    release "$dist" > "$dist/Release.new"
mv "$dist/Release.new" "$dist/Release"
rm -f "$dist/InRelease" "$dist/Release.gpg"
sign=(gpg --batch --yes --pinentry-mode loopback --local-user "$KOKAGE_APT_KEY")
if [ -n "${KOKAGE_APT_PASSPHRASE:-}" ]; then sign+=(--passphrase "$KOKAGE_APT_PASSPHRASE"); fi
"${sign[@]}" --clearsign -o "$dist/InRelease" "$dist/Release"
"${sign[@]}" -abs -o "$dist/Release.gpg" "$dist/Release"
gpg --armor --export "$KOKAGE_APT_KEY" > "$root/apt/kokage-archive-keyring.asc"
touch "$root/.nojekyll"
cat > "$root/index.html" <<EOF
<!doctype html><meta charset="utf-8"><title>Kokage OS APT</title>
<p>Kokage OS 구성 요소 APT 저장소. 설치된 Kokage OS가 자동으로 사용합니다.</p>
<p>게시된 버전: ${versions[*]}</p>
EOF
echo "published versions: ${versions[*]}"
