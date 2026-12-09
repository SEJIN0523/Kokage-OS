"""QMP keyboard/screenshots and guest evidence collection for CI VMs."""
import base64
import csv
import io
import json
import os
import pathlib
import re
import socket
import statistics
import subprocess
import time


class QMP:
    def __init__(self, path):
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.settimeout(5)
        self.socket.connect(str(path))
        self.stream = self.socket.makefile("rwb")
        self.stream.readline()
        self.call("qmp_capabilities")

    def call(self, command, arguments=None):
        data = {"execute": command}
        if arguments is not None:
            data["arguments"] = arguments
        self.stream.write(json.dumps(data).encode() + b"\n")
        self.stream.flush()
        while True:
            reply = json.loads(self.stream.readline())
            if "error" in reply:
                raise RuntimeError(reply["error"])
            if "return" in reply:
                return reply["return"]

    def key(self, key):
        self.call("send-key", {"keys": [{"type": "qcode", "data": key}], "hold-time": 80})
        time.sleep(0.12)

    def chord(self, *keys):
        self.call("send-key", {"keys": [{"type": "qcode", "data": key} for key in keys], "hold-time": 80})
        time.sleep(0.12)

    def click(self, x, y):
        # Absolute click at a fraction of the screen. A USB tablet is attached
        # on first use only, so earlier keyboard-only scenes are unchanged.
        if not getattr(self, "tablet", False):
            self.call("device_add", {"driver": "usb-tablet", "bus": "kokage-xhci.0", "id": "kokage-tablet"})
            self.tablet = True
            time.sleep(1.5)
        self.call("input-send-event", {"events": [{"type": "abs", "data": {"axis": "x", "value": int(32767 * x)}},
                                                  {"type": "abs", "data": {"axis": "y", "value": int(32767 * y)}}]})
        time.sleep(.2)
        for down in (True, False):
            self.call("input-send-event", {"events": [{"type": "btn", "data": {"down": down, "button": "left"}}]})
            time.sleep(.1)

    def type_text(self, text):
        plain={"-":"minus"," ":"spc","\n":"ret",".":"dot","/":"slash","=":"equal"}
        shifted={":":"semicolon","_":"minus"}
        for character in text:
            if character in shifted:self.chord('shift',shifted[character])
            elif character.isascii() and character.isupper():self.chord('shift',character.lower())
            else:self.key(plain.get(character,character))

    def launch(self, command, proof, scale=1, light=False):
        # Execute once through the stock runner. Guest process/window and PAM
        # evidence decides success; theme pixels never decide command readiness.
        self.key("esc")
        self.chord("alt", "f2")
        time.sleep(.7)
        self.chord("ctrl", "a")
        self.type_text(command)
        time.sleep(1.5)
        self.screenshot(proof)
        self.key("kp_enter")
        time.sleep(1)
        return True

    def screenshot(self, target):
        from PIL import Image
        ppm = target.with_suffix(".ppm")
        self.call("screendump", {"filename": str(ppm)})
        with Image.open(ppm) as screenshot:
            screenshot.save(target)
        ppm.unlink()

    @staticmethod
    def frame_is_active(proof):
        from PIL import Image, ImageStat
        with Image.open(proof).convert('RGB') as frame:
            if min(frame.size)<480:return False
            small=frame.resize((64,40))
            # QEMU's inactive surface is black with a tiny text notice. A
            # nonzero variance alone incorrectly accepts that notice.
            occupied=sum(max(pixel)>8 for pixel in small.getdata())/(64*40)
            return occupied>.05 and sum(ImageStat.Stat(small).stddev)>1

    def wait_locked_greeter(self, proof, scale, wake=False):
        # Locker process readiness comes from the guest. Pixels are only a
        # generic display-health check; never match a brand colour or logo.
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            if wake:self.key('ctrl')
            time.sleep(1)
            self.screenshot(proof)
            if self.frame_is_active(proof):return True
        return False

    def close(self):
        try:
            self.stream.close()
        except OSError:
            # The guest may already have powered off. A buffered final write
            # must not turn successful shutdown into a collector exception.
            pass
        finally:
            self.socket.close()


def evidence(log, marker):
    # Serial files may be read while printf is still writing a long frame.
    # Only a complete newline-terminated message is evidence.
    match = re.search(re.escape(marker) + r" ([A-Za-z0-9+/=]+)\r?\n", log)
    if not match:
        raise RuntimeError(f"Missing guest evidence: {marker}")
    return base64.b64decode(match[1]).decode("utf-8")


def key_probe(qmp, log, output, prefix):
    """Press the Kokage keys like a person and record what started (evidence, not a gate)."""
    count = lambda marker: log.read_text(errors='replace').count(marker)

    def pressed(keys, marker, timeout=10):
        before = count(marker)
        qmp.chord(*keys)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if count(marker) > before:
                return True
            time.sleep(.25)
        return False

    result = {}
    try:
        qmp.key('esc')
        time.sleep(1)
        result['print'] = pressed(('print',), 'KOKAGE_PROC_UP kokage-capture')
        time.sleep(1.5)
        qmp.screenshot(output / f'key-print-{prefix}.png')
        qmp.key('esc')
        time.sleep(1.5)
        result['meta_i'] = pressed(('meta_l', 'i'), 'KOKAGE_PROC_UP kokage-control', 20)
        time.sleep(3)
        qmp.screenshot(output / f'key-meta-i-{prefix}.png')
        result['alt_f4_window'] = pressed(('alt', 'f4'), 'KOKAGE_PROC_DOWN kokage-control') if result['meta_i'] else None
        time.sleep(1)
        qmp.key('meta_l')
        time.sleep(1.5)
        qmp.screenshot(output / f'key-super-{prefix}.png')
        qmp.key('esc')
        time.sleep(1)
        result['alt_f4_desktop'] = pressed(('alt', 'f4'), 'KOKAGE_PROC_UP lxqt-leave')
        time.sleep(1.5)
        qmp.screenshot(output / f'key-alt-f4-desktop-{prefix}.png')
        qmp.key('esc')
        time.sleep(1)
    except (OSError, RuntimeError) as error:
        result['error'] = str(error)
    (output / f'key-probe-{prefix}.log').write_text('KOKAGE_KEY_PROBE ' + json.dumps(result) + '\n')
    return result


def desktop_boot(common, work, output, firmware, mode, iso=None, display_scale=1):
    prefix = f"{mode}-{firmware}"
    log = output / f"{prefix}.log"
    qmp_path = work / "qmp.sock"
    # Keep paired visual measurements on VirtIO. For ACPI installation/sleep
    # regression use standard emulated VGA: the observed VirtIO surface stayed
    # inactive even after kernel resume and neutral keyboard wake events.
    virtual_gpu = 'std' if mode == 'installed' else 'virtio'
    graphics = ['-vga',virtual_gpu]
    if mode=='installed' and display_scale==2:
        # Standard VGA's default EDID omitted this mode. Advertise the actual
        # test monitor before Xorg starts; never add this to the product image.
        graphics+=['-global','VGA.xres=1920','-global','VGA.yres=1200',
                   '-global','VGA.vgamem_mb=32']
    command = common + graphics + ['-device','qemu-xhci,id=kokage-xhci'] + ["-audiodev", "none,id=audio0",
                        "-device", "intel-hda", "-device", "hda-duplex,audiodev=audio0",
                        "-serial", f"file:{log}", "-qmp", f"unix:{qmp_path},server=on,wait=off"]
    command += ["-boot", "d", "-cdrom", str(iso)] if iso else ["-boot", "c"]
    start = time.monotonic()
    passed = False
    qmp = None
    logged_in = False
    greeter_seconds = None
    typed = False
    gtk_captured = False
    boot_frames = set()
    lock_passed = None
    settings_passed = None
    activation = 'single-keypad-enter; guest managed-window evidence'
    shutdown_passed = None
    shutdown_seconds = None
    suspend_passed = None
    auto_passed = None
    woke = None
    resume_display = None
    apps_results = {}
    with (output / f"{prefix}-qemu.log").open("w") as errors:
        process = subprocess.Popen(command, stdout=errors, stderr=subprocess.STDOUT)
        try:
            while time.monotonic() - start < 900:
                text = log.read_text(errors="replace") if log.exists() else ""
                if qmp is None and qmp_path.exists():
                    qmp = QMP(qmp_path)
                if qmp and mode != "baseline":
                    elapsed = int(time.monotonic() - start)
                    if 3 <= elapsed <= 25 and elapsed not in boot_frames and not typed and not logged_in:
                        qmp.screenshot(output / f"boot-{prefix}-{elapsed}.png")
                        boot_frames.add(elapsed)
                if mode == "installed" and not logged_in and "KOKAGE_GREETER_READY" in text and qmp:
                    greeter_seconds = round(time.monotonic() - start, 2)
                    time.sleep(3)
                    qmp.type_text("tester\n")
                    time.sleep(1)
                    qmp.screenshot(output / f"greeter-{firmware}.png")
                    qmp.type_text("kokage-ci-only\n")
                    logged_in = True
                if not typed and "KOKAGE_INPUT_READY" in text and qmp:
                    time.sleep(1)
                    qmp.type_text("gksrmf ")
                    time.sleep(1)
                    qmp.screenshot(output / f"input-{prefix}.png")
                    qmp.key("ret")
                    typed = True
                if not gtk_captured and "KOKAGE_GTK_READY" in text and qmp:
                    time.sleep(1)
                    qmp.screenshot(output / f"gtk-{prefix}.png")
                    gtk_captured = True
                marker = "KOKAGE_BASELINE_PASS" if mode == "baseline" else "KOKAGE_DESKTOP_PASS"
                if marker in text:
                    passed = True
                    if qmp and mode != "baseline":
                        qmp.screenshot(output / f"files-{prefix}.png")
                        qmp.chord("alt", "f4")
                        time.sleep(.5)
                        qmp.screenshot(output / f"desktop-{prefix}.png")
                        qmp.chord("alt", "f1")
                        time.sleep(1)
                        qmp.screenshot(output / f"menu-{prefix}.png")
                        qmp.key("esc")
                        input_data=json.loads(evidence(text,'KOKAGE_INPUT_RESULT'))
                        scene_scale=input_data.get('scale',1)
                        window_rgb=bytes.fromhex(input_data['window_color'].lstrip('#'))
                        scene_light=sum(window_rgb)>3*128
                        if 'KOKAGE_ESSENTIALS_AVAILABLE' in text and 'KOKAGE_PLASMA_SESSION' not in text and 'KOKAGE_KWIN_LXQT_SESSION' not in text:
                            apps_ok=True
                            for app_name in ('featherpad','lximage-qt','qpdfview','lxqt-archiver','firefox-esr'):
                                command=app_name+(' --new-instance about:blank' if app_name=='firefox-esr' else '')
                                launched=qmp.launch(command,output/f'launch-{app_name}-{prefix}.png',scene_scale,scene_light)
                                deadline=time.monotonic()+12
                                while time.monotonic()<deadline and ('KOKAGE_APP_READY '+app_name) not in log.read_text(errors='replace'):
                                    time.sleep(.25)
                                app_ready=launched and ('KOKAGE_APP_READY '+app_name) in log.read_text(errors='replace')
                                apps_results[app_name]='PASS' if app_ready else 'FAIL'
                                apps_ok=apps_ok and app_ready
                                qmp.screenshot(output/f'app-{app_name}-{prefix}.png')
                                qmp.chord('alt','f4');time.sleep(.5)
                            passed=passed and apps_ok
                        if 'KOKAGE_FUNCTIONS_AVAILABLE' in log.read_text(errors='replace'):
                            # A labelled disposable FAT image is hotplugged only after idle metrics.
                            # Neither the installer nor the host's real disks can be selected.
                            usb=work/'ci-usb.img'
                            with usb.open('wb') as stream:stream.truncate(64*1024*1024)
                            subprocess.run(['mkfs.vfat','-n','KOKAGECI',str(usb)],check=True,stdout=subprocess.DEVNULL)
                            qmp.call('blockdev-add',{'driver':'raw','node-name':'kokage-usb','file':{'driver':'file','filename':str(usb)}})
                            qmp.call('device_add',{'driver':'usb-storage','bus':'kokage-xhci.0','drive':'kokage-usb','id':'kokage-usb-device'})
                            if 'KOKAGE_PLASMA_SESSION' not in text and 'KOKAGE_KWIN_LXQT_SESSION' not in text:
                                qmp.launch('timeout 240 python3 /run/kokage-ci/essentials-check.py',output/f'launch-functions-{prefix}.png',scene_scale,scene_light)
                            # Preserve the old 60s host/guest margin, accounting
                            # for the Plasma profile's explicit 30s cost sampling.
                            seen=set();deadline=time.monotonic()+(330 if any(marker in text for marker in ('KOKAGE_PLASMA_SESSION','KOKAGE_KWIN_LXQT_SESSION')) else 300)
                            while time.monotonic()<deadline:
                                observed=log.read_text(errors='replace')
                                for name in re.findall(r'KOKAGE_FUNCTION_SCENE ([a-z0-9-]+)',observed):
                                    if name not in seen and name!='finished':
                                        qmp.screenshot(output/f'function-{name}-{prefix}.png');seen.add(name)
                                if re.search(r'KOKAGE_FUNCTION_RESULT [A-Za-z0-9+/=]+\r?\n', observed):
                                    try:
                                        functional=json.loads(evidence(observed,'KOKAGE_FUNCTION_RESULT'))
                                    except (ValueError, RuntimeError) as error:
                                        functional={'status':'FAIL','reason':f'invalid complete collector frame: {error}'}
                                    passed=passed and functional.get('status')=='PASS'
                                    break
                                time.sleep(.25)
                            else:
                                functional={'status':'FAIL','reason':'functional suite did not complete'}
                                passed=False
                        if 'KOKAGE_KWIN_LXQT_SESSION' in text:
                            key_probe(qmp, log, output, prefix)
                        if 'KOKAGE_PLASMA_SESSION' in text:
                            # Fourth pinned task is Control Center in the tested
                            # default layout. Use the standard task activation key.
                            qmp.chord('meta_l','4')
                        else:qmp.launch("lxqt-config",output/f'search-settings-{prefix}.png',scene_scale,scene_light)
                        deadline=time.monotonic()+20  # first launch at 2x can exceed 10 s (2026-12-08)
                        while time.monotonic()<deadline and 'KOKAGE_SETTINGS_READY' not in log.read_text(errors='replace'):
                            time.sleep(.25)
                        settings_passed='KOKAGE_SETTINGS_READY' in log.read_text(errors='replace')
                        if not settings_passed and 'KOKAGE_SCENE_DEBUG' in text:
                            qmp.screenshot(output / f"runner-before-keypad-{prefix}.png")
                            qmp.key('kp_enter')
                            time.sleep(3)
                            settings_passed='KOKAGE_SETTINGS_READY' in log.read_text(errors='replace')
                            activation='keypad-enter-diagnostic'
                            if not settings_passed:
                                qmp.key('esc')
                                qmp.launch('sh -c lxqt-config',output/f'search-shell-{prefix}.png',scene_scale,scene_light)
                                deadline=time.monotonic()+10
                                while time.monotonic()<deadline and 'KOKAGE_SETTINGS_READY' not in log.read_text(errors='replace'):
                                    time.sleep(.25)
                                settings_passed='KOKAGE_SETTINGS_READY' in log.read_text(errors='replace')
                                activation='shell-command-diagnostic'
                        qmp.screenshot(output / f"settings-{prefix}.png")
                        leave_before = log.read_text(errors='replace').count('KOKAGE_PROC_UP lxqt-leave')
                        qmp.chord("alt", "f4")
                        time.sleep(1.5)
                        # Alt+F4 with no active window is "leave" (kokage-close); do not let that
                        # dialog swallow the next runner launch.
                        if log.read_text(errors='replace').count('KOKAGE_PROC_UP lxqt-leave') > leave_before:
                            qmp.key("esc")
                            time.sleep(1)
                        if mode == "live" and 'KOKAGE_KWIN_LXQT_SESSION' in text:
                            # Evidence only: the top bar clock's calendar popup.
                            try:
                                qmp.click(.5, .018)
                                time.sleep(1.5)
                                qmp.screenshot(output / f"calendar-{prefix}.png")
                                qmp.key("esc")
                                time.sleep(.3)
                            except (OSError, RuntimeError) as error:
                                print(f"calendar evidence skipped: {error}")
                        passed=passed and settings_passed
                        if mode == "installed" and "KOKAGE_LOCK_COVERAGE" in text:
                            if 'KOKAGE_PLASMA_SESSION' in text:
                                # Stock desktop shortcut, not an app-search result.
                                qmp.chord('meta_l','l')
                            else:qmp.launch("kokage-lock",output/f'search-lock-{prefix}.png',scene_scale,scene_light)
                            deadline=time.monotonic()+35
                            while time.monotonic()<deadline and 'KOKAGE_LOCKED' not in log.read_text(errors='replace'):
                                time.sleep(.5)
                            locked='KOKAGE_LOCKED' in log.read_text(errors='replace')
                            qmp.screenshot(output/f'lock-request-{prefix}.png')
                            lock_ready=locked and qmp.wait_locked_greeter(output/f'lock-{prefix}.png',scene_scale)
                            if locked and not lock_ready:
                                # Let the existing guest observer emit its failure journal.
                                # This is bounded diagnostic collection, not an OS boot delay.
                                deadline=time.monotonic()+30
                                while time.monotonic()<deadline and 'KOKAGE_CI_FAIL' not in log.read_text(errors='replace'):
                                    time.sleep(.5)
                            wrong_rejected=False
                            auto_passed=None
                            suspend_passed=None
                            if lock_ready:
                                qmp.type_text("incorrect-ci-once\n")
                                deadline=time.monotonic()+20
                                while time.monotonic()<deadline and 'KOKAGE_WRONG_PASSWORD_REJECTED' not in log.read_text(errors='replace'):
                                    time.sleep(.5)
                                wrong_rejected='KOKAGE_WRONG_PASSWORD_REJECTED' in log.read_text(errors='replace')
                                # Preserve the real rejection while it is visible.
                                if wrong_rejected:time.sleep(.5)
                                qmp.screenshot(output/f'wrong-password-{prefix}.png')
                                if wrong_rejected:
                                    # Stock Breeze LockScreenUi.qml disables its
                                    # input for 3000ms after failure, then clears
                                    # and refocuses it. Keep that security delay.
                                    plasma_lock='KOKAGE_PLASMA_SESSION' in text
                                    retry_ready=True
                                    if plasma_lock:
                                        deadline=time.monotonic()+15
                                        while time.monotonic()<deadline and 'KOKAGE_PASSWORD_RETRY_READY' not in log.read_text(errors='replace'):time.sleep(.25)
                                        retry_ready='KOKAGE_PASSWORD_RETRY_READY' in log.read_text(errors='replace')
                                        if retry_ready:qmp.chord('ctrl','a');qmp.key('backspace')
                                    else:time.sleep(2)
                                    if retry_ready:
                                        qmp.type_text("kokage-ci-only\n")
                                        deadline=time.monotonic()+30
                                        while time.monotonic()<deadline and 'KOKAGE_UNLOCKED' not in log.read_text(errors='replace'):time.sleep(.5)
                                    qmp.screenshot(output/f'authentication-result-{prefix}.png')
                            lock_passed=lock_ready and wrong_rejected and 'KOKAGE_UNLOCKED' in log.read_text(errors='replace')
                            if lock_passed:
                                auto_passed=False
                                qmp.screenshot(output/f'unlocked-{prefix}.png')
                                if not any(marker in text for marker in ('KOKAGE_PLASMA_SESSION', 'KOKAGE_KWIN_LXQT_SESSION')):
                                    qmp.launch('/bin/sh /run/kokage-ci/arm-idle.sh',output/f'auto-arm-{prefix}.png',scene_scale,scene_light)
                                deadline=time.monotonic()+25
                                while time.monotonic()<deadline and 'KOKAGE_AUTO_LOCKED' not in log.read_text(errors='replace'):time.sleep(.5)
                                if 'KOKAGE_AUTO_LOCKED' in log.read_text(errors='replace'):
                                    time.sleep(1);qmp.screenshot(output/f'auto-lock-{prefix}.png');qmp.type_text("kokage-ci-only\n")
                                    deadline=time.monotonic()+15
                                    while time.monotonic()<deadline and 'KOKAGE_AUTO_UNLOCKED' not in log.read_text(errors='replace'):time.sleep(.5)
                                    auto_passed='KOKAGE_AUTO_UNLOCKED' in log.read_text(errors='replace')
                                deadline=time.monotonic()+40
                                if auto_passed:suspend_passed=False
                                woke=False
                                while auto_passed and time.monotonic()<deadline:
                                    if qmp.call('query-status')['status']=='suspended':
                                        qmp.call('system_wakeup');woke=True
                                    current=log.read_text(errors='replace')
                                    if woke and 'KOKAGE_SUSPEND_LOCKED' in current:
                                        resume_display=qmp.wait_locked_greeter(output/f'resume-locked-{prefix}.png',scene_scale,wake=True)
                                        if resume_display:qmp.type_text("kokage-ci-only\n")
                                        break
                                    if 'KOKAGE_SUSPEND_UNSUPPORTED' in current:break
                                    time.sleep(.5)
                                deadline=time.monotonic()+20
                                while woke and time.monotonic()<deadline and 'KOKAGE_SUSPEND_UNLOCKED' not in log.read_text(errors='replace'):time.sleep(.5)
                                if auto_passed:suspend_passed=woke and 'KOKAGE_SUSPEND_UNLOCKED' in log.read_text(errors='replace')
                                if suspend_passed:qmp.screenshot(output/f'resume-unlocked-{prefix}.png')
                            passed=passed and lock_passed and auto_passed and suspend_passed
                            if suspend_passed and 'functional' in locals() and functional.get('checks'):
                                # The disposable guest's signed update/install/remove is still
                                # independent of login and PAM; keep the VM alive for its result.
                                deadline = time.monotonic() + 140
                                while time.monotonic() < deadline and process.poll() is None:
                                    current = log.read_text(errors='replace')
                                    if 'KOKAGE_APT_RESULT ' in current or 'KOKAGE_CI_FAIL' in current:
                                        break
                                    time.sleep(.5)
                            if lock_passed and 'KOKAGE_SHUTDOWN_COVERAGE' in text:
                                deadline=time.monotonic()+30
                                requested=None
                                frame=0
                                while time.monotonic()<deadline and process.poll() is None:
                                    if requested is None and 'KOKAGE_POWEROFF_REQUESTED' in log.read_text(errors='replace'):
                                        requested=time.monotonic()
                                    if requested is not None:
                                        try:qmp.screenshot(output/f'shutdown-{prefix}-{frame:03}.png')
                                        except (OSError,RuntimeError,ValueError):break
                                        frame+=1
                                    time.sleep(.15)
                                try:process.wait(timeout=2)
                                except subprocess.TimeoutExpired:pass
                                shutdown_passed=requested is not None and process.poll()==0
                                shutdown_seconds=round(time.monotonic()-requested,2) if requested else None
                                passed=passed and shutdown_passed
                    break
                if "KOKAGE_CI_FAIL" in text or "Kernel panic" in text or process.poll() is not None:
                    break
                time.sleep(1)
        finally:
            if not passed and qmp and mode != "baseline":
                try:
                    qmp.screenshot(output / f"failure-{prefix}.png")
                except (OSError, RuntimeError, ValueError):
                    pass
            if qmp:
                qmp.close()
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    result = {"mode": mode, "firmware": firmware, "status": "PASS" if passed else "FAIL",
              "virtual_gpu": virtual_gpu,
              "acceleration": "KVM" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "TCG",
              "vcpus": 2, "memory_mib": int(common[common.index("-m")+1]), "elapsed_seconds": round(time.monotonic() - start, 1),
              "greeter_wall_seconds": greeter_seconds, "settings_scene": "PASS" if settings_passed else "FAIL" if settings_passed is False else "NOT TESTED", "lock_unlock": "PASS" if lock_passed else "FAIL" if lock_passed is False else "NOT TESTED",
              "graphical_login": "PASS" if logged_in and "KOKAGE_DESKTOP_PASS" in text else "NOT TESTED"}
    if "KOKAGE_DESKTOP_PASS" in text or "KOKAGE_BASELINE_PASS" in text:
        text = log.read_text(errors="replace")
        samples = list(csv.DictReader(io.StringIO(evidence(text, "KOKAGE_METRICS")), delimiter="\t"))
        result["samples"] = [{key: int(value) for key, value in sample.items()} for sample in samples]
        result["idle_pss_kib_mean"] = statistics.mean(int(item["pss_kib"]) for item in samples)
        result["available_kib_mean"] = statistics.mean(int(item["available_kib"]) for item in samples)
        if 'total_kib' in samples[0]:
            result['ram_used_kib_mean'] = statistics.mean(int(item['total_kib']) - int(item['available_kib']) for item in samples)
        if 'KOKAGE_CPU_MODEL' in text:
            result['cpu_model'] = evidence(text, 'KOKAGE_CPU_MODEL').strip()
        result["cpu_percent_mean"] = statistics.mean(100 * int(item["cpu_busy"]) / int(item["cpu_total"]) for item in samples)
        result["system_services"] = int(samples[-1]["system_services"])
        result["user_services"] = int(samples[-1]["user_services"])
        result["pss_processes_tsv"] = evidence(text, "KOKAGE_PSS")
        result["root_used_bytes"] = int(re.search(r"KOKAGE_DISK (\d+)", text)[1])
        if "KOKAGE_EXTENDED" in text:
            result["extended"] = json.loads(evidence(text, "KOKAGE_EXTENDED"))
        if mode != "baseline":
            result["input"] = json.loads(evidence(text, "KOKAGE_INPUT_RESULT"))
            result["network_audio"] = "PASS" if "KOKAGE_NETWORK_AUDIO_PASS" in text else "FAIL"
    result['disk_boot']='PASS' if 'KOKAGE_DISK_BOOT_PASS' in text else 'NOT TESTED'
    result['essentials_apps']=apps_results
    if 'functional' in locals():result['functional']=functional
    if 'KOKAGE_APT_RESULT ' in text:result['apt_functional']=json.loads(evidence(text,'KOKAGE_APT_RESULT'))
    result['debian_pam_policy']='PASS' if 'KOKAGE_DEBIAN_PAM_PASS' in text else 'NOT TESTED'
    result['wrong_password_rejection']='PASS' if 'KOKAGE_WRONG_PASSWORD_REJECTED' in text else 'NOT TESTED'
    result['automatic_lock']='PASS' if auto_passed else 'FAIL' if auto_passed is False else 'NOT TESTED'
    result['suspend_resume_lock']='PASS' if suspend_passed else 'FAIL' if suspend_passed is False else 'NOT TESTED'
    result['vm_wakeup']='PASS' if woke else 'FAIL' if woke is False else 'NOT TESTED'
    result['kernel_resume']='PASS' if 'KOKAGE_KERNEL_RESUMED' in text else 'NOT TESTED'
    result['resume_display']='PASS' if resume_display else 'FAIL' if resume_display is False else 'NOT TESTED'
    cost=re.search(r'KOKAGE_LOCKER_COST pss_kib=(\d+) binary_bytes=(\d+)',text)
    if cost:result['locker_cost']={'locked_pss_kib':int(cost[1]),'binary_bytes':int(cost[2])}
    result['runner_activation']=activation
    result['shutdown']='PASS' if shutdown_passed else 'FAIL' if shutdown_passed is False else 'NOT TESTED'
    result['shutdown_request_to_exit_seconds']=shutdown_seconds
    result['diagnostic_only']='KOKAGE_SCENE_DEBUG' in text
    frame=output/f'desktop-{prefix}.png'
    if frame.exists():
        from PIL import Image
        with Image.open(frame) as observed:result['display_pixels']=list(observed.size)
    (output / f"result-{prefix}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return passed, result["elapsed_seconds"]
