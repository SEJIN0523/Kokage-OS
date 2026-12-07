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
    official = Path('/usr/share/kokage/design/kokage-ui-tokens.json').exists()
    if not official:
        lines += [f'QT_SCALE_FACTOR={scale}', f'GDK_SCALE={scale}']
    environment.write_text('\n'.join(lines)+'\n')
    subprocess.run(['runuser','-u','tester','--','env','HOME=/home/tester','DISPLAY=',
                    '/usr/bin/kokage-azure',variant,'--scale',str(scale)],check=True)
    if scale==2:
        (bundle/'xrandr').chmod(0o755)
        seat=Path('/etc/lightdm/lightdm.conf.d/90-kokage-ci.conf')
        seat.write_text(seat.read_text()+'display-setup-script=/bin/sh /opt/kokage-ci/greeter-display.sh\n')
    if official:
        import configparser
        config = configparser.ConfigParser(interpolation=None)
        config.read('/usr/share/lightdm/lightdm-gtk-greeter.conf.d/50-kokage-azure.conf')
        greeter = config['greeter']
        greeter['theme-name'] = greeter['icon-theme-name'] = 'Kokage-Azure-'+variant.title()
        greeter['background'] = '/usr/share/backgrounds/kokage-azure/azure-'+variant+'.png'
        greeter['xft-dpi'] = str(scale * 96)
        with Path('/etc/lightdm/lightdm-gtk-greeter.conf').open('w', encoding='utf-8') as out:
            config.write(out, space_around_delimiters=False)
    else:
        Path('/etc/lightdm/lightdm-gtk-greeter.conf').write_text(
        '[greeter]\n'
        f'theme-name=Kokage-Azure-{variant.title()}\n'
        f'background=/usr/share/backgrounds/kokage-azure/azure-{variant}.png\n'
        'icon-theme-name=Kokage-Azure\n'
        'default-user-image=/usr/share/kokage/azure/avatar-placeholder.svg\n'
        'position=50%,center 50%,center\n'
        'indicators=~session;~a11y;~spacer;~clock;~power\n', encoding='utf-8')
