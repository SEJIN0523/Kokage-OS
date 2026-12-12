"""One-shot visual configuration; all authentication remains in upstream i3lock/PAM."""
import json
import os
from pathlib import Path

def preferences(home):
    try:
        value = json.loads((home / '.config/kokage/azure.json').read_bytes())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def arguments(home=Path.home(), share=Path('/usr/share/kokage/azure'), color=True):
    stock = ['/usr/bin/i3lock', '--nofork', '--show-failed-attempts']
    if not color:
        return stock
    chosen = preferences(home)
    variant = chosen.get('variant', 'light')
    if variant not in ('light', 'dark'):
        variant = 'light'
    family = chosen.get('theme', 'azure')
    try:
        return themed_arguments(share, variant, family if isinstance(family, str) else 'azure')
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        # Presentation data must never prevent the normal PAM locker starting.
        import sys
        print('Kokage theme unavailable; using the Debian PAM locker.', file=sys.stderr)
        return stock


def themed_arguments(share, variant, family='azure'):
    tokens=json.loads((share.parent/'design/kokage-tokens.json').read_bytes())
    p=tokens['themes']['azure'][variant]
    image=share/f'lock-{variant}.png'
    # Theme families: colours and picture only; i3lock and PAM are unchanged.
    try:
        themes=json.loads((share.parent/'design/kokage-themes.json').read_bytes())
        entry=next(f for f in themes['families'] if f['id']==family)
        p=entry['variants'][variant]['colors']
        if (share/f'lock-{family}-{variant}.png').is_file():
            image=share/f'lock-{family}-{variant}.png'
    except (OSError, ValueError, KeyError, StopIteration):
        pass
    font=tokens['type']['ui']['family']
    base=['--nofork','--color='+p['window'].lstrip('#'),'--image='+str(image)]
    rgba=lambda key:p[key].lstrip('#')+'ff'
    return ['/usr/libexec/kokage/i3lock-color',*base,'--fill','--clock','--force-clock',
        '--refresh-rate=1','--time-str=%H:%M','--date-str=%-m월 %-d일 %A',
        '--time-font='+font,'--date-font='+font,
        '--verif-font='+font,'--wrong-font='+font,
        '--greeter-font='+font,'--layout-font='+font,
        '--time-size='+str(max(64,tokens['type']['roles']['clock']['px'])),'--date-size=17','--verif-size=15','--wrong-size=14',
        # Visual only: the ring stays visible like the design; the keyboard
        # layout moves to the bottom edge. PAM and input handling are unchanged.
        '--greeter-size=14','--keylayout=1','--layout-size=12','--layout-pos=x+w/2:y+h-36',
        '--indicator','--radius=38','--ring-width=2',
        '--ind-pos=x+w/2:y+h/2+41','--time-pos=x+w/2:y+h/2-104',
        '--date-pos=x+w/2:y+h/2-59','--greeter-pos=x+w/2:y+h/2+116',
        '--greeter-text=암호를 입력하여 잠금 해제','--verif-text=인증 중',
        '--wrong-text=인증 실패','--noinput-text=암호 입력',
        '--time-color='+rgba('text'),'--date-color='+rgba('textSub'),
        '--greeter-color='+rgba('textSub'),'--layout-color='+rgba('textSub'),
        '--modif-color='+rgba('warning'),'--verif-color='+rgba('text'),'--wrong-color='+rgba('text'),
        '--inside-color='+rgba('surface'),'--ring-color='+rgba('accentDeco'),
        '--insidever-color='+rgba('selection'),'--ringver-color='+rgba('accent'),
        '--insidewrong-color='+rgba('surface'),'--ringwrong-color='+rgba('danger'),
        '--keyhl-color='+rgba('accent'),'--bshl-color='+rgba('textSub'),'--line-color=00000000',
        '--separator-color=00000000']

if __name__=='__main__':
    args=arguments(color=Path('/usr/libexec/kokage/i3lock-color').is_file())
    # Python normally marks inherited fds non-inheritable; explicitly retain the
    # xss-lock readiness descriptor across our final exec, without reading it.
    if 'XSS_SLEEP_LOCK_FD' in os.environ:
        os.set_inheritable(int(os.environ['XSS_SLEEP_LOCK_FD']),True)
    os.execv(args[0],args)
