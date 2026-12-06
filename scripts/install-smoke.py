"""CI-only unattended installation onto new disposable QEMU disks."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def wait_vm(command, log, errors, timeout, marker=None):
    start = time.monotonic()
    success = False
    with errors.open("w") as stream:
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        try:
            while time.monotonic() - start < timeout:
                content = log.read_text(errors="replace") if log.exists() else ""
                if marker and marker in content:
                    success = True
                    break
                if process.poll() is not None:
                    success = process.returncode == 0 and (
                        marker in content if marker else "KOKAGE_INSTALL_LATE_OK" in content)
                    break
                time.sleep(3)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    return success, round(time.monotonic() - start, 1)


def validate(iso, output, firmware, temporary, timeout, desktop=False, fixture=None, prepare_only=False, memory_mib=2048):
    work = temporary / firmware
    work.mkdir()
    acceleration = "KVM" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "TCG"
    # Fixture never enters the deliverable ISO. Only this new qcow2 is attached.
    disk = work / "test-only.qcow2"
    run(["qemu-img", "create", "-f", "qcow2", str(disk), "12G"])
    password_hash = subprocess.check_output(
        ["openssl", "passwd", "-6", "-stdin"], input=b"kokage-ci-only\n").decode().strip()
    preseed = f"""# CI fixture: never boot on a physical computer.
d-i debian-installer/locale string en_US.UTF-8
d-i keyboard-configuration/xkb-keymap select us
d-i netcfg/enable boolean true
d-i netcfg/choose_interface select auto
d-i netcfg/get_hostname string kokage-ci
d-i netcfg/get_domain string local
d-i hw-detect/load_firmware boolean false
d-i clock-setup/utc boolean true
d-i time/zone string UTC
d-i clock-setup/ntp boolean false
d-i passwd/root-login boolean false
d-i passwd/user-fullname string CI Test User
d-i passwd/username string tester
d-i passwd/user-password-crypted password {password_hash}
d-i user-setup/allow-password-weak boolean true
d-i partman-auto/disk string /dev/vda
d-i partman-auto/method string regular
d-i partman-auto/choose_recipe select atomic
d-i partman-lvm/device_remove_lvm boolean true
d-i partman-md/device_remove_md boolean true
d-i partman-partitioning/confirm_write_new_label boolean true
d-i partman/choose_partition select finish
d-i partman/confirm boolean true
d-i partman/confirm_nooverwrite boolean true
d-i mirror/country string manual
d-i mirror/http/hostname string deb.debian.org
d-i mirror/http/directory string /debian
d-i mirror/http/proxy string
d-i mirror/suite string trixie
d-i apt-setup/use_mirror boolean true
d-i apt-setup/non-free-firmware boolean true
d-i apt-setup/services-select multiselect security, updates
tasksel tasksel/first multiselect
d-i pkgsel/upgrade select none
popularity-contest popularity-contest/participate boolean false
d-i grub-installer/only_debian boolean true
d-i grub-installer/bootdev string /dev/vda
d-i grub-installer/force-efi-extra-removable boolean true
d-i finish-install/reboot_in_progress note
d-i debian-installer/exit/poweroff boolean true
d-i preseed/late_command string cp /cdrom/kokage-ci/installed-check /target/usr/local/sbin/kokage-installed-check; chmod 0755 /target/usr/local/sbin/kokage-installed-check; cp /cdrom/kokage-ci/installed-check.service /target/etc/systemd/system/kokage-installed-check.service; cp /cdrom/kokage-ci/sources.list /target/etc/apt/sources.list; in-target systemctl enable kokage-installed-check.service; echo KOKAGE_INSTALL_LATE_OK > /dev/ttyS0
"""
    if firmware == "uefi":
        preseed += "d-i partman-partitioning/default_label string gpt\n"
    if desktop:
        # Text installer supports English; test Korean in the installed desktop.
        late = ("in-target locale-gen ko_KR.UTF-8; in-target update-locale LANG=ko_KR.UTF-8 LANGUAGE=ko:en LC_TIME=ko_KR.UTF-8; "
                "if [ ! -r /target/usr/lib/kokage/installer_apt.py ]; then cp /cdrom/kokage-ci/sources.list /target/etc/apt/sources.list; fi; "
                "mkdir -p /target/opt; cp -a /cdrom/kokage-ci /target/opt/kokage-ci; "
                "cp /cdrom/kokage-ci/kokage-ci.service /target/etc/systemd/system/; "
                "sed -i 's@ExecStart=.*@ExecStart=/bin/sh /opt/kokage-ci/setup-installed.sh@' /target/etc/systemd/system/kokage-ci.service; "
                "cp /cdrom/kokage-ci/kokage-ci.desktop /target/etc/xdg/autostart/; "
                "printf '[Seat:*]\\ngreeter-hide-users=true\\n' > /target/etc/lightdm/lightdm.conf.d/90-kokage-ci.conf; "
                "in-target python3 /opt/kokage-ci/configure-greeter.py; "
                "in-target systemctl enable kokage-ci.service; echo KOKAGE_INSTALL_LATE_OK > /dev/ttyS0")
        preseed = '\n'.join('d-i preseed/late_command string ' + late if line.startswith('d-i preseed/late_command ') else line
                            for line in preseed.splitlines()) + '\n'
    (work / "preseed.cfg").write_text(preseed)
    (work / "installed-check").write_text("""#!/bin/sh
set -eu
grep -q '^13\\.' /etc/debian_version
test "$(findmnt -n -o FSTYPE /)" = ext4
test -s /etc/kokage-release
id tester >/dev/null
runuser -u tester -- test -r /etc/kokage-release
case "$(uname -r)" in 6.12.*-amd64) ;; *) exit 1 ;; esac
printf 'KOKAGE_INSTALLED_READY debian=13 rootfs=ext4 kernel=%s\\n' "$(uname -r)" > /dev/ttyS0
df -B1 / > /dev/ttyS0
""")
    (work / "installed-check.service").write_text("""[Unit]
Description=CI fixture installed-root readiness check
After=systemd-user-sessions.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/kokage-installed-check
[Install]
WantedBy=multi-user.target
""")
    (work / "sources.list").write_text(
        "deb https://deb.debian.org/debian trixie main non-free-firmware\n"
        "deb https://deb.debian.org/debian trixie-updates main non-free-firmware\n"
        "deb https://security.debian.org/debian-security trixie-security main non-free-firmware\n")
    arguments = ("auto=true priority=critical file=/cdrom/preseed.cfg "
                 "locale=en_US.UTF-8 keymap=us interface=auto "
                 "--- console=tty0 console=ttyS0,115200n8")
    (work / "isolinux.cfg").write_text(
        "default ci-install\nprompt 0\ntimeout 1\nlabel ci-install\n"
        " kernel /install/vmlinuz\n"
        f" append initrd=/install/initrd.gz {arguments}\n")
    (work / "grub.cfg").write_text(
        "set default=0\nset timeout=1\nmenuentry 'CI installation (disposable VM only)' {\n"
        f" linux /install/vmlinuz {arguments}\n initrd /install/initrd.gz\n}}\n")
    test_iso = work / "test-only.iso"
    with (output / f"remaster-{firmware}.log").open("w") as log:
        remaster = ["xorriso", "-indev", str(iso), "-outdev", str(test_iso),
             "-boot_image", "any", "replay",
             "-map", str(work / "isolinux.cfg"), "/isolinux/isolinux.cfg",
             "-map", str(work / "grub.cfg"), "/boot/grub/grub.cfg",
             "-map", str(work / "preseed.cfg"), "/preseed.cfg",
             "-map", str(work / "installed-check"), "/kokage-ci/installed-check",
             "-map", str(work / "installed-check.service"), "/kokage-ci/installed-check.service",
             "-map", str(work / "sources.list"), "/kokage-ci/sources.list"]
        if desktop:
            remaster += ["-map", str(fixture), "/kokage-ci",
                         "-map", str(work / "sources.list"), "/kokage-ci/sources.list"]
        run(remaster, stdout=log, stderr=subprocess.STDOUT)
    common = ["qemu-system-x86_64", "-accel", "kvm" if acceleration == "KVM" else "tcg,thread=multi", "-m", str(memory_mib),
              "-smp", "2", "-display", "none", "-monitor", "none", "-no-reboot",
              "-nic", "user,model=virtio-net-pci",
              "-drive", f"file={disk},format=qcow2,if=virtio"]
    if acceleration == "KVM":
        common += ["-cpu", "host"]
    if firmware == "uefi":
        variables = work / "OVMF_VARS_4M.fd"
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", variables)
        common += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                   "-drive", f"if=pflash,format=raw,file={variables}"]
    install_log = output / f"install-{firmware}.log"
    installed, install_seconds = wait_vm(
        common + ["-boot", "d", "-cdrom", str(test_iso), "-serial", f"file:{install_log}"],
        install_log, output / f"install-qemu-{firmware}.log", timeout)
    booted = False
    boot_seconds = None
    if installed and prepare_only:
        # Installation evidence does not imply boot, desktop or authentication.
        shutil.copyfile(disk, output / f'prepared-{firmware}.qcow2')
        return {'firmware': firmware, 'installation': 'PASS', 'verification': 'NOT TESTED',
                'installed_boot': 'NOT TESTED', 'graphical_login': 'NOT TESTED',
                'lock_unlock': 'NOT TESTED', 'install_seconds': install_seconds,
                'acceleration': acceleration, 'purpose': 'CI-only disposable backing disk'}
    if installed:
        if desktop:
            from vm_checks import desktop_boot
            scale_file=fixture/'ui-scale'
            scale=int(scale_file.read_text()) if scale_file.exists() else 1
            assert scale in (1,2)
            booted, boot_seconds = desktop_boot(common, work, output, firmware, "installed",display_scale=scale)
        else:
            boot_log = output / f"installed-boot-{firmware}.log"
            booted, boot_seconds = wait_vm(
                common + ["-boot", "c", "-serial", f"file:{boot_log}"], boot_log,
                output / f"installed-qemu-{firmware}.log", 300,
                "KOKAGE_INSTALLED_READY debian=13 rootfs=ext4 kernel=6.12.")
    details={}
    if desktop and installed:
        detail_path=output/f'result-installed-{firmware}.json'
        if detail_path.exists():details=json.loads(detail_path.read_text())
    return {"firmware": firmware, "installation": "PASS" if installed else "FAIL",
            "installed_boot": details.get('disk_boot', 'PASS' if booted else ('FAIL' if installed else 'NOT TESTED')),
            "verification": "PASS" if booted else ("FAIL" if installed else "NOT TESTED"),
            "install_seconds": install_seconds, "boot_seconds": boot_seconds,
            "disk": "new disposable 12 GiB qcow2, no host disks", "acceleration": acceleration,
            "graphical_login": details.get('graphical_login','NOT TESTED'),
            "network_audio": details.get('network_audio','NOT TESTED'),
            "lock_unlock": details.get('lock_unlock','NOT TESTED'),
            "real_hardware": "NOT TESTED"}


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit("Run only on disposable GitHub-hosted runners")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path, default=pathlib.Path("artifacts"))
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--firmware", choices=("bios", "uefi", "both"), default="both")
    parser.add_argument("--desktop", action="store_true")
    parser.add_argument("--prepare-only", action="store_true", help="Retain CI disk; skip boot/auth")
    parser.add_argument("--fixture", type=pathlib.Path, default=pathlib.Path("artifacts/ci-bundle"))
    parser.add_argument("--memory-mib",type=int,choices=(2048,4096),default=2048)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    modes = ("bios", "uefi") if args.firmware == "both" else (args.firmware,)
    for firmware in modes:
        with tempfile.TemporaryDirectory(prefix="kokage-install-", dir=os.environ["RUNNER_TEMP"]) as temp:
            results.append(validate(args.iso.resolve(), args.output.resolve(), firmware,
                                    pathlib.Path(temp), args.timeout, args.desktop, args.fixture.resolve(), args.prepare_only, args.memory_mib))
        (args.output / "install-results.json").write_text(json.dumps(results, indent=2) + "\n")
        print(json.dumps(results[-1]), flush=True)
    criterion = 'installation' if args.prepare_only else 'verification'
    raise SystemExit(0 if all(item[criterion] == "PASS" for item in results) else 1)


if __name__ == "__main__":
    main()
