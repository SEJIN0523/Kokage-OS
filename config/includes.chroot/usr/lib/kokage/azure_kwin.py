"""Static KWin/Breeze settings for an LXQt session. No shell, daemon or PAM edits."""
import configparser
def apply(config, variant, defaults, share, ini, typography):
    parser=configparser.ConfigParser(interpolation=None);parser.optionxform=str
    parser.read(share.parent.parent/'color-schemes'/('KokageAzure'+variant.title()+'.colors'))
    values={section:dict(parser[section]) for section in parser.sections()}
    ui_font = typography['ui']['family']
    mono_font = typography['mono']['family']
    body_pt = typography['roles']['body']['pt']
    title_pt = typography['roles']['subtitle']['pt']
    values.setdefault('General',{}).update({'ColorScheme':'KokageAzure'+variant.title(),
        'font':f'{ui_font},{body_pt},-1,5,50,0,0,0,0,0','fixed':f'{mono_font},10,-1,5,50,0,0,0,0,0'})
    values.setdefault('KDE', {})['widgetStyle']='Kokage'
    if defaults or not (config/'kdeglobals').exists():
        values['KDE']['SingleClick']='false'
    values['Icons']={'Theme':'Kokage-Azure-'+variant.title()}
    title=f'{ui_font},{title_pt},-1,5,63,0,0,0,0,0'
    values.setdefault('WM', {}).update({'activeFont':title,'inactiveFont':title})
    ini(config/'kdeglobals',values)
    # Design titlebar: app menu icon left, title left-aligned, minimise /
    # maximise / close right, small buttons (32 px bar at 1x). No pin button.
    ini(config/'kwinrc',{'org.kde.kdecoration2':{'library':'org.kde.breeze','theme':'Breeze',
        'ButtonsOnLeft':'M','ButtonsOnRight':'IAX'}})
    if defaults:
        ini(config/'kwinrc',{'Plugins':{'blurEnabled':'false','contrastEnabled':'false','translucencyEnabled':'false','fadingpopupsEnabled':'false','slidingpopupsEnabled':'false'},
            'Desktops':{'Number':'4'},'Compositing':{'Enabled':'true'}})
    breeze=configparser.ConfigParser(interpolation=None);breeze.optionxform=str
    breeze.read(config/'breezerc')
    # Earlier Kokage defaults (very large buttons, centred title) migrate to
    # the design values; any other user choice is preserved.
    previous=dict(breeze['Windeco']) if breeze.has_section('Windeco') else {}
    if defaults or not (config/'breezerc').exists() or (previous.get('ButtonSize')=='4' and previous.get('TitleAlignment')=='2'):
        ini(config/'breezerc',{'Common':{'ShadowSize':'0','ShadowStrength':'110','OutlineCloseButton':'false'},
            'Windeco':{'ButtonSize':'1','TitleAlignment':'0','DrawTitleBarSeparator':'true'}})
