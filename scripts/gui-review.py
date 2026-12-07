"""CI-only: boot a refined ISO in QEMU and screenshot every Kokage surface.

The guest (scripts/gui-review/scenes.sh) opens each surface in the real LXQt +
KWin session and prints `KOKAGE_SCENE <name>` on the serial console. This host
script takes a QMP screenshot for every marker, plus boot and shutdown frames.
Screenshots go to --output (uploaded as an artifact) and, downscaled to JPEG,
into the job log between KOKAGE_SHOT markers so reviewers without artifact
access can rebuild them.
"""
import argparse
import base64
import io
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time

from vm_checks import QMP


def emit(name, path):
    from PIL import Image
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.width > 1280 and not name.startswith("crop-"):
            image = image.resize((1280, round(image.height * 1280 / image.width)))
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=82)
    data = base64.b64encode(buffer.getvalue()).decode()
    chunks = [data[i:i + 3000] for i in range(0, len(data), 3000)]
    for index, chunk in enumerate(chunks):
        print(f"KOKAGE_SHOT {name} {index + 1}/{len(chunks)} {chunk}", flush=True)


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit("GitHub-hosted CI only")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=pathlib.Path)
    parser.add_argument("--bundle", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="kokage-review-", dir=os.environ["RUNNER_TEMP"]) as temporary:
        work = pathlib.Path(temporary)
        append = ("boot=live components quiet splash plymouth.ignore-serial-consoles username=live hostname=kokage "
                  "locales=ko_KR.UTF-8 keyboard-layouts=us console=tty0 console=ttyS0,115200n8 "
                  "hooks=file:///run/live/medium/kokage-review/setup.sh")
        (work / "isolinux.cfg").write_text(
            f"default review\nprompt 0\ntimeout 1\nlabel review\n linux /live/vmlinuz\n append initrd=/live/initrd.img {append}\n")
        (work / "grub.cfg").write_text(
            f"set default=0\nset timeout=1\nmenuentry 'CI review only' {{\n linux /live/vmlinuz {append}\n initrd /live/initrd.img\n}}\n")
        test_iso = work / "review-only.iso"
        subprocess.run(["xorriso", "-indev", str(args.iso.resolve()), "-outdev", str(test_iso), "-boot_image", "any", "replay",
                        "-map", str(args.bundle.resolve()), "/kokage-review",
                        "-map", str(work / "isolinux.cfg"), "/isolinux/isolinux.cfg",
                        "-map", str(work / "grub.cfg"), "/boot/grub/grub.cfg"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        serial = work / "serial.log"
        scenes_log = work / "scenes.log"
        qmp_path = work / "qmp.sock"
        kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
        resolution = (args.bundle / "ui-resolution").read_text().strip() if (args.bundle / "ui-resolution").exists() else "1920x1200"
        xres, yres = (int(v) for v in resolution.split("x"))
        command = ["qemu-system-x86_64", "-accel", "kvm" if kvm else "tcg,thread=multi", "-m", "4096", "-smp", "2",
                   "-display", "none", "-monitor", "none", "-no-reboot", "-nic", "user,model=virtio-net-pci",
                   "-vga", "none", "-device", f"virtio-vga,xres={xres},yres={yres}", "-audiodev", "none,id=audio0", "-device", "intel-hda", "-device", "hda-duplex,audiodev=audio0",
                   "-serial", f"file:{serial}", "-serial", f"file:{scenes_log}", "-qmp", f"unix:{qmp_path},server=on,wait=off", "-boot", "d", "-cdrom", str(test_iso)]
        if kvm:
            command += ["-cpu", "host"]
        seen = []
        start = time.monotonic()
        qmp = None
        boot_frames = 0
        periodic = 0
        shutdown_frames = None
        with (out / "qemu.log").open("w") as errors:
            process = subprocess.Popen(command, stdout=errors, stderr=subprocess.STDOUT)
            try:
                while time.monotonic() - start < 1500 and process.poll() is None:
                    if qmp is None and qmp_path.exists():
                        try:
                            qmp = QMP(qmp_path)
                        except OSError:
                            qmp = None
                    text = (serial.read_text(errors="replace") if serial.exists() else "") + \
                        (scenes_log.read_text(errors="replace") if scenes_log.exists() else "")
                    elapsed = time.monotonic() - start
                    if qmp and not seen and elapsed > 120 + 120 * periodic:
                        # No markers yet: show what the session looks like.
                        qmp.screenshot(out / f"{args.tag}-wait-{periodic}.png")
                        periodic += 1
                    if qmp and not seen and boot_frames < 14 and elapsed > 4 + boot_frames * 2:
                        target = out / f"{args.tag}-boot-{boot_frames}.png"
                        qmp.screenshot(target)
                        boot_frames += 1
                    for name in re.findall(r"KOKAGE_SCENE ([a-z0-9-]+)\r?\n", text)[len(seen):]:
                        seen.append(name)
                        if name == "shutdown":
                            shutdown_frames = 0
                            try:
                                qmp.call("system_powerdown")
                            except (OSError, RuntimeError):
                                pass
                            continue
                        time.sleep(0.6)
                        target = out / f"{args.tag}-{len(seen):02d}-{name}.png"
                        qmp.screenshot(target)
                        print(f"scene {name} at {elapsed:.1f}s", flush=True)
                    if shutdown_frames is not None and shutdown_frames < 30 and qmp:
                        try:
                            qmp.screenshot(out / f"{args.tag}-shutdown-{shutdown_frames}.png")
                        except (OSError, RuntimeError):
                            break
                        shutdown_frames += 1
                        time.sleep(0.6)
                    time.sleep(0.3)
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait()
        if scenes_log.exists():
            shutil.copyfile(scenes_log, out / "scenes.log")
            scene_lines = scenes_log.read_text(errors="replace").splitlines()
            for line in [l for l in scene_lines if l.startswith(("KOKAGE_METRIC", "KOKAGE_GEOM", "KOKAGE_LOG"))] + scene_lines[-40:]:
                print("SCENES", line[:300])
        if serial.exists():
            shutil.copyfile(serial, out / "serial.log")
            lines = serial.read_text(errors="replace").splitlines()
            interesting = [line for line in lines if re.search(r"KOKAGE_|kokage|review|Failed|failed|error", line)]
            print(f"serial: {len(lines)} lines after {time.monotonic() - start:.0f}s")
            for line in interesting[-80:] + ["--- tail ---"] + lines[-25:]:
                print("SERIAL", line[:300])
    for path in sorted(out.glob(f"{args.tag}-*.png")):
        emit(path.stem, path)
        if "-taskbar" in path.stem or "-tray" in path.stem:
            # Full-resolution strip of the taskbar (both ends) for icon balance.
            from PIL import Image
            with Image.open(path) as image:
                strip = image.convert("RGB").crop((0, max(0, image.height - 140), image.width, image.height))
                left = strip.crop((0, 0, min(image.width, 1000), strip.height))
                right = strip.crop((max(0, image.width - 1000), 0, image.width, strip.height))
                both = Image.new("RGB", (left.width + right.width + 8, strip.height), "white")
                both.paste(left, (0, 0)); both.paste(right, (left.width + 8, 0))
                crop = out / f"crop-{path.stem}.png"
                both.save(crop)
            emit(f"crop-{path.stem}", crop)
    print(f"scenes: {' '.join(seen) or 'none'}")
    if (args.bundle / "rc-review").exists():
        transcript = (out / "scenes.log").read_text(errors="replace")
        scale = (args.bundle / "ui-scale").read_text().strip()
        expected = "KOKAGE_RC_PASS" if scale == "1" else "KOKAGE_RC_GUI_ONLY"
        pages = {"control-" + page for page in ("audio", "display", "power", "input")}
        visible = set()
        pattern = r"^KOKAGE_GEOM (\S+) window=(\d+),(\d+),(\d+),(\d+) dock=(\d+),(\d+),(\d+),(\d+)"
        for match in re.finditer(pattern, transcript, re.MULTILINE):
            x, y, width, height, dx, dy, dw, dh = map(int, match.groups()[1:])
            fits = width > 0 and height > 0 and x + width <= xres and y + height <= yres
            clear = x + width <= dx or dx + dw <= x or y + height <= dy or dy + dh <= y
            if fits and clear and dw > 0 and dh > 0:
                visible.add(match[1])
            else:
                print("Window outside the display or overlapping the dock:", match[0])
        passed = expected in transcript.splitlines() and pages <= visible and pages <= set(seen)
        raise SystemExit(0 if passed else 1)
    raise SystemExit(0 if len(seen) >= 5 else 1)


if __name__ == "__main__":
    main()
