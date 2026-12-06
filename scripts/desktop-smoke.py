"""Boot a CI-only copy of a production ISO and collect desktop evidence."""
import argparse
import os
import pathlib
import shutil
import subprocess
import tempfile
from vm_checks import desktop_boot


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit("GitHub-hosted CI only")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=pathlib.Path)
    parser.add_argument("--firmware", choices=("bios", "uefi"), default="bios")
    parser.add_argument("--mode", choices=("baseline", "live"), default="live")
    parser.add_argument("--fixture", type=pathlib.Path, default=pathlib.Path("artifacts/ci-bundle"))
    parser.add_argument("--output", type=pathlib.Path, default=pathlib.Path("artifacts"))
    parser.add_argument("--memory-mib",type=int,choices=(2048,4096),default=2048)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="kokage-desktop-", dir=os.environ["RUNNER_TEMP"]) as temporary:
        work = pathlib.Path(temporary)
        bundle = work / "bundle"
        shutil.copytree(args.fixture, bundle)
        (bundle / "mode").write_text(args.mode + "\n")
        append = ("boot=live components quiet splash plymouth.ignore-serial-consoles username=live hostname=kokage "
                  f"locales={'en_US' if args.mode == 'baseline' else 'ko_KR'}.UTF-8 "
                  "keyboard-layouts=us console=tty0 console=ttyS0,115200n8 "
                  "hooks=file:///run/live/medium/kokage-ci/setup-live.sh")
        (work / "isolinux.cfg").write_text(
            f"default ci\nprompt 0\ntimeout 1\nlabel ci\n linux /live/vmlinuz\n append initrd=/live/initrd.img {append}\n")
        (work / "grub.cfg").write_text(
            f"set default=0\nset timeout=1\nmenuentry 'CI only' {{\n linux /live/vmlinuz {append}\n initrd /live/initrd.img\n}}\n")
        test_iso = work / "test-only.iso"
        with (args.output / f"remaster-{args.mode}-{args.firmware}.log").open("w") as log:
            subprocess.run(["xorriso", "-indev", str(args.iso.resolve()), "-outdev", str(test_iso),
                            "-boot_image", "any", "replay", "-map", str(bundle), "/kokage-ci",
                            "-map", str(work / "isolinux.cfg"), "/isolinux/isolinux.cfg",
                            "-map", str(work / "grub.cfg"), "/boot/grub/grub.cfg"],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
        kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
        command = ["qemu-system-x86_64", "-accel", "kvm" if kvm else "tcg,thread=multi",
                   "-m", str(args.memory_mib), "-smp", "2", "-display", "none", "-monitor", "none", "-no-reboot",
                   "-nic", "user,model=virtio-net-pci"]
        if kvm:
            command += ["-cpu", "host"]
        if args.firmware == "uefi":
            variables = work / "OVMF_VARS_4M.fd"
            shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", variables)
            command += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                        "-drive", f"if=pflash,format=raw,file={variables}"]
        passed, _ = desktop_boot(command, work, args.output.resolve(), args.firmware, args.mode, test_iso)
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
