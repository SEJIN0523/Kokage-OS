"""Fake target roots only: media removal and custom mirrors, no host APT writes."""
import importlib.util
from pathlib import Path
import tempfile

repo=Path(__file__).resolve().parents[1]
source=repo/'config/includes.chroot/usr/lib/kokage/installer_apt.py'
spec=importlib.util.spec_from_file_location('installer_apt',source)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
defaults=(repo/'config/includes.chroot/usr/share/kokage/defaults/debian.sources').read_bytes()
cases={
    'optical':('deb cdrom:[fixture]/ trixie main\n',None,False),
    'mirror':('deb [signed-by=/custom/key.gpg] https://mirror.example/debian trixie main\n',None,True),
    'deb822':('', 'Types: deb deb-src\nURIs:\n https://mirror.example/debian\nSuites: trixie\nComponents: main\n',True),
    'disabled':('', 'Types: deb\nURIs: https://mirror.example/debian\nEnabled: no\n',False),
    'source-only':('deb-src https://mirror.example/debian trixie main\n',None,False),
    'deb822-optical':('', 'Types: deb\nURIs: cdrom:fixture\nSuites: trixie\n',False),
}
with tempfile.TemporaryDirectory() as folder:
    for name,(legacy,deb822,preserve) in cases.items():
        root=Path(folder)/name
        for relative in ('etc/apt/sources.list.d','usr/share/kokage/defaults','usr/share/keyrings'):
            (root/relative).mkdir(parents=True)
        (root/'etc/kokage-release').write_text('Kokage OS')
        (root/'etc/debian_version').write_text('13.0')
        (root/'usr/share/keyrings/debian-archive-keyring.gpg').write_text('fixture only')
        (root/'usr/share/kokage/defaults/debian.sources').write_bytes(defaults)
        (root/'etc/apt/sources.list').write_text(legacy,encoding='utf-8')
        if deb822 is not None:(root/'etc/apt/sources.list.d/custom.sources').write_text(deb822,encoding='utf-8')
        before={p:p.read_bytes() for p in (root/'etc/apt').rglob('*') if p.is_file()}
        result=module.configure(root)
        target=root/'etc/apt/sources.list.d/kokage-debian.sources'
        if preserve:
            assert result.startswith('PRESERVED') and not target.exists(),name
            assert all(p.read_bytes()==data for p,data in before.items()),name
        else:
            assert target.read_bytes()==defaults,name
            assert module.configure(root).startswith('PRESERVED'),name
            assert 'trixie-security' in target.read_text() and 'Signed-By:' in target.read_text()
    # The Kokage component repository alone must not count as a Debian mirror.
    root=Path(folder)/'kokage-repo-only'
    for relative in ('etc/apt/sources.list.d','usr/share/kokage/defaults','usr/share/keyrings'):
        (root/relative).mkdir(parents=True)
    (root/'etc/kokage-release').write_text('Kokage OS');(root/'etc/debian_version').write_text('13.0')
    (root/'usr/share/keyrings/debian-archive-keyring.gpg').write_text('fixture only')
    (root/'usr/share/kokage/defaults/debian.sources').write_bytes(defaults)
    (root/'etc/apt/sources.list').write_text('deb cdrom:[fixture]/ trixie main\n')
    kokage=(repo/'config/kokage-apt/kokage.sources').read_bytes()
    (root/'etc/apt/sources.list.d/kokage.sources').write_bytes(kokage)
    assert module.configure(root).startswith('CONFIGURED'),'kokage repo must not block Debian defaults'
    assert (root/'etc/apt/sources.list.d/kokage.sources').read_bytes()==kokage,'kokage repo kept'
    # Fresh installation enables the Kokage repository only when the image carries it.
    assert module.add_kokage_repo(root).startswith('NOT APPLICABLE')
    (root/'etc/apt/sources.list.d/kokage.sources').unlink()
    (root/'usr/share/kokage/defaults/kokage.sources').write_bytes(kokage)
    try:
        module.add_kokage_repo(root); raise AssertionError('missing keyring must fail')
    except RuntimeError:
        pass
    (root/'usr/share/keyrings/kokage-archive-keyring.gpg').write_bytes(b'fixture key')
    assert module.add_kokage_repo(root).startswith('CONFIGURED')
    assert (root/'etc/apt/sources.list.d/kokage.sources').read_bytes()==kokage
    assert module.add_kokage_repo(root).startswith('PRESERVED')
print('PASS: signed installer defaults; selected/multiline mirrors preserved; disabled and source-only entries handled; repeat safe; Kokage repo kept beside Debian defaults and enabled on fresh installs')
