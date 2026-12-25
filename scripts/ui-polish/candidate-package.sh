#!/bin/bash
# Run only inside the disposable Debian13 Actions container after real-app checks.
set -euo pipefail
mapfile -t bases < <(find artifacts/baseline-build -name 'kokage-desktop_*.deb' -type f)
[[ ${#bases[@]} = 1 ]]
base=${bases[0]}
[[ $(dpkg-deb -f "$base" Package) = kokage-desktop && $(dpkg-deb -f "$base" Version) = 1.0.11 ]]
[[ $(dpkg-deb -f "$base" Architecture) = amd64 ]]
work=$(mktemp -d /tmp/kokage-candidate.XXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/includes" artifacts/ui-polish/package
dpkg-deb -x "$base" "$work/includes"
# Only reviewed theme paths may be added to this isolated candidate.
python3 tools/collections/stage_candidate.py /tmp/qa-stage "$work/includes" "$work/collections.json"
python3 tools/collections/check.py "$work/includes"
install -m0755 native/kokage-control/kokage-control "$work/includes/usr/bin/kokage-control"
install -m0644 native/kokage-style/libkokage.so "$work/includes/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so"
for scheme in /tmp/qa-stage/usr/share/qtermwidget6/color-schemes/Kokage*.colorscheme; do
    install -m0644 "$scheme" "$work/includes/usr/share/qtermwidget6/color-schemes/$(basename "$scheme")"
done
version=$(python3 -c 'import json; print(json.load(open("config/includes.chroot/usr/share/kokage/release.json"))["version"])')
# 1.0.16 security files, absent from the 1.0.11 base. Same list extends the allow-list below.
security_payload=(
    etc/apt/apt.conf.d/20kokage-periodic etc/apt/apt.conf.d/60-kokage-security
    etc/clamav/kokage-freshclam.conf
    etc/systemd/system/apt-daily-upgrade.service.d/kokage-battery.conf
    etc/systemd/system/apt-daily.service.d/kokage-battery.conf
    usr/bin/kokage-security usr/lib/kokage/security-firewall usr/lib/kokage/security_policy.py
    usr/lib/kokage/update-helper usr/lib/kokage/update_core.py
    usr/lib/systemd/system/kokage-firewall.service usr/lib/systemd/system/kokage-signatures.service
    usr/lib/systemd/system/kokage-signatures.timer usr/share/applications/kokage-security.desktop
    usr/share/polkit-1/actions/org.kokage.security.policy
)
for file in "${security_payload[@]}"; do
    install -D -m0644 "config/includes.chroot/$file" "$work/includes/$file"
done
install -m0644 config/includes.chroot/usr/share/kokage/{release,changelog}.json "$work/includes/usr/share/kokage/"
install -D -m0644 config/includes.chroot/etc/skel/.config/lxqt/globalkeyshortcuts.conf "$work/includes/etc/skel/.config/lxqt/globalkeyshortcuts.conf"
bash scripts/build-kokage-package.sh "$work/includes" artifacts/ui-polish/package
candidate="artifacts/ui-polish/package/kokage-desktop_${version}_amd64.deb"
dpkg-deb -x "$base" "$work/before"
dpkg-deb -x "$candidate" "$work/after"
python3 - "$work/before" "$work/after" "$work/collections.json" "$version" "${security_payload[@]}" <<'PY'
from pathlib import Path
import sys,json,hashlib
before,after,collections=map(Path,sys.argv[1:4])
def manifest(root):
    out={}
    for p in root.rglob('*'):
        if p.is_symlink():out[str(p.relative_to(root))]=('symlink',str(p.readlink()))
        elif p.is_file():out[str(p.relative_to(root))]=('file',hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mode&0o777)
    return out
b,a=manifest(before),manifest(after)
diff=sorted(p for p in b.keys()|a.keys() if b.get(p)!=a.get(p))
allowed={'usr/bin/kokage-control','usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so','usr/share/kokage/release.json'}
terminal_prefix='usr/share/qtermwidget6/color-schemes/'
terminal_names={str(p.relative_to(after)) for p in (after/terminal_prefix).glob('Kokage*.colorscheme')}
reviewed=set(json.loads(collections.read_bytes()))
assert reviewed <= a.keys()
allowed |= terminal_names | reviewed | set(sys.argv[5:]) | {
    'usr/share/kokage/changelog.json','usr/lib/kokage-collections/files.py',
    'usr/lib/kokage-collections/preview.py','usr/bin/kokage-files-preview',
    'usr/share/applications/kokage-files-preview.desktop'}
assert json.loads((after/'usr/share/kokage/changelog.json').read_bytes())[0]['version']==sys.argv[4]
assert set(diff)<=allowed,diff
import configparser
for name in terminal_names:
    cfg=configparser.ConfigParser();cfg.read(after/name)
    for role in ['Foreground','Background']:
        assert cfg[role+'Intense']['Color']==cfg[role]['Color']
Path('artifacts/ui-polish/package/content-diff.json').write_text(json.dumps({'changed':diff,'allowed':sorted(allowed)},indent=2))
PY
# A local candidate install/rollback test, NOT a signed public APT publication.
apt-get install --yes --no-install-recommends pkexec lxqt-policykit breeze-cursor-theme libkf6iconthemes-bin
apt-get install --yes --no-install-recommends "$(realpath "$base")"
mkdir -p artifacts/ui-polish/before
chown qa:qa artifacts/ui-polish/before
for scale in 1 2; do
    pixels=1440x900;server=148
    if [ "$scale" = 2 ]; then pixels=2880x1800;server=149; fi
    test ! -e "/tmp/.X${server}-lock"
    runuser -u qa -- env QT_SCALE_FACTOR="$scale" QT_STYLE_OVERRIDE=Kokage QT_QPA_PLATFORMTHEME=lxqt KOKAGE_LXQT_KWIN=1 LANG=ko_KR.UTF-8 \
        xvfb-run -n "$server" -s "-screen 0 ${pixels}x24" dbus-run-session -- python3 scripts/ui-polish/baseline-scenes.py
done
mkdir -p /home/qa/.config/kokage /home/qa/.config/gtk-3.0
printf 'qa bookmark fixture\n' > /home/qa/.config/gtk-3.0/bookmarks
printf 'qa personal preferences\n' > /home/qa/.config/kokage/personal-test
profile_fingerprint() {
    python3 - <<'PYPROFILE'
from pathlib import Path
import hashlib,json
after_profiles=sorted(Path('/tmp').glob('kokage-ui-profile-*'))
before_profiles=sorted(Path('/tmp').glob('kokage-ui-before-*'))
assert len(after_profiles)==2 and len(before_profiles)==2, 'expected real baseline and candidate profiles at both DPRs'
profiles=before_profiles+after_profiles
files={}
for i,profile in enumerate(profiles):
    for path in profile.rglob('*'):
        name=f'profile-{i}/'+str(path.relative_to(profile))
        if path.is_symlink():files[name]={'symlink':str(path.readlink())}
        elif path.is_file():files[name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'mode':path.stat().st_mode&0o777}
print(json.dumps(files,sort_keys=True,ensure_ascii=False))
PYPROFILE
}
before=$(find /home/qa/.config -type f -exec sha256sum {} + | sort)
real_profiles_before=$(profile_fingerprint)
printf '%s\n' "$real_profiles_before" > artifacts/ui-polish/package/profiles-before.json
previous=artifacts/stable-archive/apt/pool/main/k/kokage-desktop/kokage-desktop_1.0.14_amd64.deb
echo "38f825c783852cec8821ee893b6d24c63065f7c0d058d4cb69d0c46d8063f08f  $previous" | sha256sum -c -
apt-get install --yes --no-install-recommends "$(realpath "$previous")"
[[ $(dpkg-query -W -f='${Version}' kokage-desktop) = 1.0.14 ]]
apt-get install --yes --no-install-recommends "$(realpath "$candidate")"
[[ $(dpkg-query -W -f='${Version}' kokage-desktop) = "$version" ]]
[[ "$before" = "$(find /home/qa/.config -type f -exec sha256sum {} + | sort)" ]]
[[ "$real_profiles_before" = "$(profile_fingerprint)" ]]
runuser -u qa -- env QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Kokage timeout 5 /usr/bin/kokage-control --help
# Validate the installed package's standard Qt plugin path, with no developer override.
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -O2 -std=c++17 -fPIC -I native/kokage-ui native/kokage-style/check.cpp -o "$work/check-installed-style" "${flags[@]}"
# Match the actual desktop UID and use a fresh authenticated X server. The
# previous root/:99 probe failed to connect to X, before loading the style.
chmod 0711 "$work"
mkdir -p "$work/home"
chown qa:qa "$work/home" artifacts/ui-polish/package
test ! -e /tmp/.X147-lock
probe_status=0
runuser -u qa -- env HOME="$work/home" XDG_CONFIG_HOME="$work/home/.config" KOKAGE_QA_LABEL=installed \
    QT_DEBUG_PLUGINS=1 QT_QPA_PLATFORM=xcb QT_SCALE_FACTOR=1 LANG=ko_KR.UTF-8 \
    xvfb-run -n 147 -e artifacts/ui-polish/package/xvfb-server.log -s '-screen 0 1440x900x24' \
    "$work/check-installed-style" > artifacts/ui-polish/package/plugin-load.log 2>&1 || probe_status=$?
tail -60 artifacts/ui-polish/package/plugin-load.log
cat artifacts/ui-polish/package/xvfb-server.log
if [ "$probe_status" != 0 ]; then exit "$probe_status"; fi
grep -q '/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so' artifacts/ui-polish/package/plugin-load.log
if [[ ${KOKAGE_COLLECTIONS_QA:-0} = 1 ]]; then
    test -x /usr/bin/kokage-files-preview
    test ! -e /usr/bin/kokage-themes-preview
    runuser -u qa -- env LANG=ko_KR.UTF-8 PYTHONDONTWRITEBYTECODE=1 \
        python3 tools/collections/check_gui.py / artifacts/ui-polish/package/installed
fi
# Explicit downgrade only in this disposable container; never on an owner device.
apt-get install --yes --allow-downgrades --no-install-recommends "$(realpath "$previous")"
[[ $(dpkg-query -W -f='${Version}' kokage-desktop) = 1.0.14 ]]
test -x /usr/bin/kokage-files-preview
apt-get install --yes --allow-downgrades --no-install-recommends "$(realpath "$base")"
test ! -e /usr/bin/kokage-files-preview
[[ $(dpkg-query -W -f='${Version}' kokage-desktop) = 1.0.11 ]]
[[ "$before" = "$(find /home/qa/.config -type f -exec sha256sum {} + | sort)" ]]
[[ "$real_profiles_before" = "$(profile_fingerprint)" ]]
(cd artifacts/ui-polish/package && sha256sum ./*.deb > SHA256SUMS)
printf '%s\n' 'PASS: Debian local package upgrade/rollback; test profile bytes preserved.' \
    'NOT TESTED: signed APT transport, update UI, full installed VM, MacBook.' > artifacts/ui-polish/package/update-report.txt
cat artifacts/ui-polish/package/content-diff.json artifacts/ui-polish/package/update-report.txt
