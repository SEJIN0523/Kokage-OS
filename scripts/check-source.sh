#!/bin/bash
set -euo pipefail
python3 scripts/check-source.py
bash -n scripts/*.sh
sh -n auto/config
for hook in config/hooks/live/* scripts/ci/*.sh; do sh -n "$hook"; done
sh -n config/includes.chroot/usr/local/sbin/kokage-live-check
shellcheck scripts/*.sh scripts/ci/*.sh auto/config config/hooks/live/* config/includes.chroot/usr/local/sbin/kokage-live-check
python3 -m py_compile scripts/*.py
# Reproduce the real live-build binary-hook working-directory boundary.
repo_root=$(pwd)
fixture=$(mktemp -d)
mkdir -p "$fixture/isolinux" "$fixture/boot/grub"
printf 'timeout 0\n' > "$fixture/isolinux/isolinux.cfg"
printf 'set default=0\n' > "$fixture/boot/grub/config.cfg"
(cd "$fixture" && sh "$repo_root/config/hooks/live/0200-boot-timeout.hook.binary")
grep -qx 'timeout 30' "$fixture/isolinux/isolinux.cfg"
grep -qx 'set timeout=3' "$fixture/boot/grub/config.cfg"

sh -n config/includes.chroot/etc/X11/Xsession.d/55kokage-desktop-defaults
shellcheck config/includes.chroot/etc/X11/Xsession.d/55kokage-desktop-defaults
python3 -m py_compile scripts/ci/*.py
bash scripts/test-desktop-defaults.sh

sh -n config/includes.chroot/etc/X11/Xsession.d/56kokage-kwin
shellcheck config/includes.chroot/etc/X11/Xsession.d/56kokage-kwin
python3 scripts/test-diagnostics.py
python3 -m py_compile config/includes.chroot/usr/lib/kokage/*.py
sh -n config/includes.chroot/usr/bin/kokage-diagnostics
shellcheck config/includes.chroot/usr/bin/kokage-diagnostics
python3 scripts/check-azure.py
sh -n config/includes.chroot/usr/bin/kokage-azure
shellcheck config/includes.chroot/usr/bin/kokage-azure

python3 scripts/check-design.py

for locker in config/includes.chroot/usr/bin/kokage-lock config/includes.chroot/usr/bin/kokage-lock-session config/includes.chroot/usr/lib/kokage/lock-screen; do
    sh -n "$locker"
    shellcheck "$locker"
done
python3 scripts/test-locker.py
sh -n config/includes.chroot/usr/bin/kokage-files
shellcheck config/includes.chroot/usr/bin/kokage-files
sh -n config/includes.chroot/usr/bin/kokage-notes
shellcheck config/includes.chroot/usr/bin/kokage-notes
python3 scripts/test-files-defaults.py
python3 scripts/test-system-profiles.py
python3 scripts/test-breeze-display.py
sh -n config/includes.chroot/etc/initramfs-tools/hooks/kokage-fonts
shellcheck config/includes.chroot/etc/initramfs-tools/hooks/kokage-fonts
sh -n config/includes.chroot/usr/bin/kokage-profile
shellcheck config/includes.chroot/usr/bin/kokage-profile
sh -n config/includes.installer/usr/lib/finish-install.d/20kokage-apt-sources
shellcheck config/includes.installer/usr/lib/finish-install.d/20kokage-apt-sources
python3 scripts/test-installer-apt.py
python3 scripts/test-qmp-transport.py

# v1 system pieces (feat/v1-system): Korean key, online update, taskbar, battery, network.
python3 -c 'import sys; compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec")' config/includes.chroot/usr/lib/kokage/update-helper
python3 -c 'import sys; compile(open(sys.argv[1], encoding="utf-8").read(), sys.argv[1], "exec")' config/includes.chroot/usr/lib/kokage/battery-helper
sh -n config/includes.chroot/usr/bin/kokage-update
sh -n config/includes.chroot/etc/grub.d/35_kokage_other_efi
shellcheck config/includes.chroot/usr/bin/kokage-update config/includes.chroot/usr/bin/kokage-taskbar config/includes.chroot/usr/bin/kokage-battery config/includes.chroot/etc/grub.d/35_kokage_other_efi
python3 scripts/test-v1-system.py

# Apple MacBook support (feat/macbook-support)
sh -n config/includes.chroot/usr/bin/kokage-kbd-light
shellcheck config/includes.chroot/usr/bin/kokage-kbd-light config/includes.installer/usr/lib/finish-install.d/25kokage-apple-efi

# Boot settings: fixed policy values, failure rollback, explicit admin authentication.
python3 scripts/test-boot-settings.py
sh -n config/includes.chroot/usr/bin/kokage-boot
shellcheck config/includes.chroot/usr/bin/kokage-boot
