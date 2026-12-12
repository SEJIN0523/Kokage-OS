#!/usr/bin/python3
"""Apply static upstream LXQt/Openbox/GTK settings; no resident theme engine."""
import argparse
import configparser
from contextlib import contextmanager
import fcntl
import io
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

SHARE = Path('/usr/share/kokage/azure')


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', newline='\n', delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(content)
        os.chmod(temporary, 0o600)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def ini(path, updates):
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
            if value.strip() not in ("default", "default-dark") and not value.strip().startswith("Kokage-"):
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


FAMILIES = {'azure': 'Azure', 'sakura': 'Sakura', 'forest': 'Forest', 'mist': 'Mist',
            'sunset': 'Sunset', 'mono': 'Mono', 'heritage': 'Heritage',
            'lumen': 'Lumen', 'shizuku': 'Shizuku'}


def family_colors(family, variant):
    themes = json.loads((SHARE.parent / 'design/kokage-themes.json').read_bytes())
    entry = next(item for item in themes['families'] if item['id'] == family)
    return entry['variants'][variant]['colors']


PINNED_DEFAULT = ('kokage-files', 'firefox-esr', 'qterminal', 'kokage-notes', 'kokage-control')
FAVORITE_EXTRA = ('kokage-capture', 'qalculate-qt', 'kokage-diagnostics', 'lximage-qt', 'qpdfview')


def two_panel_layout(path):
    """True only for the earlier Kokage top bar + bottom dock, never a user layout."""
    panel = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        panel.read(path, encoding='utf-8')
    except (OSError, configparser.Error):
        return False
    return (panel.get('General', 'panels', fallback='').replace(' ', '') == 'panel1,panel2'
            and panel.get('panel2', 'plugins', fallback='').replace(' ', '') == 'fancymenu,quicklaunch,taskbar'
            and panel.get('panel1', 'position', fallback='') == 'Top')


def notification_layout_is_old(path):
    notify = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        notify.read(path, encoding='utf-8')
    except (OSError, configparser.Error):
        return False
    return notify.get('General', 'placement', fallback='') == 'top-right' and notify.get('General', 'width', fallback='') == '360'


def pinned_launchers(path):
    """Desktop files pinned in an existing quick launch, in order."""
    panel = configparser.ConfigParser(interpolation=None, strict=False)
    panel.optionxform = str
    try:
        panel.read(path, encoding='utf-8')
    except (OSError, configparser.Error):
        return []
    if not panel.has_section('quicklaunch'):
        return []
    count = panel.getint('quicklaunch', 'apps\\size', fallback=0)
    found = []
    for index in range(1, count + 1):
        value = panel.get('quicklaunch', f'apps\\{index}\\desktop', fallback='')
        if value and Path(value).exists() and value not in found:
            found.append(value)
    return found


def desktop_for(executable):
    """Upstream desktop ID for an executable (IDs differ between packages)."""
    applications = Path('/usr/share/applications')
    direct = applications / f'{executable}.desktop'
    if direct.exists():
        return str(direct)
    for desktop in sorted(applications.glob('*.desktop')):
        try:
            lines = desktop.read_text(encoding='utf-8').splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        command = next((line[5:].split()[0] for line in lines if line.startswith('Exec=') and line[5:].split()), '')
        if Path(command).name == executable and not any(line.strip() in ('NoDisplay=true', 'Hidden=true') for line in lines):
            return str(desktop)
    return None


# Kokage 1.0.4 top bar: brand + open windows as text on the left, status as text
# on the right. Launchers live in the start menu favourites (pinned apps kept).
TOP_BAR_PLUGINS = 'fancymenu,quicklaunch,taskbar,statusnotifier,tray,volume,battery,worldclock'
# Words always shown, in this order; other open apps follow them.
PINNED_TOP = ('kokage-files', 'qterminal', 'firefox-esr')
TOP_BAR_HEIGHT = 34
TOP_BAR_ICON = 18
# The 1.0.0–1.0.3 single taskbar; recognised so it moves to the top bar once.
OLD_SINGLE_BAR = 'fancymenu,quicklaunch,taskbar,statusnotifier,tray,bluetooth,volume,worldclock,showdesktop'


# Every plugin a 1.0.0–1.0.3 Kokage single bar could hold (the ISO's skel bar and the
# azure bar). People moved that bar or dropped items (an empty quick launch, say); it is
# still the old bar as long as it holds nothing else. 'battery' marks the new top bar.
OLD_BAR_PLUGINS = frozenset(OLD_SINGLE_BAR.split(',')) | {'desktopswitch', 'mount'}


def old_single_bar(path):
    panel = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        panel.read(path, encoding='utf-8')
    except (OSError, configparser.Error):
        return False
    plugins = {p.strip() for p in panel.get('panel1', 'plugins', fallback='').split(',') if p.strip()}
    return (panel.get('General', 'panels', fallback='').replace(' ', '') == 'panel1'
            and {'fancymenu', 'taskbar'} <= plugins <= OLD_BAR_PLUGINS)


def taskbar_layout(name, tokens, pinned=()):
    applications = Path('/usr/share/applications')
    pinned = list(pinned) or [desktop for desktop in map(desktop_for, PINNED_TOP) if desktop]
    bar = tokens['panel']
    sections = {
        'General': {'panels': 'panel1'},
        'panel1': {'plugins': TOP_BAR_PLUGINS,
                   'position': 'Top', 'desktop': 0, 'panelSize': TOP_BAR_HEIGHT, 'iconSize': TOP_BAR_ICON,
                   'lineCount': 1, 'width': 100, 'width-percent': 'true', 'alignment': 'Center',
                   'reserve-space': 'true', 'hidable': 'false', 'visible-margin': 'true',
                   'animation-duration': 0, 'show-delay': 0, 'lockPanel': 'false'},
        'fancymenu': {'type': 'fancymenu', 'alignment': 'Left', 'ownIcon': 'true',
                      # One brand mark for every theme: a theme switch never rewrites
                      # panel.conf (LXQt plugins reload when it changes on disk).
                      'icon': '/usr/share/icons/Kokage-Azure-Light/24x24/apps/start-here-kokage.svg',
                      'showText': 'false', 'filterClear': 'true', 'categoriesAtRight': 'true', 'buttonsAtTop': 'false'},
        'quicklaunch': {'type': 'quicklaunch', 'alignment': 'Left', 'apps\\size': len(pinned)},
        # Icon-only buttons with one button per application. Pinned applications
        # that are running are shown on their pinned launcher instead (Kokage
        # style, inside lxqt-panel), so an application never appears twice.
        # Open windows as words ("파일 · 메모장 · 브라우저"); the Kokage style draws the
        # app name with an underline under the current one.
        'taskbar': {'type': 'taskbar', 'alignment': 'Left', 'buttonStyle': 'Text', 'buttonWidth': 76,
                    'groupingEnabled': 'true', 'showGroupOnHover': 'false', 'closeOnMiddleClick': 'false',
                    'raiseOnCurrentDesktop': 'true', 'showOnlyOneDesktopTasks': 'false', 'iconByClass': 'true'},
        'statusnotifier': {'type': 'statusnotifier', 'alignment': 'Right'},
        'tray': {'type': 'tray', 'alignment': 'Right'},
        # Battery as text: "78% · 6.1W · 5시간 12분" (a short script on the panel's timer).
        'battery': {'type': 'customcommand', 'alignment': 'Right', 'command': 'kokage-battery-status', 'runWithBash': 'false',
                    'repeat': 'true', 'repeatTimer': 30, 'icon': '', 'text': '%1', 'maxWidth': 320,
                    'tooltip': '배터리 · 전원', 'click': 'kokage-control --page power'},
        'volume': {'type': 'volume', 'alignment': 'Right', 'device': 0},
        # One line, like the design: "12월 7일 (월) 오전 11:04".
        'worldclock': {'type': 'worldclock', 'alignment': 'Right', 'useAdvancedManualFormat': 'true',
                       'customFormat': "M'월' d'일' (ddd) AP h:mm", 'showTooltip': 'true'},
    }
    for index, desktop in enumerate(pinned, 1):
        sections['quicklaunch'][f'apps\\{index}\\desktop'] = desktop
    # Start menu favourites: the pinned apps plus the everyday tools.
    favorites = list(pinned)
    for app in FAVORITE_EXTRA:
        desktop = desktop_for(app)
        if desktop and desktop not in favorites:
            favorites.append(desktop)
    sections['fancymenu']['favorites\\size'] = len(favorites)
    for index, desktop in enumerate(favorites, 1):
        sections['fancymenu'][f'favorites\\{index}\\desktopFile'] = desktop
    return sections


def ini_replace(path, sections):
    """Write a whole LXQt panel layout (stale plugin sections must not linger)."""
    import io
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    for section, values in sections.items():
        config.add_section(section)
        for key, value in values.items():
            config.set(section, key, str(value))
    stream = io.StringIO()
    config.write(stream, space_around_delimiters=False)
    atomic(path, stream.getvalue())


def session_scale(scale, explicit):
    """Scale of the running X session: the new choice, else Xft.dpi, else the stored one."""
    if explicit:
        return float(scale)
    try:
        out = subprocess.run(['xrdb', '-query'], capture_output=True, text=True, timeout=3).stdout
        for line in out.splitlines():
            if line.startswith('Xft.dpi:'):
                return max(1.0, float(line.split(':', 1)[1]) / 96)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return float(scale or 1)


COLLECTIONS = ('lumen', 'shizuku')
WALLS = tuple(f'{family}-{mode}' for family in COLLECTIONS for mode in ('light', 'dark'))


def wallpaper_plan(home, family, variant, policy, defaults):
    """Keep external PCManFM changes and distinguish pinning from auto-follow."""
    marker = home / '.config/kokage/azure.json'
    conf = home / '.config/pcmanfm-qt/lxqt/settings.conf'
    state = json.loads(marker.read_bytes()) if marker.exists() and not defaults else {}
    settings = configparser.ConfigParser(interpolation=None, strict=False)
    if conf.exists() and not defaults:
        settings.read(conf, encoding='utf-8')
    current = settings.get('Desktop', 'Wallpaper', fallback='')
    mode = settings.get('Desktop', 'WallpaperMode', fallback='zoom')
    preserve = policy == 'preserve'
    if policy is None or preserve:
        policy = state.get('wallpaper_policy', 'auto')
        old = state.get('wallpaper_applied')
        stock = {f'/usr/share/backgrounds/kokage/{x}-{v}.png' for x in FAMILIES for v in ('dark', 'light')}
        stock.update(f'/usr/share/backgrounds/kokage-azure/azure-{v}.png' for v in ('light', 'dark'))
        if (current and ((old and current != old) or (not old and current not in stock))) or (
                settings.has_option('Desktop', 'WallpaperMode') and mode != state.get('wallpaper_mode', 'zoom')):
            policy = 'keep'
    if policy == 'keep' or (preserve and current):
        return policy, current, mode
    if policy not in ('auto', *WALLS):
        raise ValueError('Unknown wallpaper policy')
    key = f'{family}-{variant}' if policy == 'auto' else policy
    target = f'backgrounds/kokage/{key}.png'
    if policy == 'auto' and (family == 'azure' or not (SHARE.parent.parent / target).is_file()):
        target = f'backgrounds/kokage-azure/azure-{variant}.png'
    if (key in WALLS and not (SHARE.parent.parent / f'backgrounds/kokage/{key}.png').is_file()):
        raise FileNotFoundError(key)
    return policy, '/usr/share/' + target, 'zoom'


# LXQt 2.1 treats a positive width with width-percent=false as logical
# pixels, not a content-size hint. AlignmentCenter is the integer 0.
DOCK_GEOMETRY = {'width':40, 'width-percent':'true', 'alignment':0}


def repair_studio_dock(path, previous):
    """Repair only the original Studio split, never an arbitrary second bar."""
    if not previous or not path.is_file():
        return None
    panel = configparser.ConfigParser(interpolation=None, strict=False)
    panel.read(path, encoding='utf-8')
    def value(section,key):
        return panel.get(section,key,fallback='').replace(' ','').lower()
    original = {'plugins':'quicklaunch,taskbar', 'width':'1', 'width-percent':'false',
                'position':'bottom','panelsize':'62','iconsize':'26'}
    if value('General','panels') != 'panel1,panel2' or value('panel2','alignment') not in ('center','0'):
        return None
    if all(value('panel2',key)==expected for key,expected in original.items()):
        return {'panel2':dict(DOCK_GEOMETRY)}
    return None


def split_panel(config):
    """Explicit opt-in. Retain all user and plugin settings, including pinned order."""
    panel = configparser.ConfigParser(interpolation=None, strict=False)
    panel.optionxform = str
    panel.read(config, encoding='utf-8')
    bars = panel.get('General', 'panels', fallback='').replace(' ', '')
    if bars != 'panel1' or panel.has_section('panel2'):
        raise ValueError('사용자 패널 구성은 유지합니다. 기본 단일 패널에서 적용하세요.')
    plugins = [v.strip() for v in panel.get('panel1','plugins',fallback='').split(',')]
    if not {'quicklaunch', 'taskbar'}.issubset(plugins):
        raise ValueError('빠른 실행과 작업 표시줄이 필요합니다.')
    top = ','.join(v for v in plugins if v not in ('quicklaunch','taskbar'))
    if not top:
        raise ValueError('상단 패널에 남길 플러그인이 없습니다.')
    previous = {section: {k: panel.get(section, k, fallback=None) for k in keys}
                for section, keys in (('General', ['panels']),
                                      ('panel1', ['plugins','position','panelSize','iconSize']),
                                      ('taskbar', ['buttonStyle','buttonWidth']))}
    return {'General': {'panels':'panel1,panel2'},
            'panel1': {'plugins':top, 'position':'Top', 'panelSize':38, 'iconSize':18},
            'panel2': {'plugins':'quicklaunch,taskbar', 'position':'Bottom', **DOCK_GEOMETRY,
                          'panelSize':62, 'iconSize':26,
                          'desktop':0, 'reserve-space':'true', 'lineCount':1},
            'taskbar': {'buttonStyle':'Icon', 'buttonWidth':48}}, previous


def join_panel(path, previous):
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    config.read(path, encoding='utf-8')
    if not previous or config.get('General', 'panels', fallback='').replace(' ', '') != 'panel1,panel2':
        raise ValueError('이 도구가 분리한 패널만 복구할 수 있습니다.')
    old = previous['panel1']['plugins'].split(',')
    expected = [p.strip() for p in old if p.strip() not in ('quicklaunch', 'taskbar')]
    if (config.get('panel1', 'plugins').replace(' ', '').split(',') != expected or
            config.get('panel2', 'plugins').replace(' ', '') != 'quicklaunch,taskbar'):
        raise ValueError('플러그인 구성이 변경되어 패널을 유지합니다.')
    config.remove_section('panel2')
    for section in ('General', 'panel1', 'taskbar'):
        for key, value in previous[section].items():
            if value is None:
                config.remove_option(section, key)
            else:
                config.set(section, key, value)
    return {name:dict(config[name]) for name in config.sections()}


STUDIO_STYLES = ('classic', 'line', 'ink', 'pearl')
MANAGED_SETTINGS = {
    'lxqt/lxqt.conf', 'lxqt/panel.conf', 'openbox/rc.xml',
    'pcmanfm-qt/lxqt/settings.conf', 'gtk-3.0/settings.ini', 'qterminal.org/qterminal.ini',
    'kokage/azure.json', 'featherpad/fp.conf', 'kokage/xft-dpi', 'lxqt/session.conf',
    'kdeglobals', 'kwinrc', 'breezerc', 'kwriterc', 'fcitx5/conf/classicui.conf',
    'lxqt/notifications.conf',
    'plasmarc', 'kscreenlockerrc', 'plasma-org.kde.plasma.desktop-appletsrc',
    'plasma-workspace/env/kokage-scale.sh',
}


def check_path(home, path):
    relative = path.relative_to(home)
    if '..' in relative.parts or any(parent.is_symlink()
            for parent in (path, *path.parents) if parent != home and parent.is_relative_to(home)):
        raise ValueError(f'설정 또는 백업 경로를 확인하세요: {relative}')


def write_snapshot(path, data):
    if data is None:
        path.unlink(missing_ok=True)
    else:
        atomic(path, data.decode('utf-8'))


@contextmanager
def change_settings(home, paths, defaults=False, studio=None):
    for path in paths:
        if not defaults:
            check_path(home, path)
            if path.exists() and not path.is_file():
                raise ValueError(f'설정 파일 유형을 확인하세요: {path.name}')
    if defaults:
        yield
        return
    backup = home / '.local/state/kokage/azure-backup' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    check_path(home, backup)
    backup.mkdir(parents=True, mode=0o700)
    original = {path: path.read_bytes() if path.exists() else None for path in paths}
    manifest = {}
    for index, (path, data) in enumerate(original.items()):
        manifest[str(path.relative_to(home))] = str(index) if data is not None else None
        if data is not None:
            write_snapshot(backup / str(index), data)
    # Publish only complete, recoverable snapshots.
    try:
        yield
        for index, path in enumerate(paths):
            if path.exists():
                write_snapshot(backup / (str(index)+'.applied'), path.read_bytes())
        if studio is not None:
            atomic(backup / 'studio-applied', studio)
        atomic(backup / 'manifest.json', json.dumps(manifest))
    except Exception:
        for path, data in original.items():
            if (path.read_bytes() if path.exists() else None) != data:
                write_snapshot(path, data)
        atomic(backup / 'failed.json', json.dumps(manifest))
        raise


def apply(variant, home, defaults=False, scale=None, backend=None, family=None, wallpaper_policy=None, dock=False, preview=False, studio=None):
    if scale in (1.25, 1.5, 1.75) and not (backend == 'kwin' or (backend is None and (SHARE.parent/'kwin-session').exists())):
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
    if family is None:
        # Keep the family the user chose; only the light/dark mode changes.
        marker = home / '.config/kokage/azure.json'
        try:
            family = json.loads(marker.read_text()).get('theme', 'azure') if marker.exists() else 'azure'
        except (OSError, ValueError):
            family = 'azure'
    family = family if family in FAMILIES else 'azure'
    if not kwin:
        family = 'azure'
    policy, wallpaper, wall_mode = wallpaper_plan(home, family, variant, wallpaper_policy, defaults)
    panel_path = home / '.config/lxqt/panel.conf'
    marker = home / '.config/kokage/azure.json'
    stored = json.loads(marker.read_bytes()) if not defaults and marker.exists() else {}
    stored.pop('collections_preview', None)
    if preview:
        stored['collections_preview'] = True
    old_layout = stored.get('prior_panel')
    layout = None
    if kwin and dock:
        if dock == 'off':
            layout = join_panel(panel_path, old_layout)
            old_layout = None
        else:
            layout, old_layout = split_panel(panel_path)
    elif kwin and not defaults:
        layout = repair_studio_dock(panel_path,old_layout)
    title = FAMILIES[family]
    name = f'Kokage-{title}-' + variant.title()
    official = SHARE.parent / 'design/kokage-tokens.json'
    tokens = json.loads(official.read_bytes()) if kwin else {}
    ui_font = tokens['type']['ui']['family'] if kwin else 'Pretendard Variable'
    mono_font = tokens['type']['mono']['family'] if kwin else 'JetBrains Mono'
    icons = name if kwin else 'Kokage-Azure'
    selected = studio if studio is not None else stored.get('studio', 'classic')
    if selected not in STUDIO_STYLES:
        raise ValueError('알 수 없는 Studio 아이콘입니다.')
    if kwin and selected != 'classic':
        root = SHARE.parent.parent / 'icons'
        icons = f'{name}-{selected}'
        shared = root / f'Kokage-Studio-{selected}-{variant.title()}'
        required = ('apps/system-file-manager', 'apps/web-browser', 'apps/utilities-terminal',
                    'apps/preferences-system', 'apps/camera-photo', 'apps/accessories-text-editor',
                    'places/folder', 'actions/edit-find')
        if not (root/icons/'index.theme').is_file() or any(
                not (shared / f'scalable/{asset}.svg').is_file() for asset in required):
            raise FileNotFoundError('Studio 아이콘 패키지가 완전하지 않습니다.')
    if kwin and studio is not None:
        stored['studio'] = selected
        stored['studio_choice'] = selected
    config = home / '.config'
    if (kwin and studio is not None and not defaults and not explicit_scale and layout is None
            and wallpaper_policy == 'preserve' and stored.get('theme') == family and stored.get('variant') == variant):
        lxqt, kde, gtk = (config / name for name in ('lxqt/lxqt.conf', 'kdeglobals', 'gtk-3.0/settings.ini'))
        with change_settings(home, [lxqt, kde, gtk, marker], studio=studio):
            ini(lxqt, {'General': {'icon_theme': icons}})
            ini(kde, {'Icons': {'Theme': icons}})
            ini(gtk, {'Settings': {'gtk-icon-theme-name': icons}})
            atomic(marker, json.dumps({**stored, 'wallpaper_policy': policy, 'wallpaper_applied': wallpaper,
                                      'wallpaper_mode': wall_mode}))
        return
    if kwin:
        colors = family_colors(family, variant) if family != 'azure' else tokens['themes']['azure'][variant]
        # Desktop icon labels sit on the wallpaper: strong contrast plus a real shadow.
        palette = dict(colors, desktop_text='#FFFFFF' if variant == 'dark' else colors['text'],
                       desktop_shadow='#000000' if variant == 'dark' else '#FFFFFF')
    else:
        palette = json.loads((SHARE / 'palettes.json').read_bytes())[variant]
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
    if kwin:
        files.append(config / 'lxqt/notifications.conf')
    active_files=[path for index,path in enumerate(files) if not (kwin and index==2)]
    if not kwin:
        theme_source = files[2] if files[2].exists() else Path('/etc/xdg/openbox/rc.xml')
        tree = ET.parse(theme_source)
        namespace = 'http://openbox.org/3.4/rc'
        if tree.getroot().find(f'{{{namespace}}}theme') is None:
            raise RuntimeError('Openbox theme section missing; no settings changed')
    with change_settings(home, active_files, defaults, studio):
        palette_values = {'window_color': palette['window'], 'base_color': palette['surface'],
                          'window_text_color': palette['text'], 'text_color': palette['text'],
                          'highlight_color': palette['selection'], 'highlighted_text_color': palette['text'],
                          'link_color': palette['link'], 'link_visited_color': palette['link'],
                          'tooltip_base_color': palette['surface'], 'tooltip_text_color': palette['text']}
        if kwin:
            official_palette = configparser.ConfigParser()
            with (SHARE.parent.parent / 'lxqt/palettes' / ((name if (SHARE.parent.parent / 'lxqt/palettes' / (name + '.conf')).exists() else 'Kokage-Azure-' + variant.title()) + '.conf')).open(encoding='utf-8') as stream:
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
        if kwin and (defaults or not notifications.exists() or notification_layout_is_old(notifications)
                     or old_single_bar(files[1])):
            # Cards stack under the top bar at the top right, below the clock.
            ini(notifications, {'General': {'placement': 'top-right', 'width': 380, 'spacing': 8,
                                            'unattendedMaxNum': 20}})
        if layout is not None:
            ini_replace(files[1], layout) if dock == "off" else ini(files[1], layout)
        elif kwin and (defaults or not files[1].exists() or (not preview and (two_panel_layout(files[1]) or old_single_bar(files[1])))):
            # One Windows-like taskbar along the bottom edge replaces the top bar and
            # the dock. Pinned launchers keep their order across the migration.
            ini_replace(files[1], taskbar_layout(name, tokens, () if old_single_bar(files[1]) else pinned_launchers(files[1])))
        elif defaults or not files[1].exists() or not kwin:
            ini(files[1], {'General': {'panels': 'panel1,panel2'},
                'panel1': {'plugins':'desktopswitch,spacer,statusnotifier,tray,volume,worldclock,showdesktop',
                    'position':'Top','desktop':0,'panelSize':32,'iconSize':18,'width':100,'width-percent':'true','reserve-space':'true'},
                'panel2': {'plugins':'fancymenu,quicklaunch,taskbar','position':'Bottom','desktop':0,
                    'panelSize':52,'iconSize':32,'width':1,'width-percent':'false','alignment':'Center','reserve-space':'true'},
                'fancymenu': {'type':'fancymenu','ownIcon':'true','icon':'/usr/share/kokage/azure/logo.svg',
                    'showText':'false','filterClear':'true','categoriesAtRight':'true','buttonsAtTop':'false'},
                'quicklaunch': {'type':'quicklaunch','alignment':'Left','apps\\size':3,'apps\\1\\desktop':'/usr/share/applications/kokage-files.desktop','apps\\2\\desktop':'/usr/share/applications/qterminal.desktop','apps\\3\\desktop':'/usr/share/applications/kokage-control.desktop'},
                'taskbar': {'type':'taskbar','buttonWidth':48,'buttonStyle':'Icon','groupingEnabled':'true'},
                'desktopswitch': {'type':'desktopswitch'}, 'spacer':{'type':'spacer','expand':'true'},
                'statusnotifier':{'type':'statusnotifier','alignment':'Right'},'tray':{'type':'tray','alignment':'Right'},
                'volume':{'type':'volume','device':0},
                'worldclock':{'type':'worldclock','alignment':'Right','useAdvancedManualFormat':'false','showTooltip':'true'},
                'showdesktop':{'type':'showdesktop','alignment':'Right'}})
        else:
            panel = configparser.ConfigParser(interpolation=None, strict=False)
            panel.read(files[1], encoding='utf-8')
            previous_icon = panel.get('fancymenu', 'icon', fallback='')
            if not preview and previous_icon in ('/usr/share/kokage/azure/logo.svg', '/usr/share/icons/Kokage-Azure-Dark/24x24/apps/start-here-kokage.svg'):
                ini(files[1], {'fancymenu': {'icon': '/usr/share/icons/Kokage-Azure-Light/24x24/apps/start-here-kokage.svg'}})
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
        first_desktop = defaults or not files[3].exists() or not kwin
        ini(files[3], {'Desktop': {**({} if policy == 'keep' else {'WallpaperMode': wall_mode, 'Wallpaper': wallpaper}), 'BgColor': palette['window'],
                                  'DesktopFont': f'"{ui_font},9.75,-1,5,50,0,0,0,0,0"',
                                  'FgColor': palette['desktop_text'], 'ShadowColor': palette['desktop_shadow']}})
        if first_desktop:
            ini(files[3], {'Desktop': {'ShowHome': 'false', 'ShowTrash': 'false', 'ShowComputer': 'false', 'ShowMounts': 'false'}})
        if defaults:
            # Files as designed: breadcrumb path bar, tab bar only with 2+ tabs, details view.
            ini(files[3], {'Window': {'ShowMenuBar':'false','AlwaysShowTabs':'false','ShowTabClose':'true','PathBarButtons':'true','LastWindowWidth':960,'LastWindowHeight':600,'SplitterPos':200,
                                      'SidePaneMode':'places'},
                           # Columns as designed: name, type, size, modified (hide created/deleted/owner/group).
                           'FolderView': {'Mode':'detailed','BigIconSize':72,'SmallIconSize':24,'SidePaneIconSize':20,'HiddenColumns':'4, 5, 6, 7'},
                           'System': {'SuCommand':'', **({'Terminal': 'qterminal', 'Archiver': 'lxqt-archiver'} if defaults else {})},
                           'Behavior': {'UseTrash':'true','ConfirmDelete':'true','SingleClick':'false'},
                           'Volume': {'AutoRun':'false'},
                           'Thumbnail': {'ShowThumbnails':'true','MaxThumbnailFileSize':4096,'ThumbnailLocalFilesOnly':'true'}})
        ini(files[4], {'Settings': {'gtk-theme-name': name, 'gtk-icon-theme-name': icons,
                                   'gtk-font-name': ui_font + ' 9.75', 'gtk-application-prefer-dark-theme': int(variant == 'dark'),
                                   'gtk-xft-antialias': 1, 'gtk-xft-hintstyle': 'hintslight',
                                   # 제목 줄을 직접 그리는 앱(Firefox 등)에 최소화·최대화·닫기 버튼을 표시한다.
                                   'gtk-decoration-layout': 'icon:minimize,maximize,close'}})
        # Terminal body is always dark (light mode too); a scheme the user picked is kept.
        terminal = configparser.ConfigParser(interpolation=None, strict=False)
        terminal.optionxform = str
        try:
            terminal.read(files[5], encoding='utf-8')
        except (OSError, configparser.Error):
            pass
        chosen = terminal.get('General', 'colorScheme', fallback='')
        scheme = f'Kokage{title}Dark' if not chosen or chosen.startswith('Kokage') else chosen
        ini(files[5], {'General': {'colorScheme': scheme, 'fontFamily': mono_font, 'fontSize': 11,
                                   # No accent frame around a single terminal (QTerminal's key is camelCase).
                                   'highlightCurrentTerminal': 'false'}})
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
            apply_kwin(config, variant, defaults, SHARE, ini, tokens['type'], title, session_scale(scale, explicit_scale))
            if selected != 'classic':
                ini(config / 'kdeglobals', {'Icons': {'Theme': icons}})
            # Kokage 노트(KWrite) editor colours follow the Azure variant.
            ini(config / 'kwriterc', {'KTextEditor Renderer': {'Auto Color Theme Selection': 'false',
                                                               'Color Theme': f'Kokage {title} ' + variant.title()},
                                      'General': {'Show welcome view for new window': 'false'},
                                      # KColorSchemeManager in KWrite otherwise keeps its own light chrome.
                                      'UiSettings': {'ColorScheme': f'Kokage{title}' + variant.title()}})
        atomic(files[6], json.dumps({**stored, 'variant': variant, 'theme': family, 'scale': scale,
            'prior_panel': old_layout,
            'wallpaper_policy': policy, 'wallpaper_applied': wallpaper, 'wallpaper_mode': wall_mode,
            'engine': 'LXQt/KWin/Breeze/GTK3; no theme daemon' if kwin else 'LXQt Fusion/Openbox/GTK3; no daemon'}))
    if not defaults and os.environ.get('DISPLAY'):
        live = []
        if kwin:
            # KWin's decoration palette and KDE apps watch kdeglobals through
            # KConfig change notifications; a plain file write sends none.
            live = [['gdbus', 'emit', '--session', '--object-path', '/kdeglobals', '--signal', 'org.kde.kconfig.notify.ConfigChanged',
                     "{'General': [b'ColorScheme'], 'WM': [b'activeBackground', b'inactiveBackground'], 'Colors:Window': [b'BackgroundNormal']}"],
                    ['dbus-send', '--session', '--type=signal', '/KGlobalSettings', 'org.kde.KGlobalSettings.notifyChange', 'int32:0', 'int32:0'],
                    # KWrite's editor colours (taken if this KTextEditor watches its config).
                    ['gdbus', 'emit', '--session', '--object-path', '/kwriterc', '--signal', 'org.kde.kconfig.notify.ConfigChanged',
                     "{'KTextEditor Renderer': [b'Color Theme'], 'UiSettings': [b'ColorScheme']}"]]
            # Input method colours (classicui) without restarting fcitx5.
            if theme_settings is not None:
                live.append(['fcitx5-remote', '-r'])
        for command in (*live, ['dbus-send','--session','--type=method_call','--dest=org.kde.KWin','/KWin','org.kde.KWin.reconfigure'] if kwin else ['openbox', '--reconfigure'],
                        ['pcmanfm-qt', '--profile=lxqt', '--set-wallpaper', wallpaper, '--wallpaper-mode=zoom']):
            if command[0] == 'pcmanfm-qt' and (policy == 'keep' or wallpaper_policy == 'preserve'):
                continue
            try:
                subprocess.run(command, timeout=5, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                print('일부 구성요소는 다음 로그인에 적용됩니다.')


def restore(home, studio_only=False):
    from system_profiles import preference_bytes, restore_bytes

    backups = home / '.local/state/kokage/azure-backup'
    check_path(home, backups)
    manifests = sorted(backups.glob('*/manifest.json'))
    if not manifests:
        raise RuntimeError('복구할 백업이 없습니다.')
    manifest_path = manifests[-1]
    backup = manifest_path.parent
    check_path(home, manifest_path)
    studio_record = backup / 'studio-applied'
    check_path(home, studio_record)
    if studio_only and not studio_record.is_file():
        raise RuntimeError('마지막 설정 변경이 Studio 적용이 아니어서 복원하지 않았습니다.')
    manifest = json.loads(manifest_path.read_bytes())
    allowed = {f'.config/{name}' for name in MANAGED_SETTINGS}
    if not isinstance(manifest, dict) or not manifest or not manifest.keys() <= allowed:
        raise ValueError('복구 백업의 대상 목록이 올바르지 않습니다.')
    changes = {}
    for index, (relative, saved) in enumerate(manifest.items()):
        current = home / relative
        snapshot = backup / (str(index)+'.applied')
        check_path(home, current)
        check_path(home, snapshot)
        if saved not in (None, str(index)):
            raise ValueError('복구 백업의 파일 이름이 올바르지 않습니다.')
        if not snapshot.exists() and not current.exists() and saved is None:
            continue
        if not current.is_file() or not snapshot.is_file():
            raise RuntimeError(f'설정 파일이 변경되었습니다: {current.name}')
        expected, actual = snapshot.read_bytes(), current.read_bytes()
        if preference_bytes(current.name, actual) != preference_bytes(current.name, expected):
            raise RuntimeError(f'적용 후 수정된 설정이 있어 복원하지 않았습니다: {current.name}')
        old = None
        if saved is not None:
            original = backup / saved
            check_path(home, original)
            old = original.read_bytes()
        restored = restore_bytes(current.name, old, actual)
        if restored is not None:
            restored.decode('utf-8')
        changes[current] = (actual, restored)
    written = []
    try:
        for current, (actual, restored) in changes.items():
            if actual != restored:
                write_snapshot(current, restored)
                written.append(current)
        manifest_path.rename(backup / 'restored.json')
    except Exception:
        for current in reversed(written):
            write_snapshot(current, changes[current][0])
        raise
    print('이전 설정 복구 완료. 로그아웃 후 다시 로그인하세요.')


def main():
    parser = argparse.ArgumentParser(description='Kokage Azure Light/Dark 정적 테마 전환')
    parser.add_argument('variant', choices=('light', 'dark', 'restore'))
    parser.add_argument('--scale', type=float, choices=(1, 1.25, 1.5, 1.75, 2), help='전체 적용은 재로그인; 기존 LXQt DPI 설정과 중복 적용하지 마세요')
    parser.add_argument('--wallpaper', choices=('auto', 'keep', 'preserve', *WALLS), help='테마 배경 연결 또는 고정')
    parser.add_argument('--dock', choices=('on','off'), help='하단 독 분리 또는 복원 (다시 로그인)')
    parser.add_argument('--theme', choices=tuple(FAMILIES), help='테마 패밀리 (생략하면 지금 테마 유지)')
    parser.add_argument('--install-defaults', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--studio', choices=('classic','line','ink','pearl'))
    parser.add_argument('--studio-only', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.scale is not None and args.scale.is_integer():
        args.scale = int(args.scale)
    if args.install_defaults and os.geteuid() != 0:
        parser.error('builder defaults require root')
    home = Path('/etc/skel') if args.install_defaults else Path.home()
    if args.install_defaults:
        if args.variant == 'restore':
            parser.error('builder defaults have no user backup')
        apply(args.variant, home, True, args.scale, family=args.theme, wallpaper_policy=args.wallpaper,
              dock=args.dock, studio=args.studio)
        return
    lock = home / '.local/state/kokage/appearance.lock'
    check_path(home, lock)
    lock.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR, 0o600), 'r+') as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        if args.variant == 'restore':
            restore(home, args.studio_only)
        else:
            apply(args.variant, home, args.install_defaults, args.scale, family=args.theme, wallpaper_policy=args.wallpaper, dock=args.dock, studio=args.studio)
            print('적용했습니다. 열린 Kokage·LXQt 앱은 바로 바뀌고, Firefox 같은 GTK 앱과 터미널 글자 색은 다시 열면 바뀝니다.')


if __name__ == '__main__':
    main()
