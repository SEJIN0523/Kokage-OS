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
    ini(config/'kwinrc',{'org.kde.kdecoration2':{'library':'org.kde.breeze','theme':'Breeze'}})
    if defaults:
        ini(config/'kwinrc',{'Plugins':{'blurEnabled':'false','contrastEnabled':'false','translucencyEnabled':'false','fadingpopupsEnabled':'false','slidingpopupsEnabled':'false'},
            'Desktops':{'Number':'4'},'Compositing':{'Enabled':'true'}})
    if defaults or not (config/'breezerc').exists():
        ini(config/'breezerc',{'Common':{'ShadowSize':'0','ShadowStrength':'110','OutlineCloseButton':'false'},
            'Windeco':{'ButtonSize':'4','TitleAlignment':'2'}})
