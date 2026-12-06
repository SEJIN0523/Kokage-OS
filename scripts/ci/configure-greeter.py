"""CI-only fixture for testing an administrator-selected Light/Dark greeter."""
from pathlib import Path

bundle = Path('/opt/kokage-ci')
selection = bundle / 'ui-theme'
if selection.exists():
    assert (bundle / 'gtk-probe').is_file()
    variant = selection.read_text().strip()
    assert variant in ('light', 'dark')
    Path('/etc/lightdm/lightdm-gtk-greeter.conf').write_text(
        '[greeter]\n'
        f'theme-name=Kokage-Azure-{variant.title()}\n'
        f'background=/usr/share/backgrounds/kokage-azure/azure-{variant}.png\n'
        'icon-theme-name=Kokage-Azure\nfont-name=Noto Sans CJK KR 11\n'
        'default-user-image=/usr/share/kokage/azure/logo.svg\n'
        'position=50%,center 50%,center\n'
        'indicators=~session;~a11y;~spacer;~clock;~power\n', encoding='utf-8')
