"""Boot the actual ISO through SeaBIOS and OVMF; no disk, host mounts or KVM."""
import argparse
import json
import pathlib
import shutil
import subprocess
import time


def boot(iso, output, firmware, timeout):
    log = output / f"boot-{firmware}.log"
    command = [
        "qemu-system-x86_64", "-accel", "tcg,thread=multi", "-m", "1536",
        "-smp", "2", "-display", "none", "-monitor", "none",
        "-serial", f"file:{log}", "-no-reboot", "-boot", "d",
        "-nic", "user,model=virtio-net-pci", "-cdrom", str(iso),
    ]
    if firmware == "uefi":
        code = pathlib.Path("/usr/share/OVMF/OVMF_CODE_4M.fd")
        variables = output / "OVMF_VARS_4M.fd"
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", variables)
        command += ["-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                    "-drive", f"if=pflash,format=raw,file={variables}"]
    start = time.monotonic()
    status = "FAIL"
    with (output / f"qemu-{firmware}.log").open("w") as errors:
        process = subprocess.Popen(command, stdout=errors, stderr=subprocess.STDOUT)
        try:
            while time.monotonic() - start < timeout:
                text = log.read_text(errors="replace") if log.exists() else ""
                if "KOKAGE_LIVE_READY debian=13 arch=amd64 kernel=" in text:
                    status = "PASS"
                    break
                if "KOKAGE_LIVE_FAILED" in text or "Kernel panic" in text:
                    break
                if process.poll() is not None:
                    break
                time.sleep(2)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    return {"firmware": firmware, "status": status,
            "elapsed_seconds": round(time.monotonic() - start, 1),
            "acceleration": "TCG", "memory_mib": 1536,
            "scope": "live rootfs readiness; installation/network/desktop NOT TESTED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path, default=pathlib.Path("artifacts"))
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--firmware", choices=("bios", "uefi", "both"), default="both")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    modes = ("bios", "uefi") if args.firmware == "both" else (args.firmware,)
    results = [boot(args.iso.resolve(), args.output.resolve(), mode, args.timeout)
               for mode in modes]
    (args.output / "boot-results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    raise SystemExit(0 if all(item["status"] == "PASS" for item in results) else 1)


if __name__ == "__main__":
    main()
