"""One hosted VM observation; stage outcomes remain separate. No retry or policy workaround."""
import base64
import hashlib
import json
import pathlib
import re
import subprocess
import tarfile
import time
from PIL import Image
from vm_checks import QMP

class DiagnosticQMP(QMP):
    def __init__(self,path):self.events=[];super().__init__(path)
    def call(self,command,arguments=None):
        data={'execute':command}
        if arguments is not None:data['arguments']=arguments
        self.stream.write(json.dumps(data).encode()+b'\n');self.stream.flush()
        while True:
            reply=json.loads(self.stream.readline())
            if 'event' in reply:self.events.append({'host_monotonic':time.monotonic(),**reply})
            if 'error' in reply:raise RuntimeError(reply['error'])
            if 'return' in reply:return reply['return']

def frame(qmp,path,device=None):
    args={'filename':str(path.with_suffix('.ppm'))}
    if device:args.update(device=device,head=0)
    record={'host_monotonic':time.monotonic(),'device':device or 'default-primary','head':0}
    try:
        qmp.call('screendump',args)
        with Image.open(args['filename']) as source:
            rgb=source.convert('RGB');rgb.save(path)
            data=rgb.tobytes();digest=hashlib.sha256(data).hexdigest()
            # Exact raw-pixel identity of the preserved QEMU placeholder, not a brand.
            known=json.loads(pathlib.Path('scripts/lock-placeholder-hashes.json').read_text())
            record.update(size=list(rgb.size),pixel_sha256=digest,
              known_inactive_placeholder=digest in known['pixel_sha256'],
              nonblack_bbox=rgb.getbbox(),file=path.name)
        pathlib.Path(args['filename']).unlink()
    except (OSError,RuntimeError,ValueError) as e:record['error']=str(e)
    return record

def diagnostic_boot(common,work,output,firmware):
    serial=output/'diagnostic-serial.log';transfer=output/'guest-diagnostic.tar.gz'
    sock=work/'diagnostic-qmp.sock';start=time.monotonic();qmp=None
    record={'profile':'UEFI Light2x','firmware':firmware,'disk_boot':'NOT TESTED','graphical_login':'NOT TESTED',
      'lock_presentation':'NOT TESTED','authentication':'NOT TESTED','diagnostic_complete':False,
      'security_assurance':'NOT FULLY TESTED: no negative-credential coverage',
      'instrumentation':'read-only guest/X/QMP probes plus a second CI-only ISA UART; no policy changes',
      'one_lock_request':True,'frames':[]}
    command=common+['-vga','virtio','-audiodev','none,id=audio0','-device','intel-hda','-device','hda-duplex,audiodev=audio0',
      '-serial',f'file:{serial}','-serial',f'file:{transfer}','-qmp',f'unix:{sock},server=on,wait=off','-boot','c']
    process=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=(output/'diagnostic-qemu.log').open('w'))
    initial_typed=False;auth_typed=False;lock_time=None;sample=-1;device=None
    try:
        while time.monotonic()-start<900 and process.poll() is None:
            text=serial.read_text(errors='replace') if serial.exists() else ''
            if qmp is None and sock.exists():
                qmp=DiagnosticQMP(sock)
                topology={}
                for parent in ('/machine/peripheral','/machine/peripheral-anon'):
                    try:
                        entries=qmp.call('qom-list',{'path':parent});topology[parent]=entries
                        for entry in entries:
                            if entry.get('type') in ('child<virtio-vga>','child<virtio-gpu-pci>'):
                                device=parent+'/'+entry['name']
                    except RuntimeError as e:topology[parent]={'error':str(e)}
                record['display_device']=device
                # Keep display-related qtree facts; do not dump unrelated NIC addresses.
                tree=qmp.call('human-monitor-command',{'command-line':'info qtree'})
                record['display_properties']=[line.strip() for line in tree.splitlines() if re.search(r'virtio.*(?:vga|gpu)|max_outputs|xres =|yres =',line)]
            if 'KOKAGE_DIAG_DISK_BOOT' in text:record['disk_boot']='PASS'
            if qmp and not initial_typed and 'KOKAGE_DIAG_INITIAL_GREETER_READY' in text:
                visible=frame(qmp,output/'initial-login.png');record['frames'].append(visible)
                if not visible.get('error') and not visible.get('known_inactive_placeholder') and visible.get('nonblack_bbox'):
                    qmp.type_text('tester\n');time.sleep(.5);qmp.type_text('kokage-ci-only\n');initial_typed=True
            if 'KOKAGE_DIAG_LOGIN_PASS' in text:record['graphical_login']='PASS'
            if qmp and 'KOKAGE_DIAG_LOCK_REQUESTED' in text:
                if lock_time is None:lock_time=time.monotonic()
                index=int((time.monotonic()-lock_time)/2)
                if index!=sample and index<=30:
                    sample=index
                    record['frames'].append(frame(qmp,output/f'qmp-default-{index:02}.png'))
                    if device and index in (1,4,8,14):record['frames'].append(frame(qmp,output/f'qmp-explicit-{index:02}.png',device))
                    record.setdefault('vm_states',[]).append({'host_monotonic':time.monotonic(),'state':qmp.call('query-status')})
                if not auth_typed and 'KOKAGE_DIAG_LOCK_GREETER_READY' in text:
                    observed=frame(qmp,output/'before-lock-auth.png');record['frames'].append(observed)
                    if not observed.get('error') and not observed.get('known_inactive_placeholder') and observed.get('nonblack_bbox'):
                        record['lock_presentation']='PASS_OBSERVED'
                        record['authentication_input']='one correct CI password to preselected locked user; no retry or forced activation'
                        qmp.chord('ctrl','a');qmp.type_text('kokage-ci-only\n');auth_typed=True
            if 'KOKAGE_DIAG_USER_REACTIVATED' in text and auth_typed:
                record['authentication']='PASS_OBSERVED'
                record['frames'].append(frame(qmp,output/'after-lock-auth.png'))
            if 'KOKAGE_DIAG_DONE' in text:
                match=re.search(r'KOKAGE_DIAG_BUNDLE (\d+) ([0-9a-f]{64})',text)
                if match and transfer.exists():
                    data=transfer.read_bytes()
                    assert len(data)==int(match[1]) and hashlib.sha256(data).hexdigest()==match[2], 'UART transfer integrity'
                    guest=output/'guest';guest.mkdir(exist_ok=True)
                    with tarfile.open(transfer,'r:gz') as archive:
                        for entry in archive.getmembers():
                            p=pathlib.PurePosixPath(entry.name)
                            assert not p.is_absolute() and '..' not in p.parts
                            if entry.isfile():
                                dest=guest/entry.name;dest.parent.mkdir(parents=True,exist_ok=True)
                                dest.write_bytes(archive.extractfile(entry).read())
                    record['guest_summary']=json.loads((guest/'summary.json').read_text())
                    record['diagnostic_complete']=True
                break
            if 'KOKAGE_DIAG_EXPORT_ERROR' in text:break
            time.sleep(.2)
    except Exception as e:record['error']=str(e)
    finally:
        if qmp:
            record['qmp_events']=qmp.events;qmp.close()
        record['host_teardown']='terminate after evidence collection; not an OS crash observation'
        if process.poll() is None:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    if record['graphical_login']=='PASS' and record['lock_presentation']=='NOT TESTED':record['lock_presentation']='FAIL'
    if auth_typed and record['authentication']!='PASS_OBSERVED':record['authentication']='FAIL'
    record['elapsed_seconds']=round(time.monotonic()-start,2)
    (output/'diagnostic-result.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k not in ('frames','qmp_events','guest_summary')}),flush=True)
    return record
