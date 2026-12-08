#!/bin/bash
# Executed only in a disposable Debian 13 container, never on the user's host.
set -euo pipefail
[[ ${KOKAGE_SECURITY_TEST_CONTAINER:-} == 1 && -f /.dockerenv && $EUID == 0 ]]
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends apt-utils dpkg-dev gnupg unattended-upgrades
apt-cache policy firefox-esr
apt-cache policy firefox-esr | grep 'trixie-security'
cp /src/config/includes.chroot/etc/apt/apt.conf.d/60-kokage-security /etc/apt/apt.conf.d/
apt-config dump | grep -E 'Unattended-Upgrade::(Origins-Pattern|Automatic-Reboot|OnlyOnACPower)'

work=$(mktemp -d)
chmod 755 "$work"
repo="$work/repo"
key="$work/gnupg"
install -d -m 0755 "$repo" "$repo/pool/security" "$repo/pool/ordinary"
install -d -m 0700 "$key"
gpg --homedir "$key" --batch --passphrase '' --quick-generate-key 'Kokage security test fixture' ed25519 sign 1d
gpg --homedir "$key" --batch --export > "$work/fixture.gpg"

make_deb() {
    local name=$1 version=$2 destination=$3
    local root
    root=$(mktemp -d "$work/pkg.XXXXXX")
    mkdir -p "$root/DEBIAN" "$root/usr/share/$name"
    printf 'Package: %s\nVersion: %s\nArchitecture: all\nMaintainer: CI <ci@example.invalid>\nDescription: disposable upgrade fixture\n' \
        "$name" "$version" > "$root/DEBIAN/control"
    printf '%s\n' "$version" > "$root/usr/share/$name/version"
    dpkg-deb --root-owner-group --build "$root" "$destination" >/dev/null
}

publish() {
    local suite=$1 label=$2 channel=$3
    local release="dists/$suite"
    mkdir -p "$release/main/binary-amd64"
    dpkg-scanpackages "pool/$channel" /dev/null > "$release/main/binary-amd64/Packages"
    apt-ftparchive -o APT::FTPArchive::Release::Origin=Debian -o "APT::FTPArchive::Release::Label=$label" \
        -o "APT::FTPArchive::Release::Suite=$suite" -o "APT::FTPArchive::Release::Codename=$suite" \
        -o 'APT::FTPArchive::Release::Architectures=amd64' -o 'APT::FTPArchive::Release::Components=main' \
        release "$release" > "$release/Release"
    gpg --homedir "$key" --batch --yes --clearsign --output "$release/InRelease" "$release/Release"
}

make_deb kokage-ci-secfixture 1 "$work/sec1.deb"
make_deb kokage-ci-upfixture 1 "$work/up1.deb"
dpkg -i "$work/sec1.deb" "$work/up1.deb" >/dev/null
make_deb kokage-ci-secfixture 2 "$repo/pool/security/sec2.deb"
make_deb kokage-ci-upfixture 2 "$repo/pool/ordinary/up2.deb"
(cd "$repo" && publish trixie-security Debian-Security security && publish trixie-updates Debian ordinary)
for source in /etc/apt/sources.list /etc/apt/sources.list.d/*.sources; do
    if [ -f "$source" ]; then mv "$source" "$work/$(basename "$source")"; fi
done
cat > /etc/apt/sources.list.d/test.sources <<EOF
Types: deb
URIs: file:$repo
Suites: trixie-security trixie-updates
Components: main
Signed-By: $work/fixture.gpg
EOF
apt-get update -qq -o APT::Update::Error-Mode=any
apt-cache policy kokage-ci-secfixture kokage-ci-upfixture
unattended-upgrade --debug
test "$(dpkg-query -W -f='${Version}' kokage-ci-secfixture)" = 2
test "$(dpkg-query -W -f='${Version}' kokage-ci-upfixture)" = 1
echo 'PASS: unattended-upgrade selected the signed Debian-Security origin and left ordinary updates pending'
sed -i 's/Label: Debian-Security/Label: Tampered/' "$repo/dists/trixie-security/InRelease"
if apt-get update -o APT::Update::Error-Mode=any; then
    echo 'FAIL: tampered InRelease was accepted' >&2
    exit 1
fi
echo 'PASS: signature mismatch blocks refresh'
