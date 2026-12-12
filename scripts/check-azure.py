"""Verify required palette contrast, vector safety and config apply/restore."""
import configparser
import importlib.util
import json
from pathlib import Path
import tempfile
import sys
import subprocess
from unittest.mock import patch
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1] / 'config/includes.chroot'
palettes = json.loads((root / 'usr/share/kokage/azure/palettes.json').read_text(encoding='utf-8'))


def luminance(hexadecimal):
    channels = [int(hexadecimal[index:index+2], 16)/255 for index in (1, 3, 5)]
    values = [value/12.92 if value <= .04045 else ((value+.055)/1.055)**2.4 for value in channels]
    return sum(value*weight for value, weight in zip(values, (.2126, .7152, .0722)))


def contrast(first, second):
    a, b = sorted((luminance(first), luminance(second)))
    return (b+.05)/(a+.05)


for name, palette in palettes.items():
    for text in ('text', 'muted'):
        for background in ('window', 'surface', 'selection'):
            assert contrast(palette[text], palette[background]) >= 4.5, (name, text, background)
    for background in ('window', 'surface'):
        assert contrast(palette['link'], palette[background]) >= 4.5
        assert contrast(palette['focus'], palette[background]) >= 3
    kde = configparser.ConfigParser()
    kde.read(root / f'usr/share/color-schemes/KokageAzure{name.title()}.colors')
    for role in ('Window','View','Button','Tooltip','Complementary','Header','Selection'):
        values=kde['Colors:'+role]
        def hexadecimal(key):
            return '#'+''.join(f'{int(channel):02x}' for channel in values[key].split(','))
        assert contrast(hexadecimal('ForegroundNormal'),hexadecimal('BackgroundNormal'))>=4.5
        for status in ('ForegroundPositive','ForegroundNegative','ForegroundNeutral'):
            assert contrast(hexadecimal(status),hexadecimal('BackgroundNormal'))>=4.5,(name,role,status)
for variant in ('Light', 'Dark'):
    terminal = configparser.ConfigParser()
    terminal.read(root / f'usr/share/qtermwidget6/color-schemes/KokageAzure{variant}.colorscheme')
    def hexcolor(key):
        return '#' + ''.join(f'{int(channel):02x}' for channel in terminal[key]['color'].split(','))
    for role in ['Foreground'] + [f'Color{index}' for index in range(1,8)]:
        assert contrast(hexcolor(role), hexcolor('Background')) >= 4.5, (variant, role)
for path in root.rglob('*.svg'):
    ET.parse(path)
    text = path.read_text(encoding='utf-8')
    assert '<script' not in text and 'href="http' not in text
    if '<image' in text:
        import base64
        assert path.name in ('lock-light.svg','lock-dark.svg')
        images=list(ET.fromstring(text).iter('{http://www.w3.org/2000/svg}image'))
        assert len(images)==1
        uri=images[0].attrib['href'];assert uri.startswith('data:image/svg+xml;base64,')
        original=root.parents[1]/'design/assets/azure-original-v1'/('logo-'+path.stem.split('-')[1]+'.svg')
        assert base64.b64decode(uri.split(',',1)[1],validate=True)==original.read_bytes()
sys.path.insert(0,str(root/'usr/lib/kokage'))
spec = importlib.util.spec_from_file_location('azure', root / 'usr/lib/kokage/azure.py')
azure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(azure)
azure.SHARE = root / 'usr/share/kokage/azure'
with tempfile.TemporaryDirectory() as temporary:
    home = Path(temporary)
    ob = home / '.config/openbox/rc.xml'
    ob.parent.mkdir(parents=True)
    ob.write_text('<openbox_config xmlns="http://openbox.org/3.4/rc"><theme><name>Original</name><font place="ActiveWindow"><name>Sans</name><size>10</size></font></theme><keyboard><keybind key="W-e"/></keyboard></openbox_config>')
    panel = home / '.config/lxqt/panel.conf'
    panel.parent.mkdir()
    panel.write_text('panels=panel1\n[panel1]\nposition=Bottom\n')
    original = {str(path.relative_to(home)): path.read_bytes() for path in home.rglob('*') if path.is_file()}
    with patch.dict('os.environ', {'DISPLAY': ''}):
        azure.apply('light', home, backend='lxqt')
        config = configparser.ConfigParser()
        config.read(home / '.config/lxqt/lxqt.conf')
        assert config['Palette']['window_color'] == '#F3F7FC'
        assert 'darkColorScheme=false' in (home / '.config/featherpad/fp.conf').read_text()
        assert 'keybind' in ob.read_text()
        azure.restore(home)
    for relative, data in original.items():
        assert (home / relative).read_bytes() == data
    assert not (home / '.config/gtk-3.0/settings.ini').exists()
    with patch.dict('os.environ', {'DISPLAY': ''}):
        azure.apply('dark', home, scale=2, backend='lxqt')
        assert 'Kokage-Azure-Dark-HiDPI' in ob.read_text() and '<size>20</size>' in ob.read_text()
        assert 'QT_SCALE_FACTOR=2' in (home / '.config/lxqt/session.conf').read_text()
        assert 'darkColorScheme=true' in (home / '.config/featherpad/fp.conf').read_text()
        azure.restore(home)
    for relative, data in original.items():
        assert (home / relative).read_bytes() == data
print('PASS: Light/Dark contrast, safe vectors, Qt root INI, preserved bindings and exact restore')
sys.path.insert(0,str(root/'usr/lib/kokage'))
with tempfile.TemporaryDirectory() as temporary, patch.dict('os.environ',{'DISPLAY':'','WAYLAND_DISPLAY':''}):
    home=Path(temporary)
    azure.apply('dark',home,defaults=True,backend='plasma')
    locker=home/'.config/kscreenlockerrc'
    assert 'RequirePassword=true' in locker.read_text() and 'LockGrace=0' in locker.read_text()
    panels=home/'.config/plasma-org.kde.plasma.desktop-appletsrc'
    panels.write_text('[UserPanel]\ncustom=preserve\n')
    kwin=home/'.config/kwinrc'
    azure.ini(kwin,{'Plugins':{'slideEnabled':'false'}})
    original={str(p.relative_to(home)):p.read_bytes() for p in (locker,panels,kwin,home/'.config/kdeglobals')}
    azure.apply('light',home,scale=2,backend='plasma')
    assert 'Kokage-Azure-Light' in (home/'.config/kdeglobals').read_text()
    assert 'RequirePassword=true' in locker.read_text() and 'LockGrace=0' in locker.read_text()
    assert 'slideEnabled=false' in kwin.read_text()
    assert panels.read_bytes()==original[str(panels.relative_to(home))]
    assert 'QT_SCALE_FACTOR=2' in (home/'.config/plasma-workspace/env/kokage-scale.sh').read_text()
    azure.restore(home)
    for relative,data in original.items():assert (home/relative).read_bytes()==data
    assert not (home/'.config/plasma-workspace/env/kokage-scale.sh').exists()
    import azure_plasma
    with patch.dict('os.environ',{'DISPLAY':':ci-only'}), patch.object(azure_plasma.subprocess,'run',side_effect=subprocess.CalledProcessError(1,['upstream-theme-tool'])):
        try:azure.apply('light',home,backend='plasma')
        except subprocess.CalledProcessError:pass
        else:raise AssertionError('upstream theme failure was hidden')
    azure.restore(home)
    for relative,data in original.items():assert (home/relative).read_bytes()==data
print('PASS: Plasma theme restores exact settings; panels, manual effects and mandatory lock policy preserved')

with tempfile.TemporaryDirectory() as temporary:
    import shutil
    import runpy
    fixture=Path(temporary)/'root'
    shutil.copytree(root/'usr/share/kokage/azure',fixture/'usr/share/kokage/azure')
    shutil.copytree(root/'usr/share/lightdm',fixture/'usr/share/lightdm')
    design=runpy.run_path(str(root.parents[1]/'scripts/stage-design.py'))
    # Verify the original artwork byte-for-byte before adding the product layer.
    design['install_foundation'](fixture)
    azure.SHARE=fixture/'usr/share/kokage/azure'
    sources=root.parents[1]
    staged=fixture/'usr/share'
    for variant in ('Light','Dark'):
        name='Kokage-Azure-'+variant
        for source_dir,installed_dir in (
            (sources/'themes/icons'/name,staged/'icons'/name),
            (sources/'themes/fcitx5'/name,staged/'fcitx5/themes'/name),
            (sources/'themes/lxqt'/name.lower(),staged/'lxqt/themes'/name.lower())):
            for source in source_dir.rglob('*'):
                if source.is_file():assert source.read_bytes()==(installed_dir/source.relative_to(source_dir)).read_bytes()
    assert not list(staged.rglob('openbox-3/themerc'))
    assert (azure.SHARE/'logo.svg').read_bytes()==(sources/'design/logo/kokage-mark-on-dark.svg').read_bytes()
    original_icons={p:p.read_bytes() for p in (staged/'icons').rglob('*.svg')}
    design['apply_studio'](fixture)
    # The product layer must not change the distro logo or third-party assets.
    for path,content in original_icons.items():
        if path.stem.startswith(('distributor-logo','start-here','firefox','chromium')):
            assert path.read_bytes()==content,path
    for title in design['FAMILY_TITLES'].values():
        for mode in ('Light','Dark'):
            name=f'Kokage-{title}-{mode}'
            shell=staged/'lxqt/themes'/name.lower()
            panel_css=(shell/'lxqt-panel.qss').read_text()
            assert panel_css.count('/* Studio shell */')==1
            assert '#WorldClockContent {background:transparent;' in panel_css,name
            assert '#summaryLabel' in (shell/'lxqt-notificationd.qss').read_text()
            assert 'window.background .sidebar' in (staged/'themes'/name/'gtk-3.0/gtk.css').read_text()
            for path in (staged/'icons'/name).rglob('*.svg'):
                if path not in original_icons or path.read_bytes()!=original_icons[path]:
                    tree=ET.parse(path)
                    for node in tree.iter():
                        assert node.tag.split('}')[-1] in {'svg','path','rect','defs','linearGradient','stop'},path
                        assert not any(key.lower().startswith('on') or 'href' in key for key in node.attrib),path
            assert 'linearGradient' in (staged/'icons'/name/'16x16/places/folder.svg').read_text()
            assert 'rx="6"' in (staged/'icons'/name/'scalable/apps/system-file-manager.svg').read_text()
    print('PASS: original artwork preserved and Studio surfaces present in all 18 palettes')


    home=Path(temporary)/'home';ob=home/'.config/openbox/rc.xml';ob.parent.mkdir(parents=True)
    ob.write_text('<openbox_config xmlns="http://openbox.org/3.4/rc"><theme><name>Original</name></theme></openbox_config>')
    kwin=home/'.config/kwinrc';kwin.write_text('[Plugins]\nslideEnabled=false\n',newline='\n')
    original=kwin.read_bytes()
    with patch.dict('os.environ',{'DISPLAY':''}):
        azure.apply('light',home,scale=2,backend='kwin')
        assert not (home/'.config/plasma-workspace').exists()
        assert (home/'.config/kokage/xft-dpi').read_text().strip() == '192'
        assert not (home/'.config/lxqt/session.conf').exists()
        assert 'Pretendard Variable,10.5,' in (home/'.config/kdeglobals').read_text()
        assert 'ShadowSize=0' in (home/'.config/breezerc').read_text()
        # KWin legitimately updates its volatile GL probe during theme changes.
        kwin.write_bytes(kwin.read_bytes()+b'[Compositing]\nLastFailureTimestamp=1234\n')
        azure.restore(home)
        from system_profiles import kwin_runtime
        assert kwin_runtime(kwin.read_bytes())[0]==original
        assert b'LastFailureTimestamp=1234' in kwin.read_bytes()
        assert not (home/'.config/breezerc').exists()
        azure.apply('dark',home,backend='kwin')
        kwin.write_text(kwin.read_text()+'[MyPreference]\nKeep=true\n')
        later=kwin.read_bytes()
        try:azure.restore(home)
        except RuntimeError:pass
        else:raise AssertionError('theme restore erased later user preference')
        assert kwin.read_bytes()==later
    home=Path(temporary)/'fresh-home'
    with patch.dict('os.environ',{'DISPLAY':''}):
        azure.apply('dark',home,defaults=True,backend='kwin')
    fcitx = home/'.config/fcitx5/conf/classicui.conf'
    assert 'Theme=Kokage-Azure-Dark' in fcitx.read_text()
    fcitx.write_text('Theme=MyTheme\n[Other]\nValue=keep\n')
    for factor in (1, 1.25, 1.5, 2):
        azure.apply('light', home, scale=factor, backend='kwin')
        assert int((home/'.config/kokage/xft-dpi').read_text()) == round(96 * factor)
        assert fcitx.read_text() == 'Theme=MyTheme\n[Other]\nValue=keep\n'
    user_panel=home/'.config/lxqt/panel.conf'
    azure.ini(user_panel,{'panel1':{'position':'Left'},'quicklaunch':{'custom':'keep'}})
    with patch.dict('os.environ',{'DISPLAY':''}):
        azure.apply('light',home,backend='kwin')
    settings=configparser.ConfigParser(interpolation=None);settings.read(home/'.config/lxqt/lxqt.conf',encoding='utf-8')
    assert settings['General']['theme']=='kokage-azure-light'
    assert settings['General']['icon_theme']=='Kokage-Azure-Light'
    official=configparser.ConfigParser();official.read(staged/'lxqt/palettes/Kokage-Azure-Light.conf',encoding='utf-8')
    assert all(settings['Palette'][key]==value for key,value in official['Palette'].items())
    assert 'custom=keep' in user_panel.read_text() and 'position=Left' in user_panel.read_text()
    assert (home/'.config/kwinrc').is_file()
    for option in ('blurEnabled=false','translucencyEnabled=false','fadingpopupsEnabled=false'):
        assert option in (home/'.config/kwinrc').read_text()
    assert 'ShadowSize=0' in (home/'.config/breezerc').read_text()
    assert not (home/'.config/openbox').exists()
print('PASS: fresh LXQt/KWin home has no Openbox package or XML dependency')
