"""Original static Azure vector/config assets; upstream engines remain unchanged."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'config/includes.chroot'


def write(path, text):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8', newline='\n')


palettes = {
    'light': {'window': '#F3F7FC', 'surface': '#FFFFFF', 'text': '#192B4B', 'muted': '#52647C',
              'border': '#D7E3F0', 'selection': '#DCEBFA', 'link': '#245C9D', 'focus': '#245C9D',
              'desktop_text': '#192B4B', 'desktop_shadow': '#F3F7FC'},
    'dark': {'window': '#0B1020', 'surface': '#141D30', 'text': '#EAF2FC', 'muted': '#A8B9D1',
             'border': '#2B3B54', 'selection': '#253D60', 'link': '#82B9F4', 'focus': '#82B9F4',
             'desktop_text': '#EAF2FC', 'desktop_shadow': '#0B1020'}}
write('usr/share/kokage/azure/palettes.json', json.dumps(palettes, indent=2)+'\n')
logo = '<path d="M12 8h9v17L40 8h12L30 28l23 28H41L21 31v25h-9z" fill="#5195E1"/><path d="M21 25L40 8h12L30 28z" fill="#A8D0EF"/>'
write('usr/share/kokage/azure/logo.svg', f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{logo}</svg>\n')
for variant, p in palettes.items():
    name = 'Kokage-Azure-' + variant.title()
    dark = variant == 'dark'
    gradient_start = '#192B4B' if dark else '#DCEBFA'
    gradient_end = '#0B1020' if dark else '#F3F7FC'
    # Abstract light crossing a quiet field. No third-party imagery or characters.
    wallpaper = f'''<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 3840 2160">
<defs><linearGradient id="field" x2="1" y2="1"><stop stop-color="{gradient_start}"/><stop offset="1" stop-color="{gradient_end}"/></linearGradient><linearGradient id="light"><stop stop-color="#5195E1" stop-opacity=".4"/><stop offset="1" stop-color="#A8D0EF" stop-opacity=".03"/></linearGradient></defs>
<rect width="3840" height="2160" fill="url(#field)"/>
<path d="M1800 0C1300 740 2100 1100 3840 1220V1760C1900 1530 900 1040 1440 0Z" fill="url(#light)"/>
<path d="M0 1840C1050 1250 2230 1980 3840 1400V2160H0Z" fill="{p['window']}" opacity=".8"/>
<path d="M1610 0C1100 900 2100 1340 3840 1490" fill="none" stroke="#5195E1" stroke-opacity=".3" stroke-width="2"/>
<circle cx="3120" cy="470" r="210" fill="#A8D0EF" opacity="{'.035' if dark else '.2'}"/>
</svg>\n'''
    write(f'usr/share/backgrounds/kokage-azure/azure-{variant}.svg', wallpaper)
    panel = f'''/* Kokage original Azure {variant}; no blur or animation. */
LXQtPanel #BackgroundWidget {{ background: {p['surface']}; color: {p['text']}; border-top: 1px solid {p['border']}; }}
Plugin {{ padding: 2px; }}
QToolButton {{ color: {p['text']}; border: 1px solid transparent; border-radius: 5px; padding: 4px 8px; }}
QToolButton:hover, QToolButton:checked {{ background: {p['selection']}; border-color: {p['focus']}; }}
#FancyMenu {{ qproperty-icon: url(/usr/share/kokage/azure/logo.svg); font-weight: bold; }}
#TaskBar QToolButton {{ text-align: left; }}
#TaskBar QToolButton[urgent="true"] {{ border-color: #5195E1; }}
QMenu {{ background: {p['surface']}; color: {p['text']}; border: 1px solid {p['border']}; padding: 5px; }}
QMenu::item:selected {{ background: {p['selection']}; color: {p['text']}; }}
'''
    write(f'usr/share/lxqt/themes/{name}/lxqt-panel.qss', panel)
    write(f'usr/share/lxqt/themes/{name}/lxqt-notificationd.qss', f'Notification {{ background: {p["surface"]}; color: {p["text"]}; border: 1px solid {p["border"]}; border-radius: 6px; }}\n')
    write(f'usr/share/lxqt/themes/{name}/lxqt-runner.qss', f'QDialog {{ background: {p["surface"]}; color: {p["text"]}; }}\n')
    write(f'usr/share/lxqt/themes/{name}/mainmenu.svg', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{logo}</svg>\n')
    write(f'usr/share/lxqt/themes/{name}/preview.svg', f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180"><rect width="320" height="180" fill="{p["window"]}"/><rect x="30" y="30" width="260" height="100" rx="6" fill="{p["surface"]}"/><rect y="150" width="320" height="30" fill="{p["selection"]}"/></svg>\n')
    gtk = f'''/* Original Kokage Azure {variant}, GTK 3, static CSS. */
@define-color theme_bg_color {p['window']};
@define-color theme_fg_color {p['text']};
@define-color theme_base_color {p['surface']};
@define-color theme_text_color {p['text']};
@define-color theme_selected_bg_color {p['selection']};
@define-color theme_selected_fg_color {p['text']};
@define-color insensitive_fg_color {p['muted']};
* {{ -GtkWidget-focus-line-width: 2; -GtkWidget-focus-padding: 2; outline-color: {p['focus']}; outline-width: 2px; outline-style: solid; outline-offset: -2px; }}
window, dialog, .background {{ background-color: {p['window']}; color: {p['text']}; }}
headerbar, toolbar, menubar {{ background: {p['surface']}; color: {p['text']}; padding: 6px; border-bottom: 1px solid {p['border']}; box-shadow: none; }}
label {{ color: inherit; }}
button {{ background-image: none; background-color: {p['surface']}; color: {p['text']}; border: 1px solid {p['border']}; border-radius: 5px; padding: 7px 12px; box-shadow: none; text-shadow: none; }}
button:hover, button:checked {{ background-color: {p['selection']}; border-color: {p['focus']}; }}
button:focus, entry:focus {{ border-color: {p['focus']}; }}
button:disabled, entry:disabled {{ color: {p['muted']}; }}
entry, textview, treeview, list, iconview {{ background-color: {p['surface']}; color: {p['text']}; border-radius: 4px; }}
entry {{ padding: 7px; border: 1px solid {p['border']}; }}
selection, *:selected, row:selected {{ background-color: {p['selection']}; color: {p['text']}; }}
menu, popover {{ background-color: {p['surface']}; color: {p['text']}; padding: 5px; border: 1px solid {p['border']}; }}
menuitem {{ padding: 7px 12px; }}
menuitem:hover {{ background-color: {p['selection']}; }}
scrollbar {{ background: {p['window']}; }}
scrollbar slider {{ background: {p['muted']}; border-radius: 5px; min-width: 7px; min-height: 7px; }}
tooltip {{ background: {p['surface']}; color: {p['text']}; border: 1px solid {p['border']}; }}
check, radio {{ background: {p['surface']}; border: 1px solid {p['muted']}; min-width: 16px; min-height: 16px; }}
check:checked, radio:checked {{ background: {p['selection']}; color: {p['text']}; border-color: {p['focus']}; }}
progressbar trough {{ background: {p['selection']}; }}
progressbar progress {{ background: #5195E1; }}
separator {{ background: {p['border']}; min-width: 1px; min-height: 1px; }}
'''
    write(f'usr/share/themes/{name}/gtk-3.0/gtk.css', gtk)
    write(f'usr/share/themes/{name}/index.theme', f'[Desktop Entry]\nType=X-GNOME-Metatheme\nName={name}\n[X-GNOME-Metatheme]\nGtkTheme={name}\nIconTheme=Kokage-Azure\n')
    ob = f'''# Kokage original Azure {variant}; Openbox native decoration.
border.width: 1
padding.width: 8
padding.height: 5
window.handle.width: 0
window.client.padding.width: 0
window.active.border.color: {p['focus']}
window.inactive.border.color: {p['border']}
window.active.title.bg: flat solid
window.active.title.bg.color: {p['surface']}
window.active.label.bg: parentrelative
window.active.label.text.color: {p['text']}
window.active.label.text.font: shadow=n
window.inactive.title.bg: flat solid
window.inactive.title.bg.color: {p['window']}
window.inactive.label.bg: parentrelative
window.inactive.label.text.color: {p['muted']}
window.label.text.justify: left
window.active.button.unpressed.bg: parentrelative
window.active.button.unpressed.image.color: {p['text']}
window.active.button.pressed.bg: flat solid
window.active.button.pressed.bg.color: {p['selection']}
window.active.button.pressed.image.color: {p['text']}
window.active.button.hover.bg: flat solid
window.active.button.hover.bg.color: {p['selection']}
window.active.button.hover.image.color: {p['text']}
window.inactive.button.unpressed.bg: parentrelative
window.inactive.button.unpressed.image.color: {p['muted']}
menu.border.color: {p['border']}
menu.border.width: 1
menu.title.bg: flat solid
menu.title.bg.color: {p['surface']}
menu.title.text.color: {p['text']}
menu.items.bg: flat solid
menu.items.bg.color: {p['surface']}
menu.items.text.color: {p['text']}
menu.items.disabled.text.color: {p['muted']}
menu.items.active.bg: flat solid
menu.items.active.bg.color: {p['selection']}
menu.items.active.text.color: {p['text']}
menu.overlap.x: 0
menu.overlap.y: 0
osd.bg: flat solid
osd.bg.color: {p['surface']}
osd.label.text.color: {p['text']}
'''
    write(f'usr/share/themes/{name}/openbox-3/themerc', ob)
    for button, bits in {'close': [0x41,0x22,0x14,0x08,0x14,0x22,0x41], 'iconify': [0,0,0,0,0,0x7f,0],
                         'max': [0x7f,0x41,0x41,0x41,0x41,0x41,0x7f], 'desk': [0x08,0x1c,0x3e,0x08,0x08,0x08,0]}.items():
        write(f'usr/share/themes/{name}/openbox-3/{button}.xbm', '#define glyph_width 7\n#define glyph_height 7\nstatic unsigned char glyph_bits[] = {'+', '.join(hex(value) for value in bits)+'};\n')
    hidpi_name = name + '-HiDPI'
    write(f'usr/share/themes/{hidpi_name}/openbox-3/themerc', ob.replace('border.width: 1', 'border.width: 2').replace('padding.width: 8', 'padding.width: 12').replace('padding.height: 5', 'padding.height: 8'))
    for button in ('close', 'iconify', 'max', 'desk'):
        original = (ROOT / f'usr/share/themes/{name}/openbox-3/{button}.xbm').read_text()
        import re
        rows = [int(value,16) for value in re.findall(r'0x[0-9a-f]+', original)]
        scaled = []
        for row in rows:
            wide = sum(3 << (2*bit) for bit in range(7) if row & (1 << bit))
            scaled.extend([wide & 255, wide >> 8] * 2)
        write(f'usr/share/themes/{hidpi_name}/openbox-3/{button}.xbm', '#define glyph_width 14\n#define glyph_height 14\nstatic unsigned char glyph_bits[] = {'+', '.join(hex(value) for value in scaled)+'};\n')
    colors = ([p['window'], '#D45B70', '#639A80', '#A88546', '#5195E1', '#A482C5', '#579CAE', p['text']] if dark else
              [p['text'], '#9B233F', '#286348', '#785C24', '#245C9D', '#71498E', '#236775', p['text']])
    terminal = f'[General]\nDescription=Kokage Azure {variant.title()}\nOpacity=1\n[Background]\nColor='+','.join(str(int(p['window'][i:i+2],16)) for i in (1,3,5))+'\n[Foreground]\nColor='+','.join(str(int(p['text'][i:i+2],16)) for i in (1,3,5))+'\n'
    for index, color in enumerate(colors):
        rgb = ','.join(str(int(color[i:i+2],16)) for i in (1,3,5))
        terminal += f'[Color{index}]\nColor={rgb}\n[Color{index}Intense]\nColor={rgb}\n'
    write(f'usr/share/qtermwidget6/color-schemes/KokageAzure{variant.title()}.colorscheme', terminal)
    write(f'usr/share/applications/kokage-azure-{variant}.desktop', f'[Desktop Entry]\nType=Application\nName=Azure {variant.title()}\nName[ko]=Azure {variant.title()} 테마\nExec=kokage-azure {variant}\nIcon=preferences-desktop-theme\nCategories=Settings;DesktopSettings;\nTerminal=false\n')

folder = '<path d="M6 18a5 5 0 0 1 5-5h16l7 7h19a5 5 0 0 1 5 5v25a5 5 0 0 1-5 5H11a5 5 0 0 1-5-5z" fill="#5195E1" stroke="#192B4B" stroke-width="2"/><path d="M8 27h48v6H8z" fill="#A8D0EF"/>'
icons = {
    'places/folder': folder,
    'places/folder-documents': folder+'<path d="M22 39h20m-20 7h15" stroke="white" stroke-width="3"/>',
    'places/folder-download': folder+'<path d="M32 35v15m-6-6 6 6 6-6" fill="none" stroke="white" stroke-width="3"/>',
    'places/folder-publicshare': folder+'<path d="M24 46a6 6 0 1 1 12 0m-17 7c0-10 26-10 26 0" fill="none" stroke="white" stroke-width="3"/>',
    'places/folder-videos': folder+'<path d="m27 36 15 9-15 9z" fill="white"/>',
    'places/folder-templates': folder+'<path d="M23 36h18v17H23zM27 41h10m-10 6h10" fill="none" stroke="white" stroke-width="2"/>',
    'places/folder-music': folder+'<path d="M29 50V37l13-2v12m-13-7 13-2" fill="none" stroke="white" stroke-width="3"/><ellipse cx="25" cy="50" rx="5" ry="3" fill="white"/><ellipse cx="38" cy="47" rx="5" ry="3" fill="white"/>',
    'places/folder-pictures': folder+'<path d="m19 49 9-12 7 8 6-6 7 10z" fill="white"/>',
    'places/user-home': '<path d="m5 29 27-23 27 23-5 6-5-4v25H15V31l-5 4z" fill="#5195E1" stroke="#192B4B" stroke-width="2"/><path d="M26 38h12v18H26z" fill="#A8D0EF"/>',
    'places/user-desktop': '<rect x="6" y="10" width="52" height="35" rx="4" fill="#192B4B"/><rect x="11" y="15" width="42" height="25" fill="#5195E1"/><path d="M26 46h12v7h10v4H16v-4h10z" fill="#A8D0EF"/>',
    'places/user-trash': '<path d="M16 19h32l-3 37H19z" fill="#5195E1" stroke="#192B4B" stroke-width="2"/><path d="M12 15h40M25 8h14v7M26 26v22m12-22v22" fill="none" stroke="#192B4B" stroke-width="3"/>',
    'apps/start-here': logo,
    'apps/utilities-terminal': '<rect x="5" y="9" width="54" height="46" rx="5" fill="#192B4B" stroke="#5195E1" stroke-width="2"/><path d="m16 22 10 10-10 10m17 0h14" fill="none" stroke="#A8D0EF" stroke-width="4"/>',
    'devices/computer': '<rect x="6" y="10" width="52" height="35" rx="4" fill="#192B4B"/><rect x="11" y="15" width="42" height="25" fill="#5195E1"/><path d="M26 46h12v7h10v4H16v-4h10z" fill="#A8D0EF"/>'}
contexts = ['places', 'apps', 'devices']
index = '[Icon Theme]\nName=Kokage Azure\nComment=Original scalable accents with Breeze fallback\nInherits=breeze,hicolor\nDirectories='+','.join('scalable/'+item for item in contexts)+'\n'
for context in contexts:
    index += f'\n[scalable/{context}]\nSize=48\nMinSize=16\nMaxSize=512\nType=Scalable\nContext={'Applications' if context == 'apps' else context.title()}\n'
write('usr/share/icons/Kokage-Azure/index.theme', index)
for name, content in icons.items():
    write('usr/share/icons/Kokage-Azure/scalable/'+name+'.svg', f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{content}</svg>\n')
write('usr/share/lightdm/lightdm-gtk-greeter.conf.d/50-kokage-azure.conf', '''[greeter]
background=/usr/share/backgrounds/kokage-azure/azure-dark.png
theme-name=Kokage-Azure-Dark
icon-theme-name=Kokage-Azure
font-name=Noto Sans CJK KR 11
default-user-image=/usr/share/kokage/azure/logo.svg
position=50%,center 50%,center
indicators=~session;~a11y;~spacer;~clock;~power
clock-format=%a %H:%M
xft-antialias=true
xft-hintstyle=hintslight
''')
write('usr/share/kokage/azure/ASSETS.txt', 'Original Kokage geometric vector artwork and static theme configuration.\nPalette: KOKAGE_MASTER_PLAN.md. No third-party character/logo/artwork assets.\nUses installed LXQt/Fusion, Openbox and GTK3 engines; icon fallback remains Breeze.\nProject license applies to original assets; upstream package notices remain in /usr/share/doc.\n')
print('Generated Azure Light/Dark static vector themes')
