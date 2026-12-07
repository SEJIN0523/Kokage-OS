"""Generate original Kokage design system and native desktop resources."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
T=json.loads((ROOT/'design/azure.tokens.json').read_text(encoding='utf-8'))
DEST=ROOT/'config/includes.chroot'
def write(path,text):
    target=DEST/path; target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(text,encoding='utf-8',newline='\n')
def svg(body,size=24):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24">{body}</svg>\n'
logos={
'01-zephyr': '<path d="M3 13C7 3 16 3 22 6C16 6 14 11 8 12C14 13 18 10 21 9C18 18 8 22 2 17C7 18 12 15 14 13C10 15 6 15 3 13Z" fill="#5195E1"/><path d="M4 12C8 7 13 6 18 6C13 8 11 11 4 12Z" fill="#A8D0EF"/>',
'02-canopy': '<path d="M2 12C2 5 10 2 18 4L23 6C15 5 13 12 5 13C12 17 15 10 22 10C20 19 12 23 5 18C10 20 15 16 16 14C9 17 4 16 2 12Z" fill="#5195E1"/><path d="M3 10C6 6 11 5 16 5C11 7 9 10 3 10Z" fill="#A8D0EF"/>',
'03-current': '<path d="M2 10C6 3 15 2 22 7C14 5 13 12 5 13L2 10ZM3 16C10 18 13 10 22 11C20 19 10 23 3 16Z" fill="#5195E1"/><path d="M7 12C13 11 14 7 20 7C15 8 14 14 7 15Z" fill="#A8D0EF"/>'}
for key,body in logos.items(): write(f'usr/share/kokage/azure/candidates/{key}.svg',svg(body))
logo='<g transform="translate(1 4) scale(.5)"><path d="M2 24 C10 5 28 9 40 2 C35 17 19 20 2 24Z" fill="#5195E1" /><path d="M7 28 C16 21 29 24 36 16 C30 27 20 28 7 28Z" fill="#8AB9E8" /></g>'
logos['03-current']=logo
write('usr/share/kokage/azure/logo.svg',svg(logo))
write('usr/share/icons/Kokage-Azure/scalable/apps/window-close.svg',svg('<path d="m7 7 10 10m0-10L7 17" fill="none" stroke="#778DA8" stroke-width="1.7" stroke-linecap="round"/>'))
write('usr/share/kokage/azure/logo-login-1x.svg',svg(logo,80))
write('usr/share/kokage/azure/logo-login-2x.svg',svg(logo,160))
write('usr/share/kokage/azure/avatar-placeholder.svg',svg('<rect width="24" height="24" fill="none"/>',80))
write('usr/share/kokage/azure/design-tokens.json',json.dumps(T,indent=2)+'\n')
def tile(color,mark,outline=False):
    bg=f'<rect x="2" y="2" width="20" height="20" rx="5" fill="{color}"/>'
    if outline: bg=f'<rect x="2.75" y="2.75" width="18.5" height="18.5" rx="4.25" fill="none" stroke="{color}" stroke-width="1.5"/>'
    return bg+f'<g fill="none" stroke="{ "#192B4B" if not outline else color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{mark}</g>'
marks={
'image-x-generic':('mint','<rect x="5" y="6" width="14" height="12" rx="2"/><path d="m6 16 4-5 4 4 3-3 2 4"/><circle cx="15" cy="9" r="1"/>'),
'application-pdf':('sand','<path d="M7 4h7l4 4v12H7Zm7 0v5h4M10 13h5m-5 3h4"/>'),
'package-x-generic':('violet','<path d="m5 8 7-4 7 4v9l-7 4-7-4Zm0 0 7 4 7-4m-7 4v9"/>'),
'system-file-manager':('azure','<path d="M6 8h5l2 2h5v7H6Z"/><path d="M6 12h12"/>'),
'utilities-terminal':('slate','<path d="m7 8 4 4-4 4m6 0h4"/>'),
'preferences-system':('slate','<path d="m10 5-1 2-2-1-2 3 1 2-1 2 2 3 2-1 1 2h4l1-2 2 1 2-3-1-2 1-2-2-3-2 1-1-2Z"/><circle cx="12" cy="11" r="2.5"/>'),
'kokage-diagnostics':('mint','<path d="M5 13h3l2-5 4 9 2-5h3"/>'),
'preferences-desktop-theme':('violet','<circle cx="12" cy="12" r="6"/><path d="M12 6v12"/>'),
'preferences-system-network':('mint','<path d="M5 9a11 11 0 0 1 14 0M8 12a6 6 0 0 1 8 0m-5 3a2 2 0 0 1 2 0"/><circle cx="12" cy="18" r=".4"/>'),
'multimedia-volume-control':('coral','<path d="m6 10 4-3v10l-4-3H4v-4Zm8-1q4 3 0 6m2-9q7 6 0 12"/>'),
'preferences-desktop-display':('azure','<rect x="5" y="6" width="14" height="10" rx="1"/><path d="M12 16v3m-4 0h8"/>'),
'system-shutdown':('coral','<path d="M12 5v7m-4-5a7 7 0 1 0 8 0"/>'),
'accessories-text-editor':('sand','<path d="M7 5h7l3 3v11H7Zm7 0v4h3M10 12h4m-4 3h4"/>')}
marks.update({
'kokage-keyboard':('slate','<rect x="4" y="7" width="16" height="11" rx="2"/><path d="M7 10h1m3 0h1m3 0h1M7 13h1m3 0h1m3 0h1m-9 3h10"/>'),
'kokage-locale':('mint','<circle cx="12" cy="12" r="7"/><ellipse cx="12" cy="12" rx="3" ry="7"/><path d="M5 12h14"/>'),
'kokage-brightness':('sand','<circle cx="12" cy="12" r="3"/><path d="M12 4v2m0 12v2M4 12h2m12 0h2M6 6l1.5 1.5m9 9L18 18M6 18l1.5-1.5m9-9L18 6"/>'),
'kokage-session':('slate','<rect x="5" y="5" width="10" height="10" rx="1"/><path d="M9 18h10V9m-8 4 4-4m-3 0h3v3"/>'),
'kokage-notifications':('coral','<path d="M6 16h12l-2-3v-3a4 4 0 0 0-8 0v3Zm4 3h4m-2-15v2"/>'),
'kokage-power':('mint','<rect x="4" y="7" width="15" height="10" rx="2"/><path d="M20 10v4m-8-6-3 5h4l-2 3"/>')})
marks.update({
'accessories-calculator':('sand','<rect x="6" y="4" width="12" height="16" rx="2"/><path d="M9 8h6m-6 4h1m4 0h1m-6 4h1m4 0h1"/>'),
'camera-photo':('mint','<path d="M4 8h4l2-3h4l2 3h4v11H4Z"/><circle cx="12" cy="13" r="3"/>'),
'video-player':('coral','<rect x="4" y="5" width="16" height="14" rx="2"/><path d="m10 9 6 3-6 3Z"/>'),
'bluetooth':('slate','<path d="M12 4v16l5-5L7 7m0 10L17 7l-5-3"/>')})
icons={}
for name,(color,mark) in marks.items():
    icons[name]=tile(T['semantic'][color],mark)
    write(f'usr/share/kokage/azure/icon-candidates/outline-{name}.svg',svg(tile(T['semantic'][color],mark,True)))
aliases={'qterminal':'utilities-terminal','pcmanfm-qt':'system-file-manager','lxqt-config':'preferences-system','preferences-desktop':'preferences-system','preferences-desktop-keyboard':'preferences-system','lxqt-config-appearance':'preferences-desktop-theme','network-manager':'preferences-system-network','pavucontrol-qt':'multimedia-volume-control'}
for name,target in aliases.items(): icons[name]=icons[target]
for name,target in {'applications-graphics':'image-x-generic','applications-utilities':'accessories-text-editor',
    'applications-system':'preferences-system','applications-office':'application-pdf',
    'applications-multimedia':'multimedia-volume-control','applications-internet':'kokage-locale',
    'applications-other':'preferences-system','applications-development':'utilities-terminal',
    'applications-science':'kokage-diagnostics','preferences-desktop-peripherals':'preferences-system'}.items():
    icons[name]=icons[target]
for alias,target in {'qalculate-qt':'accessories-calculator','qalculate':'accessories-calculator',
    'screengrab':'camera-photo','mpv':'video-player','synaptic':'package-x-generic',
    'blueman':'bluetooth','blueman-manager':'bluetooth'}.items():icons[alias]=icons[target]
icons['start-here']=logo
for name,body in icons.items(): write(f'usr/share/icons/Kokage-Azure/scalable/apps/{name}.svg',svg(body))
folder='<path d="M3 6h7l2 3h9v10H3Z" fill="#5195E1"/><path d="M3 10h18v3H3Z" fill="#A8D0EF"/>'
for name in ['folder','folder-documents','folder-download','folder-publicshare','folder-videos','folder-templates','folder-music','folder-pictures']:
    symbol={'folder-documents':'<path d="M9 14h6m-6 3h4"/>','folder-download':'<path d="M12 12v6m-3-3 3 3 3-3"/>','folder-pictures':'<path d="m7 17 4-4 3 3 2-2 2 3"/>','folder-videos':'<path d="m10 12 6 3-6 3Z"/>','folder-music':'<path d="M11 17v-4l5-1v4m-7 1h2m3-1h2"/>'}.get(name,'')
    write(f'usr/share/icons/Kokage-Azure/scalable/places/{name}.svg',svg(folder+f'<g fill="none" stroke="#192B4B" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">{symbol}</g>'))
write('usr/share/icons/Kokage-Azure/scalable/devices/computer.svg',svg(icons['preferences-desktop-display']))
for name,body in [('user-home',tile('#72B3A0','<path d="m5 11 7-6 7 6m-12-1v8h10v-8m-7 8v-5h4v5"/>')),('user-desktop',icons['preferences-desktop-display']),('user-trash',tile('#8295AE','<path d="M7 8h10l-1 11H8ZM6 6h12m-8-2h4M10 11v5m4-5v5"/>'))]: write(f'usr/share/icons/Kokage-Azure/scalable/places/{name}.svg',svg(body))
for variant,p in T['palettes'].items():
    name='Kokage-Azure-'+variant.title()
    write(f'usr/share/lxqt/themes/{name}/mainmenu.svg',svg(logo))
    # Selected Azure reference: three low-frequency waves, no oversized logo.
    dark=variant=='dark'; bg='#0B1020' if dark else '#F3F7FC'
    a='#172F4C' if dark else '#E4EFF9'; b='#204265' if dark else '#D4E6F6'; c='#2F5A80' if dark else '#BAD6EF'
    wallpaper=f'<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1600" viewBox="0 0 2560 1600"><rect width="2560" height="1600" fill="{bg}"/><path d="M0 1130C610 750 1270 1450 2560 770V1600H0Z" fill="{a}"/><path d="M0 1320C880 840 1440 1660 2560 1040V1600H0Z" fill="{b}"/><path d="M0 1490C900 1100 1770 1690 2560 1270V1600H0Z" fill="{c}" opacity=".55"/></svg>\n'
    write(f'usr/share/backgrounds/kokage-azure/azure-{variant}.svg',wallpaper)
    lock=wallpaper.replace('</svg>',f'<g transform="translate(1236 300) scale(3.67)">{logo}</g></svg>')
    write(f'usr/share/kokage/azure/lock-{variant}.svg',lock)
    qss=f"""/* Token-generated native LXQt; no blur, timers or compositor. */
LXQtPanel #BackgroundWidget {{background:{p['surface']};color:{p['text']};border:1px solid {p['border']};border-radius:12px;}}
Plugin {{padding:2px;}}
QToolButton {{color:{p['text']};border:0;border-radius:6px;padding:5px;}}
QToolButton:hover,QToolButton:checked {{background:{p['selection']};}}
#FancyMenu {{qproperty-icon:url(mainmenu.svg);}}
LXQtPanel[objectName=\"LXQtPanel panel1\"] #BackgroundWidget {{border-radius:0;border-top:0;border-left:0;border-right:0;}}
#TaskBar QToolButton:checked {{border-bottom:2px solid #5195E1;}}
#TopLevelFancyMenu {{min-height:380px;max-height:440px;background:{p['surface']};color:{p['text']};border:1px solid {p['border']};padding:12px;}}
#TopLevelFancyMenu QLineEdit {{background:{p['window']};color:{p['text']};border:1px solid {p['border']};border-radius:6px;padding:8px;min-height:20px;}}
#TopLevelFancyMenu QTreeView,#TopLevelFancyMenu QListView {{background:{p['surface']};color:{p['text']};border:0;outline:0;}}
#TopLevelFancyMenu QAbstractItemView::item {{padding:6px;border:0;}}
#TopLevelFancyMenu QAbstractItemView::item:selected {{background:{p['selection']};color:{p['text']};border-radius:5px;}}
QMenu {{background:{p['surface']};color:{p['text']};border:1px solid {p['border']};padding:6px;}}
QMenu::item {{padding:7px 16px;}}
QMenu::item:selected {{background:{p['selection']};}}
QTabBar::tab {{padding:7px 12px;min-width:72px;}}
"""
    write(f'usr/share/lxqt/themes/{name}/lxqt-panel.qss',qss)
    write(f'usr/share/lxqt/themes/{name}/lxqt-notificationd.qss', f'''Notification {{background:{p['surface']};color:{p['text']};border:1px solid {p['border']};border-radius:6px;padding:10px;}}
Notification QLabel {{color:{p['text']};background:transparent;border:0;}}
Notification #summaryLabel {{font-weight:600;}}
Notification QPushButton {{padding:5px 10px;min-height:22px;}}
''')
    # Neutral, flat title bars. Focus remains visible in controls, not a blue window outline.
    for suffix in ('','-HiDPI'):
        ob=DEST/f'usr/share/themes/{name}{suffix}/openbox-3/themerc'
        text=ob.read_text().replace(f"window.active.border.color: {p['focus']}",f"window.active.border.color: {p['border']}")
        ob.write_text(text,encoding='utf-8',newline='\n')
    css_path=DEST/f'usr/share/themes/{name}/gtk-3.0/gtk.css'
    css=css_path.read_text()
    css+=f"""
/* Authentication card: same tokens, no authentication code changes. */
#login_window {{background-color:{p['surface']};border:1px solid {p['border']};border-radius:14px;padding:8px;}}
#content_frame,#buttonbox_frame,#user_image_border {{background:transparent;border:0;box-shadow:none;}}
#user_image_border {{background-image:url("/usr/share/kokage/azure/logo-{variant}.svg");background-size:72px 48px;background-repeat:no-repeat;background-position:center;}}
#login_window entry {{min-width:216px;min-height:18px;padding:7px 12px;margin:3px 0;border-radius:8px;}}
#login_window combobox button {{min-height:18px;padding:7px 12px;border-radius:8px;}}
#login_button {{background:{p['selection']};color:{p['text']};font-weight:600;padding:7px 22px;min-height:20px;border-radius:8px;}}
#cancel_button {{background:transparent;color:{p['muted']};border-color:transparent;box-shadow:none;padding:7px 14px;}}
#cancel_button:hover {{background:{p['selection']};border-color:{p['border']};}}
#cancel_button:focus {{border-color:{p['focus']};}}
#panel_window {{background:{p['surface']};color:{p['muted']};border-bottom:1px solid {p['border']};}}
"""
    css_path.write_text(css,encoding='utf-8',newline='\n')
def sheet(logosheet):
    width=1200; height=560 if logosheet else 125+((len(marks)+2)//3)*190
    body=f'<rect width="{width}" height="{height}" fill="#F3F7FC"/><text x="40" y="48" fill="#192B4B" font-size="24" font-family="Pretendard Variable, sans-serif">KOKAGE / {"WIND + CANOPY" if logosheet else "ICON SYSTEM"} / DESIGN REVIEW 01</text><text x="40" y="78" fill="#52647C" font-size="14" font-family="Pretendard Variable, sans-serif">Original vector candidates · not a VM screenshot · design approval pending</text>'
    items=list(logos.items()) if logosheet else [(k,icons[k]) for k in marks]
    for i,(key,art) in enumerate(items):
        x=40+(i%3)*380; y=105+(i//3)*(400 if logosheet else 190)
        body+=f'<rect x="{x}" y="{y}" width="360" height="{340 if logosheet else 170}" rx="12" fill="white"/><text x="{x+16}" y="{y+26}" fill="#192B4B" font-size="13" font-family="Pretendard Variable, sans-serif">{key}</text>'
        sizes=[96,32,24,16] if logosheet else [48,32,24,16]
        for j,size in enumerate(sizes):
            sx,sy=(x+132,y+62) if logosheet and j==0 else (x+40+(j-1)*96,y+190+(32-size)/2) if logosheet else (x+20+j*82,y+50)
            body+=f'<g transform="translate({sx},{sy}) scale({size/24})">{art}</g>'
            if logosheet and j>0:
                body+=f'<text x="{sx}" y="{y+242}" fill="#52647C" font-size="12" font-family="Pretendard Variable, sans-serif">{size}px</text>'
        body+=f'<rect x="{x+12}" y="{y+(262 if logosheet else 112)}" width="336" height="45" rx="6" fill="#0B1020"/>'
        body+=f'<g transform="translate({x+30},{y+(270 if logosheet else 120)}) scale(1.1)">{art}</g>'
        if not logosheet:
            color,mark=marks[key]; body+=f'<g transform="translate({x+105},{y+120}) scale(1.1)">{tile(T["semantic"][color],mark,True)}</g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{body}</svg>\n'
for name,flag in [('logo-comparison',True),('icon-comparison',False)]:
    path=ROOT/'design'/f'{name}.svg'; path.write_text(sheet(flag),encoding='utf-8',newline='\n')
# Standard KColorScheme files reuse exactly the Azure palette. These are data,
# not a custom widget/decoration engine, and work with upstream Breeze.
for variant,palette in T['palettes'].items():
    def rgb(value):
        return ','.join(str(int(value.lstrip('#')[i:i+2],16)) for i in (0,2,4))
    colors=[]
    for role in ('Window','View','Button','Tooltip','Complementary','Header','Selection'):
        background=palette['selection'] if role=='Selection' else palette['surface'] if role in ('View','Tooltip','Button') else palette['window']
        entries={'BackgroundNormal':background,'BackgroundAlternate':palette['window'],
                 'ForegroundNormal':palette['text'],'ForegroundInactive':palette['muted'],
                 'ForegroundActive':palette['focus'],'ForegroundLink':palette['link'],
                 'ForegroundVisited':palette['link'],'DecorationFocus':palette['focus'],
                 'DecorationHover':palette['focus'],
                 'ForegroundPositive':T['status_text'][variant]['positive'],
                 'ForegroundNegative':T['status_text'][variant]['negative'],
                 'ForegroundNeutral':T['status_text'][variant]['neutral']}
        colors.append('[Colors:'+role+']\n'+'\n'.join(key+'='+rgb(value) for key,value in entries.items()))
    colors.append('[General]\nName=Kokage Azure '+variant.title()+'\nColorScheme=KokageAzure'+variant.title()+'\nshadeSortColumn=true')
    colors.append('[KDE]\ncontrast=4')
    colors.append('[WM]\nactiveBackground='+rgb(palette['window'])+'\nactiveForeground='+rgb(palette['text'])+'\ninactiveBackground='+rgb(palette['window'])+'\ninactiveForeground='+rgb(palette['muted']))
    write('usr/share/color-schemes/KokageAzure'+variant.title()+'.colors','\n\n'.join(colors)+'\n')
    theme='KokageAzure'+variant.title()
    write(f'usr/share/plasma/desktoptheme/{theme}/metadata.json',json.dumps({
        'KPlugin':{'Id':theme,'Name':'Kokage Azure '+variant.title(),'Version':'0.1',
                   'Description':'Azure colours on the upstream Breeze desktop components',
                   'License':'LicenseRef-Kokage-Assets'}},indent=2)+'\n')
    write(f'usr/share/plasma/desktoptheme/{theme}/colors','\n\n'.join(colors)+'\n')
    write(f'usr/share/plasma/desktoptheme/{theme}/plasmarc',
          '[Settings]\nFallbackTheme=default\n[BlurBehindEffect]\nenabled=false\n[ContrastEffect]\nenabled=false\n')
    # Keep original app/places artwork; use the correct upstream symbolic
    # fallback for dark surfaces instead of black status icons.
    icon_root=DEST/'usr/share/icons/Kokage-Azure'
    for path in (icon_root/'scalable').rglob('*.svg'):
        write('usr/share/icons/Kokage-Azure-'+variant.title()+'/'+path.relative_to(icon_root).as_posix(),path.read_text(encoding='utf-8'))
    index=(icon_root/'index.theme').read_text()
    if variant=='dark':index=index.replace('Inherits=breeze,hicolor','Inherits=breeze-dark,breeze,hicolor')
    write('usr/share/icons/Kokage-Azure-'+variant.title()+'/index.theme',index.replace('Name=Kokage Azure','Name=Kokage Azure '+variant.title()))
package='usr/share/plasma/look-and-feel/org.kokage.azure.desktop/'
write(package+'metadata.json',json.dumps({'KPackageStructure':'Plasma/LookAndFeel',
    'KPlugin':{'Id':'org.kokage.azure.desktop','Name':'Kokage Azure','Version':'0.1',
               'Description':'Kokage panel layout and Azure defaults; upstream authentication',
               'License':'LicenseRef-Kokage-Assets'},'X-Plasma-APIVersion':'2'},indent=2)+'\n')
write(package+'contents/layouts/org.kde.plasma.desktop-layout.js',(ROOT/'design/plasma-layout.js').read_text(encoding='utf-8'))
write(package+'contents/plasmoidsetupscripts/org.kde.plasma.kickoff.js',(ROOT/'design/plasma-kickoff-setup.js').read_text(encoding='utf-8'))
write(package+'contents/defaults','[kdeglobals][KDE]\nwidgetStyle=Breeze\n[kdeglobals][General]\nColorScheme=KokageAzureDark\n[kdeglobals][Icons]\nTheme=Kokage-Azure-Dark\n[plasmarc][Theme]\nname=KokageAzureDark\n')
write(package+'LICENSE.txt','LicenseRef-Kokage-Assets: original Kokage metadata, layout and colour assets.\nPublic redistribution terms remain pending project-owner review.\nUpstream Breeze components are supplied by Debian under their existing notices.\n')
print('Generated token-based wind/canopy candidates, semantic icons and reusable native colour schemes')

# Final or candidate source artwork is always copied verbatim after legacy
# generation. No SVG reconstruction, recolouring or optimization occurs here.
import runpy
runpy.run_path(str(ROOT/'scripts/apply-product-assets.py'))
