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

    def type_text(self, text):
        for character in text:
            self.key({"-": "minus", " ": "spc", "\n": "ret"}.get(character, character))

    def launch(self, command, proof, scale=1, light=False):
        from PIL import Image
        self.chord("alt", "f2")
        time.sleep(.5)
        self.chord("ctrl", "a")
        self.type_text(command)
        # Wait for a rendered selected match, not just a text-entry timer.
        selected=(220,235,250) if light else (37,61,96)
        ready=False
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            self.screenshot(proof)
            with Image.open(proof).convert('RGB') as frame:
                width,_=frame.size
                crop=frame.crop((int(width/2-160*scale),int(80*scale),int(width/2+160*scale),int(130*scale)))
                count=sum(1 for pixel in crop.getdata() if max(abs(a-b) for a,b in zip(pixel,selected))<=5)
            if count>=500*scale*scale:
                ready=True
                break
            time.sleep(.2)
        if not ready:
            print('Runner match was not visibly selected',flush=True)
            return False
        # The keypad Enter activation path was observed to work in the scene diagnostic.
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

    def wait_locked_greeter(self, proof, scale):
        from PIL import Image
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            self.screenshot(proof)
            with Image.open(proof).convert('RGB') as frame:
                width,height=frame.size
                card=frame.crop((width//4,height//4,3*width//4,3*height//4))
                logo=sum(1 for pixel in card.getdata() if max(abs(a-b) for a,b in zip(pixel,(81,149,225)))<=5)
            if logo>=500*scale*scale:return True
            # A modifier before the VT/DPMS transition can be lost. Pointer activity
            # after observing the inactive display wakes it without editing fields.
            self.call('input-send-event',{'events':[
                {'type':'rel','data':{'axis':'x','value':1}},
                {'type':'rel','data':{'axis':'y','value':1}}]})
            time.sleep(.25)
        return False

    def close(self):
        self.stream.close()
        self.socket.close()


def evidence(log, marker):
    match = re.search(marker + r" ([A-Za-z0-9+/=]+)", log)
    if not match:
        raise RuntimeError(f"Missing guest evidence: {marker}")
    return base64.b64decode(match[1]).decode("utf-8")


def desktop_boot(common, work, output, firmware, mode, iso=None):
    prefix = f"{mode}-{firmware}"
    log = output / f"{prefix}.log"
    qmp_path = work / "qmp.sock"
    command = common + ["-vga", "virtio", "-audiodev", "none,id=audio0",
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
    activation = 'keypad-enter-after-visible-selection'
    shutdown_passed = None
    shutdown_seconds = None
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
                        scene_light=input_data.get('window_color')=='#f3f7fc'
                        qmp.launch("lxqt-config",output/f'search-settings-{prefix}.png',scene_scale,scene_light)
                        deadline=time.monotonic()+10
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
                        qmp.chord("alt", "f4")
                        time.sleep(.5)
                        passed=passed and settings_passed
                        if mode == "installed" and "KOKAGE_LOCK_COVERAGE" in text:
                            qmp.launch("light-locker-command -l",output/f'search-lock-{prefix}.png',scene_scale,scene_light)
                            deadline=time.monotonic()+20
                            while time.monotonic()<deadline and 'KOKAGE_LOCKED' not in log.read_text(errors='replace'):
                                time.sleep(.5)
                            locked='KOKAGE_LOCKED' in log.read_text(errors='replace')
                            lock_ready=locked and qmp.wait_locked_greeter(output/f'lock-{prefix}.png',scene_scale)
                            if locked and not lock_ready:
                                # Let the existing guest observer emit its failure journal.
                                # This is bounded diagnostic collection, not an OS boot delay.
                                deadline=time.monotonic()+30
                                while time.monotonic()<deadline and 'KOKAGE_CI_FAIL' not in log.read_text(errors='replace'):
                                    time.sleep(.5)
                            if lock_ready:
                                # The locked account is already selected; focus is the password.
                                # Typing the username here submitted it as a wrong password.
                                qmp.chord('ctrl','a')
                                qmp.type_text("kokage-ci-only\n")
                                deadline=time.monotonic()+20
                                while time.monotonic()<deadline and 'KOKAGE_UNLOCKED' not in log.read_text(errors='replace'):
                                    time.sleep(.5)
                            lock_passed=lock_ready and 'KOKAGE_UNLOCKED' in log.read_text(errors='replace')
                            if lock_passed: qmp.screenshot(output/f'unlocked-{prefix}.png')
                            passed=passed and lock_passed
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
              "acceleration": "KVM" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "TCG",
              "vcpus": 2, "memory_mib": 2048, "elapsed_seconds": round(time.monotonic() - start, 1),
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
    result['runner_activation']=activation
    result['shutdown']='PASS' if shutdown_passed else 'FAIL' if shutdown_passed is False else 'NOT TESTED'
    result['shutdown_request_to_exit_seconds']=shutdown_seconds
    result['diagnostic_only']='KOKAGE_SCENE_DEBUG' in text
    (output / f"result-{prefix}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return passed, result["elapsed_seconds"]


def lock_pair_boot(common, work, output, firmware):
    """One lock cycle using the existing QMP and Phase 3 GUI fixture."""
    from PIL import Image
    import hashlib
    log=output/'pair-serial.log'; sock=work/'pair-qmp.sock'
    result={key:'NOT TESTED' for key in ('disk_boot','graphical_login','lock_request','lock_presentation','wrong_password_rejection','unlock_authentication','original_session_return')}
    result.update(collection='FAIL',frames=[],original_session=None,password_submissions=0,wrong_password_submissions=0)
    qmp=None; start=time.monotonic(); next_frame=0; initial=False; input_typed=False; wrong=False; correct=False
    text=''; errors=[]; next_gate=0
    known=json.loads(pathlib.Path('scripts/lock-placeholder-hashes.json').read_text())['pixel_sha256']
    def capture(name):
        record={'file':name+'.png','host_elapsed':round(time.monotonic()-start,3)}
        try:
            target=output/record['file'];qmp.screenshot(target)
            with Image.open(target) as im:
                rgb=im.convert('RGB');record.update(size=list(rgb.size),pixel_sha256=hashlib.sha256(rgb.tobytes()).hexdigest(),nonblack=bool(rgb.getbbox()))
            record['inactive_placeholder']=record['pixel_sha256'] in known
            record['vm_status']=qmp.call('query-status')
        except (OSError,RuntimeError,ValueError) as exc:
            record['error']=str(exc)
        result['frames'].append(record)
        return not record.get('error') and record.get('nonblack') and not record.get('inactive_placeholder')
    command=common+['-vga','virtio','-audiodev','none,id=audio0','-device','intel-hda','-device','hda-duplex,audiodev=audio0',
        '-serial',f'file:{log}','-qmp',f'unix:{sock},server=on,wait=off','-boot','c']
    with (output/'pair-qemu.log').open('w') as stream:
        process=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT)
        try:
            while time.monotonic()-start<300 and process.poll() is None:
                if qmp is None and sock.exists():qmp=QMP(sock)
                # Camera schedule is independent of every guest marker.
                if qmp and time.monotonic()-start>=next_frame:
                    capture(f'periodic-{len(result["frames"]):03}')
                    next_frame=time.monotonic()-start+2
                text=log.read_text(errors='replace') if log.exists() else ''
                if 'KOKAGE_PAIR_BOOT' in text:result['disk_boot']='PASS'
                if qmp and not initial and 'KOKAGE_GREETER_READY' in text and time.monotonic()-start>=next_gate:
                    next_gate=time.monotonic()-start+2
                    if capture('initial-greeter'):
                        qmp.type_text('tester\n');time.sleep(1);qmp.type_text('kokage-ci-only\n');initial=True
                if qmp and not input_typed and 'KOKAGE_INPUT_READY' in text:
                    qmp.type_text('gksrmf \n');input_typed=True
                match=re.search(r'KOKAGE_PAIR_LOGIN ([a-zA-Z0-9]+)',text)
                if match and result['graphical_login']!='PASS':
                    result['graphical_login']='PASS';result['original_session']=match[1];capture('logged-in')
                if 'KOKAGE_PAIR_LOCK_REQUEST exit=0' in text:result['lock_request']='PASS'
                if qmp and not wrong and 'KOKAGE_PAIR_LOCK_GREETER' in text and time.monotonic()-start>=next_gate:
                    next_gate=time.monotonic()-start+2
                    if capture('lock-before-wrong'):
                        result['lock_presentation']='PASS_OBSERVED'
                        qmp.chord('ctrl','a');qmp.type_text('wrong-ci-once\n');wrong=True;result['wrong_password_submissions']=1
                if qmp and not correct and 'KOKAGE_PAIR_REJECTED' in text and wrong and time.monotonic()-start>=next_gate:
                    next_gate=time.monotonic()-start+2
                    result['wrong_password_rejection']='PASS'
                    if capture('wrong-password-rejected'):
                        qmp.chord('ctrl','a');qmp.type_text('kokage-ci-only\n');correct=True;result['password_submissions']=1
                if 'KOKAGE_PAIR_UNLOCKED' in text and wrong and correct:
                    result['unlock_authentication']='PASS';result['original_session_return']='PASS'
                if 'KOKAGE_PAIR_DONE' in text:
                    capture('final')
                    if result['frames'][-1].get('error'):errors.append('Final camera capture failed')
                    if result['original_session_return']=='PASS':capture('unlocked')
                    break
                time.sleep(.2)
        except Exception as exc:errors.append(type(exc).__name__+': '+str(exc))
        finally:
            if qmp:qmp.close()
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait()
    files=[]
    for name,payload in re.findall(r'KOKAGE_PAIR_FILE ([\w.-]+) ([A-Za-z0-9+/=]+)',text):
        try:
            data=base64.b64decode(payload,validate=True);(output/name).write_bytes(data);files.append(name)
        except (OSError,ValueError) as exc:errors.append('evidence decode: '+str(exc))
    done=re.search(r'KOKAGE_PAIR_DONE result=(\d+) collection=(PASS|FAIL)',text)
    if done and done[2]=='PASS' and not errors and 'final-state.log' in files and 'final-journal.log' in files:
        result['collection']='PASS'
    result.update(collection_errors=errors,guest_exit=int(done[1]) if done else None,evidence_files=files,
        elapsed_seconds=round(time.monotonic()-start,2),profile='BIOS 1280x800 1x; 2 vCPU/2048MiB',
        teardown='host terminates VM after observation; not an OS crash',security_bypass=False)
    if result['lock_request']=='PASS' and result['lock_presentation']=='NOT TESTED':result['lock_presentation']='FAIL'
    if wrong and result['wrong_password_rejection']!='PASS':result['wrong_password_rejection']='FAIL'
    if correct and result['unlock_authentication']!='PASS':result['unlock_authentication']='FAIL'
    (output/'lock-results.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
