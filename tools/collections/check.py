"""Test an extracted preview or integrated tree, using only disposable profiles."""
import configparser
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

root=Path(sys.argv[1]).resolve()
preview=(root/'usr/lib/kokage-collections/azure.py').exists()
namespace='kokage-collections' if preview else 'kokage'
sys.path.insert(0,str(root/'usr/lib'/namespace))
import azure
azure.SHARE=root/'usr/share'/namespace/'azure'
os.environ.pop('DISPLAY',None)
os.environ.pop('DBUS_SESSION_BUS_ADDRESS',None)

def ini(path):
    parser=configparser.ConfigParser(interpolation=None)
    parser.optionxform=str
    parser.read(path,encoding='utf-8')
    return parser

with TemporaryDirectory() as td:
    home=Path(td)
    os.environ['HOME']=td
    config=home/'.config'
    panel=config/'lxqt/panel.conf'
    files=config/'pcmanfm-qt/lxqt/settings.conf'
    marker=config/'kokage/azure.json'
    term=config/'qterminal.org/qterminal.ini'
    def state():
        return json.loads(marker.read_bytes())
    def snapshot():
        return {p:p.read_bytes() for p in config.rglob('*') if p.is_file()}
    def apply(f,m,**options):
        azure.apply(m,home,backend='kwin',family=f,preview=preview,**options)
    azure.ini(files,{'Desktop':{'Wallpaper':'/custom/나의 배경.png','WallpaperMode':'fit'}, 'Window':{'Pinned':'true'}})
    azure.ini(panel,{'General':{'panels':'panel1'},'panel1':{'position':'Top','plugins':azure.TOP_BAR_PLUGINS,
        'iconSize':18,'panelSize':34},'taskbar':{'buttonStyle':'Text','buttonWidth':76},'extra':{'item':'ok'},
        'quicklaunch':{r'apps\1\desktop':'my.desktop',r'apps\size':1}})
    azure.ini(term,{'General':{'colorScheme':'MyOwn'}})
    azure.atomic(marker,json.dumps({'scale':2,'theme':'azure','variant':'light','unrelated':42}))
    before=snapshot()
    if not preview:
        for style in ('ink','line','pearl'):
            apply('shizuku','dark',studio=style,wallpaper_policy='keep')
            expected='Kokage-Shizuku-Dark-'+style
            assert ini(config/'lxqt/lxqt.conf')['General']['icon_theme']==expected
            assert ini(config/'gtk-3.0/settings.ini')['Settings']['gtk-icon-theme-name']==expected
            assert ini(config/'kdeglobals')['Icons']['Theme']==expected
            assert ini(files)['Desktop']['Wallpaper']=='/custom/나의 배경.png'
            assert panel.read_bytes()==before[panel]
            apply('lumen','light')
            assert ini(config/'lxqt/lxqt.conf')['General']['icon_theme']=='Kokage-Lumen-Light-'+style
            try:
                azure.restore(home,studio_only=True)
            except RuntimeError:
                pass
            else:
                raise AssertionError('unrelated change must not be undone')
            azure.restore(home)
            azure.restore(home,studio_only=True)
            assert snapshot()==before
    for n in range(20):
        f=('lumen','shizuku')[n//2%2]
        m=('dark','light')[n%2]
        apply(f,m,dock='on' if n==0 else None)
        name=f'Kokage-{f.title()}-{m.title()}'
        assert ini(config/'lxqt/lxqt.conf')['General']['icon_theme']==name
        assert ini(config/'kdeglobals')['General']['ColorScheme']==name.replace('-','')
        assert ini(term)['General']['colorScheme']=='MyOwn'
        assert ini(files)['Desktop']['Wallpaper']=='/custom/나의 배경.png'
        assert ini(files)['Desktop']['WallpaperMode']=='fit'
        assert ini(files)['Window']['Pinned']=='true'
        assert state()['scale']==2 and state()['unrelated']==42
        assert ini(panel)['panel1']['panelSize']=='38' and ini(panel)['panel2']['panelSize']=='62'
        assert ini(panel)['quicklaunch'][r'apps\1\desktop']=='my.desktop'
        assert ini(panel)['extra']['item']=='ok'
        dock=ini(panel)['panel2']
        assert dock['width-percent']=='true' and dock['width']=='40' and dock['alignment']=='0'
        if n==0:
            # Check migration eligibility without changing the rollback chain.
            old={'width':'1','width-percent':'false','alignment':'Center'}
            azure.ini(panel,{'panel2':old})
            assert azure.repair_studio_dock(panel,None) is None
            assert azure.repair_studio_dock(panel,state()['prior_panel']) is not None
            azure.ini(panel,{'panel2':dict(old,width='560')})
            assert azure.repair_studio_dock(panel,state()['prior_panel']) is None
            azure.ini(panel,{'panel2':azure.DOCK_GEOMETRY})
        assert azure.repair_studio_dock(panel,state()['prior_panel']) is None
    apply('lumen','light',dock='off',wallpaper_policy='shizuku-dark')
    assert 'panel2' not in ini(panel) and ini(panel)['panel1']['plugins']==azure.TOP_BAR_PLUGINS
    assert ini(panel)['panel1']['panelSize']=='34' and ini(panel)['taskbar']['buttonStyle']=='Text'
    apply('lumen','dark')
    assert ini(files)['Desktop']['Wallpaper'].endswith('shizuku-dark.png')
    apply('lumen','dark',wallpaper_policy='auto')
    assert ini(files)['Desktop']['Wallpaper'].endswith('lumen-dark.png')
    stable=snapshot()
    with patch('azure_kwin.apply',side_effect=OSError('simulated write failure')):
        try:
            apply('shizuku','light')
        except OSError as e:
            assert str(e)=='simulated write failure'
        else:
            raise AssertionError('failure not propagated')
    assert snapshot()==stable
    azure.ini(files,{'Desktop':{'Wallpaper':'/manual.jpg'}})
    edited=snapshot()
    try:
        azure.restore(home)
    except RuntimeError:
        pass
    else:
        raise AssertionError('overwrote user changes')
    assert edited==snapshot()
    apply('shizuku','light')
    assert ini(files)['Desktop']['Wallpaper']=='/manual.jpg'
    azure.restore(home)
    assert snapshot()==edited
    files.write_bytes(stable[files])
    for _ in range(23):
        azure.restore(home)
    assert snapshot()==before
    apply('lumen','light',dock='on')
    azure.ini(panel,{'panel2':old})
    apply('shizuku','dark')
    assert ini(panel)['panel2']['width']=='40' and ini(panel)['panel2']['width-percent']=='true'
    azure.ini(panel,{'panel2':dict(old,width='560')})
    apply('lumen','dark')
    assert ini(panel)['panel2']['width']=='560' and ini(panel)['panel2']['width-percent']=='false'
    apply('lumen','dark',dock='off')
    assert 'panel2' not in ini(panel) and ini(panel)['panel1']['plugins']==azure.TOP_BAR_PLUGINS
    print('PASS',namespace,'20 switches, panel, pinned wallpaper, external edits, write failure, full rollback')
