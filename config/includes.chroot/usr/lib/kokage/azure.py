#!/usr/bin/python3
"""Apply static upstream LXQt/Openbox/GTK settings; no resident theme engine."""
import argparse
import configparser
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

SHARE = Path('/usr/share/kokage/azure')


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', newline='\n', delete=False) as stream:
        stream.write(content)
        temporary = Path(stream.name)
    os.chmod(temporary, 0o600)
    temporary.replace(path)


def ini(path, updates):
    import io
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    if path.exists():
        text = path.read_text(encoding='utf-8')
        first = next((line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith(('#', ';'))), '')
        config.read_string(text if first.startswith('[') else '[General]\n' + text)
    for section, values in updates.items():
        if not config.has_section(section):
            config.add_section(section)
        for key, value in values.items():
            config.set(section, key, str(value))
    stream = io.StringIO()
    config.write(stream, space_around_delimiters=False)
    atomic(path, stream.getvalue())


def fcitx_theme(path, name):
    """Return updated root options; a hand-picked theme takes precedence."""
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = content.splitlines(keepends=True)
    end = next((i for i, line in enumerate(lines) if line.lstrip().startswith("[")), len(lines))
    managed = {}
    for index, line in enumerate(lines[:end]):
        key, separator, value = line.partition("=")
        if separator and key.strip() in ("Theme", "DarkTheme"):
            if value.strip() not in ("default", "default-dark", "Kokage-Azure-Light", "Kokage-Azure-Dark"):
                return None
            managed[key.strip()] = index
    additions = []
    for key in ("Theme", "DarkTheme"):
        setting = f"{key}={name}\n"
        if key in managed:
            lines[managed[key]] = setting
        else:
            additions.append(setting)
    return "".join(additions + lines)


def apply(variant, home, defaults=False, scale=None, backend=None):
    if scale in (1.25, 1.5) and not (backend == 'kwin' or (backend is None and (SHARE.parent/'kwin-session').exists())):
        raise ValueError('분수 배율은 LXQt + KWin 세션에서 지원합니다.')
    if backend=='plasma' or (backend is None and (SHARE.parent/'plasma-session').exists()):
        from azure_plasma import apply as apply_plasma
        return apply_plasma(variant,home,defaults,scale,SHARE,ini,atomic)
    kwin = backend == 'kwin' or (backend is None and (SHARE.parent/'kwin-session').exists())
    explicit_scale = scale is not None
    if scale is None:
        marker = home / '.config/kokage/azure.json'
        previous = json.loads(marker.read_text()) if marker.exists() else {}
        scale = previous.get('scale', 2 if os.environ.get('QT_SCALE_FACTOR') == '2' else 1)
    name = 'Kokage-Azure-' + variant.title()
    official = SHARE.parent / 'design/kokage-tokens.json'
    tokens = json.loads(official.read_bytes()) if kwin else {}
    ui_font = tokens['type']['ui']['family'] if kwin else 'Pretendard Variable'
    mono_font = tokens['type']['mono']['family'] if kwin else 'JetBrains Mono'
    icons = name if kwin else 'Kokage-Azure'
    if kwin:
        colors = tokens['themes']['azure'][variant]
        palette = dict(colors, desktop_text=colors['text'], desktop_shadow=colors['wall'])
    else:
        palette = json.loads((SHARE / 'palettes.json').read_bytes())[variant]
    config = home / '.config'
    files = [config / path for path in ('lxqt/lxqt.conf', 'lxqt/panel.conf', 'openbox/rc.xml',
                                        'pcmanfm-qt/lxqt/settings.conf', 'gtk-3.0/settings.ini', 'qterminal.org/qterminal.ini', 'kokage/azure.json',
                                        'featherpad/fp.conf')]
    if explicit_scale:
        files.append(config / ('kokage/xft-dpi' if kwin else 'lxqt/session.conf'))
    if kwin:
        files.extend(config / path for path in ('kdeglobals', 'kwinrc', 'breezerc', 'kwriterc'))
    if kwin:
        classicui = config / "fcitx5/conf/classicui.conf"
        theme_settings = fcitx_theme(classicui, name)
        if theme_settings is not None:
            files.append(classicui)
    active_files=[path for index,path in enumerate(files) if not (kwin and index==2)]
    if not kwin:
        theme_source = files[2] if files[2].exists() else Path('/etc/xdg/openbox/rc.xml')
        tree = ET.parse(theme_source)
        namespace = 'http://openbox.org/3.4/rc'
        if tree.getroot().find(f'{{{namespace}}}theme') is None:
            raise RuntimeError('Openbox theme section missing; no settings changed')
    backup = None
    if not defaults:
        backup = home / '.local/state/kokage/azure-backup' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        backup.mkdir(parents=True, mode=0o700)
        manifest = {}
        for index, path in enumerate(active_files):
            relative = str(path.relative_to(home))
            manifest[relative] = str(index) if path.exists() else None
            if path.exists():
                shutil.copyfile(path, backup / str(index))
                os.chmod(backup / str(index), 0o600)
        atomic(backup / 'manifest.json', json.dumps(manifest))
    palette_values = {'window_color': palette['window'], 'base_color': palette['surface'],
                      'window_text_color': palette['text'], 'text_color': palette['text'],
                      'highlight_color': palette['selection'], 'highlighted_text_color': palette['text'],
                      'link_color': palette['link'], 'link_visited_color': palette['link'],
                      'tooltip_base_color': palette['surface'], 'tooltip_text_color': palette['text']}
    if kwin:
        official_palette = configparser.ConfigParser()
        with (SHARE.parent.parent / 'lxqt/palettes' / (name + '.conf')).open(encoding='utf-8') as stream:
            official_palette.read_file(stream)
        palette_values.update(official_palette['Palette'])
    general = {'theme': name.lower() if kwin else name, 'icon_theme': icons, 'palette_override': 'true'}
    options = {'General': general, 'Qt': {'style': 'Kokage', 'font': f'"{ui_font},9.75,-1,5,50,0,0,0,0,0"'},
               'Palette': palette_values}
    if defaults or not files[0].exists() or not kwin:
        general['single_click_activate'] = 'false'
        options['Screensaver'] = {'lock_command': '/usr/bin/kokage-lock'}
    ini(files[0], options)
    notifications = config / 'lxqt/notifications.conf'
    if kwin and (defaults or not notifications.exists()):
        # Cards appear under the top bar on the right, as designed (not over the dock).
        ini(notifications, {'General': {'placement': 'top-right', 'width': 360, 'spacing': 8}})
    if defaults or not files[1].exists() or not kwin:
        ini(files[1], {'General': {'panels': 'panel1,panel2'},
            'panel1': {'plugins':('brand,spacer,desktopswitch,statusnotifier,tray,volume,worldclock,showdesktop' if kwin else 'desktopswitch,spacer,statusnotifier,tray,volume,worldclock,showdesktop'),
                'position':'Top','desktop':0,'panelSize':tokens['panel']['height'] if kwin else 32,'iconSize':tokens['panel']['trayIcon'] if kwin else 18,'width':100,'width-percent':'true','reserve-space':'true'},
            'panel2': {'plugins':'fancymenu,quicklaunch,taskbar','position':'Bottom','desktop':0,
                'panelSize':52,'iconSize':32,'width':1,'width-percent':'false','alignment':'Center','reserve-space':'true'},
            'fancymenu': {'type':'fancymenu','ownIcon':'true','icon':f'/usr/share/icons/{name}/24x24/apps/start-here-kokage.svg' if kwin else '/usr/share/kokage/azure/logo.svg',
                'showText':'false','filterClear':'true','categoriesAtRight':'true','buttonsAtTop':'false','favorites\\size':4,'favorites\\1\\desktopFile':'/usr/share/applications/kokage-files.desktop','favorites\\2\\desktopFile':'/usr/share/applications/qterminal.desktop','favorites\\3\\desktopFile':'/usr/share/applications/kokage-control.desktop','favorites\\4\\desktopFile':'/usr/share/applications/kokage-diagnostics.desktop'},
            'quicklaunch': {'type':'quicklaunch','alignment':'Left','apps\\size':3,'apps\\1\\desktop':'/usr/share/applications/kokage-files.desktop','apps\\2\\desktop':'/usr/share/applications/qterminal.desktop','apps\\3\\desktop':'/usr/share/applications/kokage-control.desktop'},
            'taskbar': {'type':'taskbar','buttonWidth':48,'buttonStyle':'Icon','groupingEnabled':'true'},
            'desktopswitch': {'type':'desktopswitch'}, 'spacer':{'type':'spacer','expand':'true'},
            'statusnotifier':{'type':'statusnotifier','alignment':'Right'},'tray':{'type':'tray','alignment':'Right'},
            'volume':{'type':'volume','device':0},
            # Top bar clock as designed: "12월 7일 (월) 오후 9:37" (Qt format, Korean locale).
            'worldclock':{'type':'worldclock','alignment':'Right','useAdvancedManualFormat':'true' if kwin else 'false',
                'customFormat':"M'월' d'일' (ddd) AP h:mm",'showTooltip':'true'},
            # Brand chip on the left of the top bar; opens 시스템 정보. Static text, no polling.
            'brand':{'type':'customcommand','alignment':'Left','command':'printf 코카게','runWithBash':'true','repeat':'false',
                'icon':f'/usr/share/icons/{name}/24x24/apps/start-here-kokage.svg','text':'%1','maxWidth':120,
                'click':'kokage-control --page system'},
            'showdesktop':{'type':'showdesktop','alignment':'Right'}})
        # Include installed Essentials in the same existing panel/menu. No new app shell.
        browser=Path('/usr/share/applications/firefox-esr.desktop')
        notes=Path('/usr/share/applications/kokage-notes.desktop')
        if browser.exists() and notes.exists():
            ini(files[1], {'fancymenu': {'favorites\\size':6,
                'favorites\\5\\desktopFile':str(browser),'favorites\\6\\desktopFile':str(notes)},
                'quicklaunch': {'apps\\size':5,'apps\\4\\desktop':str(browser),'apps\\5\\desktop':str(notes)}})
        # Resolve upstream desktop IDs instead of adding duplicate app launchers.
        extra=[]
        for executable in ('qalculate-qt','screengrab'):
            for desktop in Path('/usr/share/applications').glob('*.desktop'):
                command=next((line[5:].split()[0] for line in desktop.read_text(encoding='utf-8').splitlines() if line.startswith('Exec=')), '')
                if Path(command).name==executable:
                    extra.append(desktop);break
        if len(extra)==2 and browser.exists() and notes.exists():
            ini(files[1], {'fancymenu':{'favorites\\size':8,'favorites\\7\\desktopFile':str(extra[0]),'favorites\\8\\desktopFile':str(extra[1])}})
    else:
        panel = configparser.ConfigParser(interpolation=None, strict=False)
        panel.read(files[1], encoding='utf-8')
        previous_icon = panel.get('fancymenu', 'icon', fallback='')
        if previous_icon in ('/usr/share/kokage/azure/logo.svg', *(
                f'/usr/share/icons/Kokage-Azure-{v}/24x24/apps/start-here-kokage.svg' for v in ('Dark', 'Light'))):
            ini(files[1], {'fancymenu': {'icon': f'/usr/share/icons/{name}/24x24/apps/start-here-kokage.svg'}})
    if not kwin:
        ET.register_namespace('', namespace)
        theme = tree.getroot().find(f'{{{namespace}}}theme')
        if theme is None:
            raise RuntimeError('Openbox theme section missing; original config backup retained')
        for key, value in (('name', name + ('-HiDPI' if scale == 2 else '')), ('titleLayout', 'LIMC')):
            item = theme.find(f'{{{namespace}}}{key}')
            if item is None:
                item = ET.SubElement(theme, f'{{{namespace}}}{key}')
            item.text = value
        for font in theme.findall(f'{{{namespace}}}font'):
            for key, value in (('name', 'Pretendard Variable'), ('size', str(10*scale))):
                item = font.find(f'{{{namespace}}}{key}')
                if item is not None:
                    item.text = value
        atomic(files[2], ET.tostring(tree.getroot(), encoding='unicode'))
    wallpaper = f'/usr/share/backgrounds/kokage-azure/azure-{variant}.png'
    first_desktop = defaults or not files[3].exists() or not kwin
    ini(files[3], {'Desktop': {'WallpaperMode': 'zoom', 'Wallpaper': wallpaper, 'BgColor': palette['window'],
                              'DesktopFont': f'"{ui_font},9.75,-1,5,50,0,0,0,0,0"',
                              'FgColor': palette['desktop_text'], 'ShadowColor': palette['desktop_shadow']}})
    if first_desktop:
        ini(files[3], {'Desktop': {'ShowHome': 'false', 'ShowTrash': 'false', 'ShowComputer': 'false', 'ShowMounts': 'false'}})
    if defaults:
        # Files as designed: breadcrumb path bar, tab bar only with 2+ tabs, details view.
        ini(files[3], {'Window': {'ShowMenuBar':'false','AlwaysShowTabs':'false','ShowTabClose':'true','PathBarButtons':'true','LastWindowWidth':960,'LastWindowHeight':600,'SplitterPos':200,
                                  'SidePaneMode':'places'},
                       # Columns as designed: name, type, size, modified (hide created/deleted/owner/group).
                       'FolderView': {'Mode':'detailed','BigIconSize':48,'SmallIconSize':20,'SidePaneIconSize':20,'HiddenColumns':'4, 5, 6, 7'},
                       'System': {'SuCommand':''},
                       'Behavior': {'UseTrash':'true','ConfirmDelete':'true','SingleClick':'false'},
                       'Volume': {'AutoRun':'false'},
                       'Thumbnail': {'ShowThumbnails':'true','MaxThumbnailFileSize':4096,'ThumbnailLocalFilesOnly':'true'}})
    ini(files[4], {'Settings': {'gtk-theme-name': name, 'gtk-icon-theme-name': icons,
                               'gtk-font-name': ui_font + ' 9.75', 'gtk-application-prefer-dark-theme': int(variant == 'dark'),
                               'gtk-xft-antialias': 1, 'gtk-xft-hintstyle': 'hintslight'}})
    ini(files[5], {'General': {'colorScheme': 'KokageAzure'+variant.title(), 'fontFamily': mono_font, 'fontSize': 10,
                               # No thick accent frame around a single terminal.
                               'HighlightCurrentTerminal': 'false'}})
    # FeatherPad owns its editor palette. Never restart unsaved documents.
    ini(files[7], {'General': {'darkColorScheme': 'true' if variant=='dark' else 'false'}})
    if explicit_scale:
        if kwin:
            atomic(files[8], f'{int(96 * scale)}\n')
        else:
            ini(files[8], {'Environment': {'QT_SCALE_FACTOR': scale, 'GDK_SCALE': scale}})
    if kwin:
        from azure_kwin import apply as apply_kwin
        if theme_settings is not None:
            atomic(classicui, theme_settings)
        apply_kwin(config, variant, defaults, SHARE, ini, tokens['type'])
        # Kokage 노트(KWrite) editor colours follow the Azure variant.
        ini(config / 'kwriterc', {'KTextEditor Renderer': {'Auto Color Theme Selection': 'false',
                                                           'Color Theme': 'Kokage Azure ' + variant.title()},
                                  'General': {'Show welcome view for new window': 'false'},
                                  # KColorSchemeManager in KWrite otherwise keeps its own light chrome.
                                  'UiSettings': {'ColorScheme': 'KokageAzure' + variant.title()}})
    atomic(files[6], json.dumps({'variant': variant, 'scale': scale,
        'engine': 'LXQt/KWin/Breeze/GTK3; no theme daemon' if kwin else 'LXQt Fusion/Openbox/GTK3; no daemon'}))
    if backup:
        # Preserve applied snapshots so restore can detect later manual edits.
        for index, path in enumerate(active_files):
            shutil.copyfile(path, backup / (str(index)+'.applied'))
    if not defaults and os.environ.get('DISPLAY'):
        for command in ((['dbus-send','--session','--type=method_call','--dest=org.kde.KWin','/KWin','org.kde.KWin.reconfigure'] if kwin else ['openbox', '--reconfigure']),
                        ['pcmanfm-qt', '--profile=lxqt', '--set-wallpaper', wallpaper, '--wallpaper-mode=zoom']):
            try:
                subprocess.run(command, timeout=5, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                print('일부 구성요소는 다음 로그인에 적용됩니다.')


def restore(home):
    backups = sorted((home / '.local/state/kokage/azure-backup').glob('*/manifest.json'))
    if not backups:
        raise RuntimeError('복구할 백업이 없습니다.')
    backup = backups[-1].parent
    manifest = json.loads(backups[-1].read_text(encoding='utf-8'))
    # Check every file before mutating any file.
    for index, relative in enumerate(manifest):
        current = home / relative
        from system_profiles import kwin_runtime
        expected=(backup / (str(index)+'.applied')).read_bytes()
        actual=current.read_bytes() if current.exists() else None
        same=(kwin_runtime(actual)[0]==kwin_runtime(expected)[0]) if current.name=='kwinrc' else actual==expected
        if not current.exists() or not same:
            raise RuntimeError('적용 후 수정된 설정이 있습니다. 백업을 확인해 수동 복구하세요.')
    for relative, saved in manifest.items():
        current = home / relative
        if saved is None:
            from system_profiles import restore_bytes
            retained=restore_bytes('kwinrc',None,current.read_bytes()) if current.name=='kwinrc' else None
            if retained:atomic(current,retained.decode('utf-8'))
            else:current.unlink()
        else:
            data=(backup / saved).read_bytes()
            if current.name=='kwinrc':
                from system_profiles import restore_bytes
                data=restore_bytes('kwinrc',data,current.read_bytes())
            atomic(current, data.decode('utf-8'))
    print('이전 설정 복구 완료. 로그아웃 후 다시 로그인하세요.')


def main():
    parser = argparse.ArgumentParser(description='Kokage Azure Light/Dark 정적 테마 전환')
    parser.add_argument('variant', choices=('light', 'dark', 'restore'))
    parser.add_argument('--scale', type=float, choices=(1, 1.25, 1.5, 2), help='전체 적용은 재로그인; 기존 LXQt DPI 설정과 중복 적용하지 마세요')
    parser.add_argument('--install-defaults', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.scale is not None and args.scale.is_integer():
        args.scale = int(args.scale)
    if args.install_defaults and os.geteuid() != 0:
        parser.error('builder defaults require root')
    home = Path('/etc/skel') if args.install_defaults else Path.home()
    if args.variant == 'restore':
        restore(home)
    else:
        apply(args.variant, home, args.install_defaults, args.scale)
        print(f'Azure {args.variant.title()} 적용. GTK 앱은 재실행하고 HiDPI는 디스플레이 설정에서 조정하세요.')


if __name__ == '__main__':
    main()
