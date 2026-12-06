"""CI-only same-runner installed graphical stack comparison; no ISO builds."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import time
from vm_checks import QMP, evidence


def run(command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def contents(path):
    return path.read_text(errors='replace') if path.exists() else ''


def complete(log, marker):
    return re.search(re.escape(marker)+r' [A-Za-z0-9+/=]+\r?\n', log) is not None


def boot(common, work, output, preparation):
    label='prepare' if preparation else 'desktop'
    log=output/(label+'.log')
    socket=work/'qmp.sock'
    socket.unlink(missing_ok=True)
    start=time.monotonic()
    logged=False
    typed=False
    gtk=False
    seen=set()
    qmp=None
    outcome={'status':'FAIL'}
    with (output/(label+'-qemu.log')).open('w') as errors:
        process=subprocess.Popen(common+['-serial','file:'+str(log),'-qmp',f'unix:{socket},server=on,wait=off'],stdout=errors,stderr=subprocess.STDOUT)
        try:
            while time.monotonic()-start < (900 if preparation else 600):
                text=contents(log)
                if qmp is None and socket.exists():
                    qmp=QMP(socket)
                if preparation:
                    if time.monotonic()-start>90 and 'KOKAGE_STACK_PREPARE_STARTED' not in text:
                        outcome={'status':'FAIL','reason':'installed fixture did not enter preparation; original setup output and final.png retained'}
                        break
                    if 'KOKAGE_STACK_PREPARED\n' in text:
                        # Wait for actual orderly poweroff before the next cold boot.
                        process.wait(timeout=60)
                        outcome={'status':'PASS','seconds':round(time.monotonic()-start,2)}
                        break
                else:
                    if qmp and not logged and 'KOKAGE_GREETER_READY\n' in text:
                        time.sleep(3)
                        qmp.screenshot(output/'login.png')
                        qmp.type_text('tester\n')
                        time.sleep(1)
                        qmp.type_text('kokage-ci-only\n')
                        logged=True
                    if qmp and not typed and 'KOKAGE_INPUT_READY\n' in text:
                        qmp.type_text('gksrmf ')
                        time.sleep(1)
                        qmp.screenshot(output/'korean-input.png')
                        qmp.key('ret')
                        typed=True
                    if qmp and not gtk and 'KOKAGE_GTK_READY\n' in text:
                        qmp.screenshot(output/'gtk.png');gtk=True
                    if qmp:
                        for scene in re.findall(r'KOKAGE_STACK_SCENE ([a-z-]+)\r?\n',text):
                            if scene not in seen:
                                qmp.screenshot(output/(scene+'.png'));seen.add(scene)
                    if complete(text,'KOKAGE_STACK_RESULT'):
                        outcome=json.loads(evidence(text,'KOKAGE_STACK_RESULT'))
                        outcome.update(graphical_login='PASS' if logged else 'FAIL',
                                       input=json.loads(evidence(text,'KOKAGE_INPUT_RESULT')),
                                       network_audio='PASS' if 'KOKAGE_NETWORK_AUDIO_PASS' in text else 'FAIL',
                                       seconds=round(time.monotonic()-start,2),
                                       metrics=list(csv.DictReader(io.StringIO(evidence(text,'KOKAGE_METRICS')),delimiter='\t')),
                                       extended=json.loads(evidence(text,'KOKAGE_EXTENDED')),
                                       installed_used_bytes=int(re.search(r'KOKAGE_DISK ([0-9]+)',text)[1]))
                        break
                if 'KOKAGE_STACK_FAILED\n' in text or process.poll() is not None:
                    outcome['reason']='guest exited or explicitly failed; see original serial log'
                    break
                time.sleep(.25)
            else:
                outcome['reason']='bounded comparison did not complete; not an authentication result'
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
            outcome={'status':'FAIL','reason':str(error)}
        finally:
            if qmp:
                if process.poll() is None:
                    try:qmp.screenshot(output/'final.png')
                    except (OSError,RuntimeError):pass
                qmp.close()
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait()
    return outcome


def packages(text, marker):
    return {r[0]:{'version':r[1],'installed_kib':int(r[2])}
            for line in evidence(text,marker).splitlines()
            if len(r:=line.split('\t'))==3 and r[2].isdigit()}


def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disk',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    backing=args.disk.resolve()
    assert backing.name=='prepared-bios.qcow2' and backing.is_file()
    args.output.mkdir(parents=True,exist_ok=True)
    output=args.output.resolve()
    assert output != backing.parent
    accelerator='kvm' if os.access('/dev/kvm',os.R_OK|os.W_OK) else 'tcg,thread=multi'
    summary={'conditions':{'ram_mib':4096,'vcpu':2,'gpu':'standard VGA software-rendered guest; not real Radeon energy',
                           'resolution':'1280x800','scale':1,'firmware':'BIOS','acceleration':accelerator,
                           'baseline_iso_commit':'e6fb37c4c3931594c8c7e60943cc0ca57ef198ce',
                           'method':'one installation, read-only backing, fresh overlay and cold measurement boot per stack',
                           'limits':'old LXQt packages remain in experimental Plasma disk, not a final ISO dependency estimate; authentication/suspend NOT TESTED'},
             'profiles':{}}
    for profile in ('baseline','picom','kwin','plasma'):
        result_dir=output/profile;result_dir.mkdir()
        work=Path(os.environ['RUNNER_TEMP'])/('kokage-stack-'+profile);work.mkdir()
        disk=work/'candidate.qcow2'
        run(['qemu-img','create','-f','qcow2','-F','qcow2','-b',str(backing),str(disk)])
        (work/'profile').write_text(profile+'\n')
        config_cd=work/'config.iso'
        run(['xorriso','-as','mkisofs','-V','KOKAGECFG','-o',str(config_cd),str(work/'profile')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        common=['qemu-system-x86_64','-accel',accelerator,'-m','4096','-smp','2','-display','none','-monitor','none','-no-reboot',
                '-vga','std','-global','VGA.xres=1280','-global','VGA.yres=800','-nic','user,model=virtio-net-pci','-drive',f'file={disk},format=qcow2,if=virtio',
                '-cdrom',str(config_cd),'-boot','c','-audiodev','none,id=audio0','-device','intel-hda','-device','hda-duplex,audiodev=audio0']
        if accelerator=='kvm':common+=['-cpu','host']
        prepared=boot(common,work,result_dir,True)
        row={'preparation':prepared}
        if prepared['status']=='PASS':
            text=contents(result_dir/'prepare.log')
            before=packages(text,'KOKAGE_PACKAGES_BEFORE')
            after=packages(text,'KOKAGE_PACKAGES_AFTER')
            added={p:v for p,v in after.items() if p not in before}
            row.update(added_packages=added,added_installed_kib=sum(v['installed_kib'] for v in added.values()),
                       changed_packages={p:v for p,v in after.items() if p in before and v['version']!=before[p]['version']})
            row['desktop']=boot(common,work,result_dir,False)
            metrics=row['desktop'].get('metrics',[])
            if metrics:
                row['idle']={'used_mib':statistics.mean((int(m['total_kib'])-int(m['available_kib']))/1024 for m in metrics),
                             'pss_mib':statistics.mean(int(m['pss_kib'])/1024 for m in metrics),
                             'cpu_percent':statistics.mean(100*int(m['cpu_busy'])/max(1,int(m['cpu_total'])) for m in metrics)}
        summary['profiles'][profile]=row
        (output/'comparison.json').write_text(json.dumps(summary,indent=2))
        print(json.dumps({'profile':profile,'preparation':prepared['status'],'desktop':row.get('desktop',{}).get('status'),'idle':row.get('idle')}),flush=True)
        # A broken baseline collector must not consume three more candidate runs.
        if profile=='baseline' and (prepared['status']!='PASS' or row.get('desktop',{}).get('status')!='PASS'):
            break
    raise SystemExit(0 if len(summary['profiles'])==4 and all(r.get('desktop',{}).get('status')=='PASS' for r in summary['profiles'].values()) else 1)


if __name__=='__main__':
    main()
