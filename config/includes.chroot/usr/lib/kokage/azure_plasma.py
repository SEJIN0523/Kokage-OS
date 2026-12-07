"""Azure data adapter for upstream Plasma/Breeze/GTK. No resident process."""
import configparser
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess


def apply(variant,home,defaults,scale,share,ini,atomic):
    name='KokageAzure'+variant.title()
    icon='Kokage-Azure-'+variant.title()
    config=home/'.config'
    files=[config/p for p in ('kdeglobals','plasmarc','kwinrc','kscreenlockerrc','gtk-3.0/settings.ini',
                              'qterminal.org/qterminal.ini','featherpad/fp.conf','kokage/azure.json',
                              'pcmanfm-qt/lxqt/settings.conf','breezerc')]
    previous=json.loads(files[7].read_text()) if files[7].exists() else {}
    compatibility_scale=scale if scale is not None else previous.get('scale',1)
    if compatibility_scale not in (1,2):compatibility_scale=1
    # The upstream wallpaper tool updates this file. Back up existing layouts
    # for exact restore while preserving all panel settings during application.
    applets=config/'plasma-org.kde.plasma.desktop-appletsrc'
    if applets.exists():files.append(applets)
    if scale is not None:
        files.append(config/'plasma-workspace/env/kokage-scale.sh')
    backup=None
    if not defaults:
        backup=home/'.local/state/kokage/azure-backup'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        backup.mkdir(parents=True,mode=0o700)
        manifest={}
        for n,path in enumerate(files):
            manifest[str(path.relative_to(home))]=str(n) if path.exists() else None
            if path.exists():
                shutil.copyfile(path,backup/str(n));(backup/str(n)).chmod(0o600)
        atomic(backup/'manifest.json',json.dumps(manifest))
    colors=configparser.ConfigParser(interpolation=None);colors.optionxform=str
    colors.read(share.parent.parent/'color-schemes'/f'{name}.colors',encoding='utf-8')
    changes={section:dict(colors[section]) for section in colors.sections()}
    changes['General'].update({'font':'Pretendard Variable,10,-1,5,50,0,0,0,0,0',
                              'menuFont':'Pretendard Variable,10,-1,5,50,0,0,0,0,0',
                              'toolBarFont':'Pretendard Variable,10,-1,5,50,0,0,0,0,0',
                              'smallestReadableFont':'Pretendard Variable,9,-1,5,50,0,0,0,0,0',
                              'fixed':'JetBrains Mono,10,-1,5,50,0,0,0,0,0'})
    changes['KDE'].update({'widgetStyle':'Breeze','SingleClick':'false','LookAndFeelPackage':'org.kokage.azure.desktop'})
    changes['Icons']={'Theme':icon}
    # X11 compatibility scaling uses QT_SCALE_FACTOR for application surfaces;
    # KWin's decoration text is in X11 pixels, so scale only this font there.
    title_font=f'Pretendard Variable,{11*compatibility_scale},-1,5,63,0,0,0,0,0'
    changes['WM']={'activeFont':title_font,'inactiveFont':title_font}
    ini(files[0],changes)
    ini(files[1],{'Theme':{'name':name}})
    ini(files[2],{'org.kde.kdecoration2':{'library':'org.kde.breeze','theme':'Breeze'}})
    if defaults or not files[9].exists():
        ini(files[9],{'Common':{'ShadowSize':'1','ShadowStrength':'110','OutlineCloseButton':'false'},
                      'Windeco':{'ButtonSize':'4','TitleAlignment':'2'}})
    wallpaper=f'/usr/share/backgrounds/kokage-azure/azure-{variant}.png'
    ini(files[3],{'Greeter':{'Theme':'org.kde.breeze.desktop','WallpaperPlugin':'org.kde.image'},
                  'Greeter][Wallpaper][org.kde.image][General':{'Image':'file://'+wallpaper}})
    if defaults:
        ini(files[2],{'Plugins':{'blurEnabled':'false','contrastEnabled':'false'}})
        ini(files[3],{'Daemon':{'Autolock':'true','Lock':'true','RequirePassword':'true',
                              'Timeout':'10','LockGrace':'0','LockOnResume':'true'}})
        ini(config/'baloofilerc',{'Basic Settings':{'Indexing-Enabled':'false'}})
        ini(config/'ksmserverrc',{'General':{'loginMode':'emptySession'}})
        ini(config/'ksplashrc',{'KSplash':{'Theme':'None','Engine':'none'}})
        ini(config/'plasma-localerc',{'Formats':{'LANG':'ko_KR.UTF-8'},'Translations':{'LANGUAGE':'ko:en'}})
    if defaults or not files[8].exists():
        ini(files[8],{'Window':{'ShowMenuBar':'false','AlwaysShowTabs':'true','ShowTabClose':'true',
                                'PathBarButtons':'false','LastWindowWidth':900,'LastWindowHeight':560,'SplitterPos':172},
                      'FolderView':{'BigIconSize':48,'SmallIconSize':20,'SidePaneIconSize':20},
                      'System':{'SuCommand':''},'Behavior':{'UseTrash':'true','ConfirmDelete':'true','SingleClick':'false'},
                      'Volume':{'AutoRun':'false'},
                      'Thumbnail':{'ShowThumbnails':'true','MaxThumbnailFileSize':4096,'ThumbnailLocalFilesOnly':'true'}})
    if defaults:
        ini(config/'kdeglobals',{'General':{'BrowserApplication':'firefox-esr.desktop'}})
        shutil.copyfile(share/'logo.svg',home/'.face.icon')
    ini(files[4],{'Settings':{'gtk-theme-name':'Kokage-Azure-'+variant.title(),
                              'gtk-icon-theme-name':icon,'gtk-font-name':'Pretendard Variable 10',
                              'gtk-application-prefer-dark-theme':int(variant=='dark'),
                              'gtk-xft-antialias':1,'gtk-xft-hintstyle':'hintslight'}})
    ini(files[5],{'General':{'colorScheme':name,'fontFamily':'JetBrains Mono','fontSize':10}})
    ini(files[6],{'General':{'darkColorScheme':'true' if variant=='dark' else 'false'}})
    if scale is not None:
        # Explicit compatibility option only. Native display settings are preferred.
        atomic(files[-1],f'export QT_SCALE_FACTOR={scale}\nexport GDK_SCALE={scale}\n')
    atomic(files[7],json.dumps({'variant':variant,'scale':scale if scale is not None else previous.get('scale',1),
                               'engine':'Plasma/Breeze/GTK3; on-demand static settings'}))
    try:
        if not defaults and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
            for command in (['plasma-apply-colorscheme',name],['plasma-apply-desktoptheme',name],
                            ['plasma-apply-wallpaperimage',wallpaper],
                            ['dbus-send','--session','--type=method_call','--dest=org.kde.KWin','/KWin','org.kde.KWin.reconfigure']):
                subprocess.run(command,check=True,timeout=8,stdout=subprocess.DEVNULL)
    finally:
        # A failed upstream tool remains a real error, but never strands a
        # partial application without a usable exact-byte restore point.
        if backup:
            for n,path in enumerate(files):
                shutil.copyfile(path,backup/(str(n)+'.applied'))
