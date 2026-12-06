"""CI-only fixture for testing an administrator-selected Light/Dark greeter."""
from pathlib import Path
import subprocess

bundle = Path('/opt/kokage-ci')
selection = bundle / 'ui-theme'
if selection.exists():
    assert (bundle / 'gtk-probe').is_file()
    variant = selection.read_text().strip()
    assert variant in ('light', 'dark')
    scale=int((bundle/'ui-scale').read_text().strip()) if (bundle/'ui-scale').exists() else 1
    assert scale in (1,2)
    environment=Path('/etc/environment')
    lines=environment.read_text().splitlines() if environment.exists() else []
    lines=[line for line in lines if not line.startswith(('QT_SCALE_FACTOR=','GDK_SCALE='))]
    if Path('/usr/share/kokage/plasma-session').exists():
        # CI-only upstream state messages (never password values). The next
        # PAM prompt follows Breeze's real failure/grace/restart sequence.
        lines=[line for line in lines if not line.startswith('QT_LOGGING_RULES=')]
        lines.append('QT_LOGGING_RULES=kscreenlocker_greet.debug=true')
    environment.write_text('\n'.join(lines+[f'QT_SCALE_FACTOR={scale}',f'GDK_SCALE={scale}'])+'\n')
    subprocess.run(['runuser','-u','tester','--','env','HOME=/home/tester','DISPLAY=',
                    '/usr/bin/kokage-azure',variant,'--scale',str(scale)],check=True)
    if scale==2:
        (bundle/'xrandr').chmod(0o755)
        seat=Path('/etc/lightdm/lightdm.conf.d/90-kokage-ci.conf')
        seat.write_text(seat.read_text()+'display-setup-script=/bin/sh /opt/kokage-ci/greeter-display.sh\n')
    Path('/etc/lightdm/lightdm-gtk-greeter.conf').write_text(
        '[greeter]\n'
        f'theme-name=Kokage-Azure-{variant.title()}\n'
        f'background=/usr/share/backgrounds/kokage-azure/azure-{variant}.png\n'
        'icon-theme-name=Kokage-Azure\n'
        'default-user-image=/usr/share/kokage/azure/avatar-placeholder.svg\n'
        'position=50%,center 50%,center\n'
        'indicators=~session;~a11y;~spacer;~clock;~power\n', encoding='utf-8')
