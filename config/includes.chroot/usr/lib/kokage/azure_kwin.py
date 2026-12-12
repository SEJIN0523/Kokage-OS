"""Static KWin/Breeze settings for an LXQt session. No shell, daemon or PAM edits."""
import configparser
def apply(config, variant, defaults, share, ini, typography, family='Azure', scale=1):
    parser=configparser.ConfigParser(interpolation=None);parser.optionxform=str
    scheme=share.parent.parent/'color-schemes'/(f'Kokage{family}'+variant.title()+'.colors')
    if not scheme.exists(): scheme,family=share.parent.parent/'color-schemes'/('KokageAzure'+variant.title()+'.colors'),'Azure'
    parser.read(scheme)
    values={section:dict(parser[section]) for section in parser.sections()}
    ui_font = typography['ui']['family']
    mono_font = typography['mono']['family']
    body_pt = typography['roles']['body']['pt']
    title_pt = typography['roles']['subtitle']['pt']
    values.setdefault('General',{}).update({'ColorScheme':f'Kokage{family}'+variant.title(),
        'font':f'{ui_font},{body_pt},-1,5,50,0,0,0,0,0','fixed':f'{mono_font},11,-1,5,50,0,0,0,0,0'})
    values.setdefault('KDE', {})['widgetStyle']='Kokage'
    if defaults or not (config/'kdeglobals').exists():
        values['KDE']['SingleClick']='false'
    values['Icons']={'Theme':f'Kokage-{family}-'+variant.title()}
    title=f'{ui_font},{title_pt},-1,5,63,0,0,0,0,0'
    values.setdefault('WM', {}).update({'activeFont':title,'inactiveFont':title})
    ini(config/'kdeglobals',values)
    # Design titlebar: app menu icon left, title centred, minimise /
    # maximise / close right, normal-size buttons (36 px bar at 1x). No pin button.
    # Breeze: Debian 13's KWin 6.3 ships no Aurorae engine (only org.kde.breeze is
    # installed), so themed soft-square buttons need a Kokage decoration plugin later.
    ini(config/'kwinrc',{'org.kde.kdecoration2':{'library':'org.kde.breeze','theme':'Breeze',
        'ButtonsOnLeft':'M','ButtonsOnRight':'IAX'}})
    if defaults:
        ini(config/'kwinrc',{'Plugins':{'blurEnabled':'false','contrastEnabled':'false','translucencyEnabled':'false','fadingpopupsEnabled':'false','slidingpopupsEnabled':'false'},
            'Desktops':{'Number':'4'},'Compositing':{'Enabled':'true'}})
    breeze=configparser.ConfigParser(interpolation=None);breeze.optionxform=str
    breeze.read(config/'breezerc')
    # Earlier Kokage defaults (very large buttons with a centred title, then
    # small buttons) migrate to the design values; any other choice is kept.
    previous=dict(breeze['Windeco']) if breeze.has_section('Windeco') else {}
    earlier=(previous.get('ButtonSize'),previous.get('TitleAlignment')) in (('4','2'),('1','0')) or (previous.get('ButtonSize')=='2' and previous.get('TitleAlignment')=='0' and previous.get('DrawTitleBarSeparator')=='true')
    if defaults or not (config/'breezerc').exists() or earlier:
        ini(config/'breezerc',{'Common':{'ShadowSize':'0','ShadowStrength':'110','OutlineCloseButton':'false'},
            'Windeco':{'ButtonSize':'2','TitleAlignment':'2','DrawTitleBarSeparator':'false'}})
