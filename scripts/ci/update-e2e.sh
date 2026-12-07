#!/bin/bash
# Real version-to-version online update test, inside a disposable Debian 13 container.
#
#   docker run --rm -v "$PWD:/src:ro" -v "$DEBS:/in:ro" debian:trixie bash /src/scripts/ci/update-e2e.sh
#
# Uses the real kokage-desktop .deb from the ISO build, a throw-away signing key and a
# local signed repository built by scripts/apt-repo.sh — the same script that publishes
# the real repository. Checks: signed install of 1.0.0, kokage-update sees 1.0.1 with its
# change list, the update job installs it, rollback returns to 1.0.0, and a published
# version can never be replaced with different content.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
apt-get update -qq
apt-get install -y -qq --no-install-recommends apt-utils gnupg python3 pkexec lxqt-policykit dpkg-dev ca-certificates xz-utils >/dev/null
deb=$(ls /in/kokage-desktop_*_amd64.deb)
base=$(dpkg-deb -f "$deb" Version)
next="${base%.*}.$(( ${base##*.} + 1 ))"
echo "== base $base -> next $next"

export GNUPGHOME; GNUPGHOME=$(mktemp -d)
gpg --batch --passphrase '' --quick-gen-key 'Kokage CI throw-away <ci@invalid>' ed25519 sign 1d 2>/dev/null
KOKAGE_APT_KEY=$(gpg --list-keys --with-colons | awk -F: '/^fpr/{print $10; exit}')
export KOKAGE_APT_KEY
repo=/tmp/repo
bash /src/scripts/apt-repo.sh "$repo" "$deb"
# Throw-away key in its own keyring: kokage-desktop itself ships the real public key at
# /usr/share/keyrings/kokage-archive-keyring.gpg, which the test must not depend on or replace.
mkdir -p /etc/apt/keyrings
gpg --export "$KOKAGE_APT_KEY" > /etc/apt/keyrings/kokage-ci-test.gpg
sed -e "s|https://sejin0523.github.io/Kokage-OS/apt|file://$repo/apt|" \
    -e "s|/usr/share/keyrings/kokage-archive-keyring.gpg|/etc/apt/keyrings/kokage-ci-test.gpg|" \
    /src/config/kokage-apt/kokage.sources > /etc/apt/sources.list.d/kokage.sources
apt-get update -qq
apt-get install -y -qq kokage-desktop >/dev/null
test "$(dpkg-query -W -f='${Version}' kokage-desktop)" = "$base"
echo "PASS: signed repository, kokage-desktop $base installed"

# Unsigned or wrongly signed metadata must be rejected.
cp "$repo/apt/dists/stable/InRelease" /tmp/InRelease.good
sed -i '0,/^Date: /s/^Date: .*/Date: Thu, 01 Jan 2099 00:00:00 UTC/' "$repo/apt/dists/stable/InRelease"
if cmp -s /tmp/InRelease.good "$repo/apt/dists/stable/InRelease"; then echo "FAIL: tamper did not change the index"; exit 1; fi
if apt-get update >/tmp/tamper.log 2>&1 && ! grep -q "signature verification failed\|manipulated\|BADSIG\|is not signed" /tmp/tamper.log; then
    cat /tmp/tamper.log; echo "FAIL: tampered index accepted"; exit 1
fi
grep -m1 "manipulated\|BADSIG\|not signed" /tmp/tamper.log || true
cp /tmp/InRelease.good "$repo/apt/dists/stable/InRelease"
echo "PASS: tampered repository index rejected"

# Next version: same files, bumped version, one marker file and its change list.
work=$(mktemp -d)
dpkg-deb -R "$deb" "$work/pkg"
sed -i "s/^Version: .*/Version: $next/" "$work/pkg/DEBIAN/control"
python3 - "$work/pkg" "$next" <<'PY'
import json, pathlib, sys
root, version = pathlib.Path(sys.argv[1]), sys.argv[2]
control = root / "DEBIAN/control"
text = control.read_text()
head, _, _ = text.partition("Description:")
control.write_text(head + "Description: Kokage OS desktop\n - CI 업데이트 검증 항목\n")
rel = root / "usr/share/kokage/release.json"
data = json.loads(rel.read_text()); data["version"] = version; rel.write_text(json.dumps(data, ensure_ascii=False))
(root / "usr/share/kokage/ci-update-marker").write_text(version)
PY
dpkg-deb --root-owner-group -Zxz -b "$work/pkg" "/tmp/kokage-desktop_${next}_amd64.deb" >/dev/null
bash /src/scripts/apt-repo.sh "$repo" "/tmp/kokage-desktop_${next}_amd64.deb"
apt-get update -qq

useradd -m tester
status=$(runuser -u tester -- kokage-update status)
python3 - "$status" "$base" "$next" <<'PY'
import json, sys
k = json.loads(sys.argv[1])["kokage"]
assert k["installed"] == sys.argv[2], k
assert k["latest"] == sys.argv[3], k
assert k["changelog"][0]["version"] == sys.argv[3] and "CI 업데이트 검증 항목" in k["changelog"][0]["items"], k["changelog"]
print("PASS: kokage-update status shows", k["installed"], "->", k["latest"], "with its change list")
PY

KOKAGE_UPDATE_JOB=1 /usr/lib/kokage/update-helper run-install
test "$(dpkg-query -W -f='${Version}' kokage-desktop)" = "$next"
test -f /usr/share/kokage/ci-update-marker
python3 - <<'PY'
import json
s = json.load(open("/var/lib/kokage-update/state.json"))
h = json.load(open("/var/lib/kokage-update/history.json"))
m = json.load(open("/var/lib/kokage-update/rollback/manifest.json"))
assert s["state"] == "idle" and s["reboot_required"], s
assert h[0]["result"] == "success", h
assert any(p["name"] == "kokage-desktop" and p["deb"] for p in m["packages"]), m
print("PASS: update job installed the new version; previous version kept for rollback")
PY
runuser -u tester -- kokage-update status | python3 -c 'import json,sys; k=json.load(sys.stdin)["kokage"]; assert k["rollback"]["available"], k; print("PASS: rollback offered:", k["rollback"]["version"])'

KOKAGE_UPDATE_JOB=1 /usr/lib/kokage/update-helper run-rollback
test "$(dpkg-query -W -f='${Version}' kokage-desktop)" = "$base"
test ! -e /usr/share/kokage/ci-update-marker
python3 -c 'import json; h=json.load(open("/var/lib/kokage-update/history.json")); assert h[0]["result"]=="rolled-back", h; print("PASS: rollback returned to the previous version")'

# A published version is immutable.
echo changed > "$work/pkg/usr/share/kokage/ci-changed"
dpkg-deb --root-owner-group -Zxz -b "$work/pkg" /tmp/changed.deb >/dev/null
if bash /src/scripts/apt-repo.sh "$repo" /tmp/changed.deb 2>/dev/null; then echo "FAIL: republished $next"; exit 1; fi
echo "PASS: an already published version cannot be replaced"
echo KOKAGE_UPDATE_E2E_PASS
