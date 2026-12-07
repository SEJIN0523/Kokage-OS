"""Separate functional gates, resource goals and human design acceptance."""
import argparse
import json
from pathlib import Path
import statistics
from PIL import Image

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('directory',type=Path)
parser.add_argument('--require-auth',action='store_true',help='Require the additional Light 2x installed authentication profile')
parser.add_argument('--official-design','--design-v1',dest='design_v1',action='store_true',help='Use the official design palette for the candidate')
args=parser.parse_args()
root=args.directory
rows=[]
errors=[]
resource=[]

def compact(d):
    e=d.get('extended',{})
    wake=e.get('wakeups',{})
    samples=[s['idle_exit_events_per_second'] for s in wake.get('samples',[]) if s.get('idle_exit_events_per_second') is not None]
    return {'ram_mib':d['ram_used_kib_mean']/1024 if 'ram_used_kib_mean' in d else None,
            'pss_mib':d['idle_pss_kib_mean']/1024 if 'idle_pss_kib_mean' in d else None,
            'cpu_percent':d.get('cpu_percent_mean'),
            'services':[d.get('system_services'),d.get('user_services')],
            'session_ready_s':e.get('session_ready_uptime'),
            'apps':e.get('apps'), 'root_used_bytes':d.get('root_used_bytes'),
            'guest_idle_exit_per_s': statistics.mean(samples) if samples else None,
            'idle_trace_status':wake.get('trace_status'),
            'systemd_boot':e.get('boot'), 'cpu_model':d.get('cpu_model'),
            'login':d.get('graphical_login'), 'lock_unlock':d.get('lock_unlock'),'settings_scene':d.get('settings_scene'),
            'functional':d.get('status'), 'panel_geometry':e.get('panel_geometry'),
            'shutdown':d.get('shutdown'), 'shutdown_request_to_exit_s':d.get('shutdown_request_to_exit_seconds')}

for folder in sorted(root.glob('phase5-visual-*')):
    theme,scale=folder.name.split('-')[2:4]
    pair={}
    for profile in ('baseline','candidate'):
        paths=list((folder/profile).rglob('result-*.json'))
        if len(paths)!=1:
            errors.append(f'{folder.name}/{profile}: missing unique result');continue
        path=paths[0]
        d=json.loads(path.read_text())
        pair[profile]=compact(d)
        inp=d.get('input',{})
        gtk=d.get('extended',{}).get('gtk',{})
        expected='#0b1020' if theme=='dark' else '#f3f7fc'
        if profile=='candidate' and args.design_v1:
            tokens=json.loads((Path(__file__).resolve().parents[1]/'design/tokens/kokage-tokens.json').read_bytes())
            colors=tokens['themes']['azure'][theme]
            expected=colors['window'].lower()
        valid=(d.get('settings_scene')=='PASS' and d['status']=='PASS' and d.get('network_audio')=='PASS' and
               inp.get('input_matches') and inp.get('font_korean') and
               inp.get('logo_rendered') and inp.get('svg_supported') and gtk.get('logo_rendered') and
               inp.get('scale')==int(scale) and gtk.get('scale')==int(scale) and
               inp.get('window_color')==expected and gtk.get('theme')=='Kokage-Azure-'+theme.title())
        if profile=='candidate':
            valid=valid and inp.get('qt_style','').lower()=='kokage'
            valid=valid and 'plymouthd\t' not in d.get('pss_processes_tsv','')
            geometry=d.get('extended',{}).get('panel_geometry',{})
            panels=geometry.get('panels',[])
            screen_width,screen_height=(1280,800) if scale=='1' else (1920,1200)
            bottoms=[item for item in panels if item['y']>screen_height/2]
            valid=valid and geometry.get('status')=='OBSERVED' and len(panels)==2 and len(bottoms)==1
            if bottoms:
                dock=bottoms[0]
                valid=valid and dock['width']>=196*int(scale) and abs(dock['x']+dock['width']/2-screen_width/2)<=2*int(scale)
            # A popup must not cover the central status-bar strip at either scale.
            # This catches the observed 2x top-edge clipping from the raw screenshot.
            menu=next(path.parent.glob('menu-*.png'),None)
            if menu:
                factor=int(scale)
                with Image.open(menu).convert('RGB') as im:
                    strip=im.crop((screen_width//2-50*factor,4*factor,screen_width//2+50*factor,28*factor))
                    surface=bytes.fromhex(colors['bar'][1:]) if args.design_v1 else ((17,25,42) if theme=='dark' else (255,255,255))
                    pixels=list(strip.getdata())
                    clear=sum(max(abs(a-b) for a,b in zip(pixel,surface))<=3 for pixel in pixels)/len(pixels)
                    valid=valid and clear>=.98
        if not valid: errors.append(f'{folder.name}/{profile}: functional or toolkit gate')
        sizes=set()
        for scene in ('desktop','menu','files','settings','gtk'):
            images=list(path.parent.glob(f'{scene}-*.png'))
            if not images: errors.append(f'{folder.name}/{profile}: missing {scene}')
            for image in images:
                with Image.open(image) as im:sizes.add(im.size)
        expected_size=(1280,800) if scale=='1' else (1920,1200)
        if sizes!={expected_size}: errors.append(f'{folder.name}/{profile}: dimensions {sizes}')
    if len(pair)==2:
        b,c=pair['baseline'],pair['candidate']
        if any(item[key] is None for item in (b,c) for key in ('ram_mib','pss_mib')):
            errors.append(f'{folder.name}: resource samples unavailable, not zero')
            continue
        if b['cpu_model']!=c['cpu_model']:errors.append(f'{folder.name}: CPU differs')
        delta=c['ram_mib']-b['ram_mib']
        budget={'idle_ram_500_mib':'PASS' if c['ram_mib']<=500 else 'FAIL',
                'design_delta_30_mib':'PASS' if delta<=30 else 'FAIL'}
        rows.append({'theme':theme,'scale':int(scale),**pair,'ram_delta_mib':delta,
                     'pss_delta_mib':c['pss_mib']-b['pss_mib'],'budget':budget})
        if 'FAIL' in budget.values():resource.append(f'{theme}/{scale}: {budget}')
if len(rows)!=4:errors.append('Need 4 matched Light/Dark 1x/2x pairs')

installed=[]
for folder in sorted(root.glob('phase5-regression-*')):
    for path in sorted(folder.rglob('result-*.json')):
        d=json.loads(path.read_text());r=compact(d)
        installed.append({'mode':d['mode'],'firmware':d['firmware'],**r})
        if d['status']!='PASS' or d.get('network_audio')!='PASS':errors.append(str(path)+': regression')
        if d['mode']=='installed' and (d.get('graphical_login')!='PASS' or d.get('lock_unlock')!='PASS'):
            errors.append(str(path)+': authentication round trip')
        if d['mode']=='installed' and d['firmware']=='uefi' and d.get('shutdown')!='PASS':
            errors.append(str(path)+': real shutdown')
if len(installed)!=4:errors.append('Need BIOS/UEFI Live and installed results')

authentication=[]
for path in root.glob('phase5-auth-*/result-installed-uefi.json'):
    d=json.loads(path.read_text())
    authentication.append({'profile':'Light 2x installed UEFI',**compact(d)})
    if d.get('status')!='PASS' or d.get('graphical_login')!='PASS' or d.get('lock_unlock')!='PASS' or d.get('input',{}).get('scale')!=2:
        errors.append(str(path)+': Light HiDPI authentication')
    for scene in ('greeter-uefi','lock-installed-uefi','unlocked-installed-uefi'):
        image=path.parent/(scene+'.png')
        if not image.exists():errors.append(str(image)+': missing authentication image')
        else:
            with Image.open(image) as im:
                if im.size!=(1920,1200):errors.append(str(image)+': incorrect HiDPI dimensions')
if args.require_auth and len(authentication)!=1:errors.append('Need one Light 2x installed authentication result')

data={'functional':'FAIL' if errors else 'PASS','functional_errors':errors,
      'resource_goals':'FAIL' if resource else 'PASS','resource_issues':resource,
      'design':'NOT TESTED: supervisor acceptance pending; screenshots require human review',
      'scope':'KVM VM only; no physical energy or hardware claims; 1 boot/profile, 60s settle+3x10s idle samples',
      'visual_pairs':rows,'regression':installed,'authentication':authentication}
(root/'phase5-report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
lines=['# Phase 5 기능·자원·디자인 검토','',f"기능: {data['functional']} / 자원 목표: {data['resource_goals']} / 디자인 총괄 승인: NOT TESTED",'',
       '기존/후보를 같은 러너에서 순차 측정. 1x 1280×800, 2x 1920×1200, KVM 2 vCPU/2048MiB.',
       '한 번의 부팅/프로필이며 PSS·RAM은 물리 에너지 효율의 대리 지표가 아니다. 파일 관리자 창이 열린 유휴 상태다.', '',
       '| 테마 | 배율 | 기존 RAM | 후보 RAM | RAM 차이 MiB | 후보 PSS MiB | 후보 CPU % | 서비스 | 500MiB/30MiB 목표 |',
       '|---|---:|---:|---:|---:|---:|---:|---|---|']
for r in rows:
    b,c=r['baseline'],r['candidate']
    lines.append(f"|{r['theme']}|{r['scale']}|{b['ram_mib']:.2f}|{c['ram_mib']:.2f}|{r['ram_delta_mib']:+.2f}|{c['pss_mib']:.2f}|{c['cpu_percent']:.3f}|{c['services']}|{r['budget']}|")
lines+=['','앱 시간은 3회 관측의 EWMH 새 창 중앙값이며 전체 렌더링 완료 시간이 아니다. 세션 준비는 커널 uptime 기준 프로세스 준비 지표다.',
        'CPU idle-exit는 실제 게스트 trace에 한정한다. 실기기 절전/배터리/보안 부팅은 NOT TESTED.',
        '화면은 QMP 원본이며 로고·아이콘 비교 시트는 SVG 디자인 자료다. 기능 통과를 디자인 승인으로 바꾸지 않는다.', '', *errors,*resource]
(root/'phase5-report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
raise SystemExit(bool(errors))
