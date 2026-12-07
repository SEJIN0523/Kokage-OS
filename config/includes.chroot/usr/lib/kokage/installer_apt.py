"""One-shot fresh-install APT defaults. Preserve explicit network mirrors."""
from email.parser import Parser
from pathlib import Path
import re

REMOTE=re.compile(r'^\s*deb\s+(?:\[[^]]*\]\s+)?https?://',re.M)
OPTICAL=re.compile(r'^(\s*deb(?:-src)?\s+.*cdrom:.*)$',re.M)


def stanzas(text):
    for block in re.split(r'\n\s*\n',text):
        cleaned='\n'.join(line for line in block.splitlines() if not line.lstrip().startswith('#'))
        yield block,Parser().parsestr(cleaned)


def binary_remote(fields):
    return (fields.get('Enabled','yes').strip().lower()!='no'
            and 'deb' in fields.get('Types','').split()
            and any(uri.startswith(('https://','http://')) for uri in fields.get('URIs','').split()))


def configure(root=Path('/')):
    if not (root/'etc/kokage-release').is_file() or not (root/'etc/debian_version').read_text().startswith('13'):
        return 'NOT APPLICABLE'
    folder=root/'etc/apt/sources.list.d'
    paths=[root/'etc/apt/sources.list',*folder.glob('*.list'),*folder.glob('*.sources')]
    # The Kokage component repository is not a Debian mirror; it must not stop the Debian defaults.
    records={p:p.read_text(encoding='utf-8') for p in paths if p.is_file() and p.name!='kokage.sources'}
    for path,text in records.items():
        if path.suffix=='.sources':
            if any(binary_remote(fields) for _,fields in stanzas(text)):
                return 'PRESERVED: existing binary network mirror'
        elif REMOTE.search(text):
            return 'PRESERVED: existing binary network mirror'
    defaults=root/'usr/share/kokage/defaults/debian.sources'
    keyring=root/'usr/share/keyrings/debian-archive-keyring.gpg'
    if not defaults.is_file() or not keyring.is_file():
        raise RuntimeError('signed Debian defaults/keyring missing')
    # Only media-only fresh installs reach here; retain original lines as comments.
    for path,text in records.items():
        if path.suffix=='.sources':
            changed=[]
            for block,fields in stanzas(text):
                if any(uri.startswith('cdrom:') for uri in fields.get('URIs','').split()):
                    # Preserve comments and exact original stanza for manual recovery.
                    block='\n'.join('# Kokage installation media: '+line for line in block.splitlines())
                changed.append(block)
            result='\n\n'.join(changed)
        else:
            result=OPTICAL.sub(r'# Kokage installation media: \1',text)
        if result!=text:
            path.write_text(result,encoding='utf-8')
    folder.mkdir(parents=True,exist_ok=True)
    destination=folder/'kokage-debian.sources'
    destination.write_bytes(defaults.read_bytes())
    destination.chmod(0o644)
    return 'CONFIGURED: official signed Debian stable, updates and security repositories'


def add_kokage_repo(root=Path('/')):
    """Enable the signed Kokage component repository on a fresh installation."""
    source=root/'usr/share/kokage/defaults/kokage.sources'
    keyring=root/'usr/share/keyrings/kokage-archive-keyring.gpg'
    target=root/'etc/apt/sources.list.d/kokage.sources'
    if not (root/'etc/kokage-release').is_file() or not source.is_file():
        return 'NOT APPLICABLE: development image without the Kokage repository'
    if not keyring.is_file():
        raise RuntimeError('Kokage repository keyring missing')
    if target.exists():
        return 'PRESERVED: Kokage repository already configured'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(source.read_bytes())
    target.chmod(0o644)
    return 'CONFIGURED: signed Kokage component repository'


if __name__=='__main__':
    print(configure())
    print(add_kokage_repo())
