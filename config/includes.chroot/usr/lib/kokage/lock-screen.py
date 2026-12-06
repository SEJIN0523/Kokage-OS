"""One-shot visual configuration; all authentication remains in upstream i3lock/PAM."""
import json
import os
from pathlib import Path

def arguments(home=Path.home(), share=Path('/usr/share/kokage/azure'), color=True):
    try:
        variant=json.loads((home/'.config/kokage/azure.json').read_text()).get('variant','dark')
    except (OSError,ValueError):variant='dark'
    if variant not in ('light','dark'):variant='dark'
    p=json.loads((share/'palettes.json').read_text())[variant]
    base=['--nofork','--color='+p['window'].lstrip('#'),'--image='+str(share/f'lock-{variant}.png')]
    if not color:return ['/usr/bin/i3lock',*base,'--show-failed-attempts']
    rgba=lambda key:p[key].lstrip('#')+'ff'
    return ['/usr/libexec/kokage/i3lock-color',*base,'--fill','--clock','--force-clock',
        '--refresh-rate=1','--time-str=%H:%M','--date-str=%m월 %d일 %A',
        '--time-font=Pretendard Variable','--date-font=Pretendard Variable',
        '--verif-font=Pretendard Variable','--wrong-font=Pretendard Variable',
        '--greeter-font=Pretendard Variable','--layout-font=Pretendard Variable',
        '--time-size=44','--date-size=14','--verif-size=15','--wrong-size=15',
        '--greeter-size=14','--keylayout=1','--radius=32','--ring-width=2',
        '--ind-pos=x+w/2:y+h/2+60','--time-pos=x+w/2:y+h/2-100',
        '--date-pos=x+w/2:y+h/2-70','--greeter-pos=x+w/2:y+h/2+125',
        '--greeter-text=암호를 입력하여 잠금 해제','--verif-text=인증 중',
        '--wrong-text=암호를 확인해 주세요','--noinput-text=암호를 입력하세요',
        '--time-color='+rgba('text'),'--date-color='+rgba('muted'),
        '--greeter-color='+rgba('muted'),'--layout-color='+rgba('muted'),
        '--verif-color='+rgba('text'),'--wrong-color='+rgba('text'),
        '--inside-color='+rgba('surface'),'--ring-color='+rgba('border'),
        '--insidever-color='+rgba('selection'),'--ringver-color=5195e1ff',
        '--insidewrong-color='+rgba('surface'),'--ringwrong-color=cd877cff',
        '--keyhl-color=5195e1ff','--bshl-color='+rgba('muted'),'--line-color=00000000',
        '--separator-color=00000000']

if __name__=='__main__':
    args=arguments(color=Path('/usr/libexec/kokage/i3lock-color').is_file())
    try:scale=json.loads((Path.home()/'.config/kokage/azure.json').read_text()).get('scale')
    except (OSError,ValueError):scale=None
    if scale==2:
        # Upstream uses Xft.dpi, not QT_SCALE_FACTOR. XENVIRONMENT overrides
        # its X resource lookup for this exec only, without mutating xrdb.
        os.environ['XENVIRONMENT']='/usr/share/kokage/azure/locker-2x.Xresources'
    # Python normally marks inherited fds non-inheritable; explicitly retain the
    # xss-lock readiness descriptor across our final exec, without reading it.
    if 'XSS_SLEEP_LOCK_FD' in os.environ:
        os.set_inheritable(int(os.environ['XSS_SLEEP_LOCK_FD']),True)
    os.execv(args[0],args)
