"""Copy reviewed source SVG bytes verbatim. Never re-interpret supplied artwork."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'design/assets/azure-original-v1'
manifest=json.loads((source/'manifest.json').read_text(encoding='utf-8'))
art={}
for name,digest in manifest['files'].items():
    path=source/name
    assert path.parent==source and path.suffix=='.svg'
    data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==digest,'SVG source changed without manifest review: '+name
    art[path.stem]=data
dest=ROOT/'config/includes.chroot/usr/share'
app_names={'folder':['system-file-manager','pcmanfm-qt'],
           'terminal':['utilities-terminal','qterminal'],
           'settings':['preferences-system','preferences-desktop','kokage-control','lxqt-config','preferences-system-performance'],
           'photos':['image-x-generic','lximage-qt'],
           'music':['audio-x-generic','multimedia-audio-player'],
           'notes':['accessories-text-editor','kwrite']}
for variant in ('','-Light','-Dark'):
    theme=dest/('icons/Kokage-Azure'+variant)
    # Retire the rejected tile/black-line application family. Other functional
    # icons use the installed Breeze fallback, not improvised replacements.
    for context in ('apps','places','devices','mimetypes'):
        for path in (theme/'scalable'/context).glob('*.svg'):
            if path.name!='window-close.svg':path.unlink()
    def copy(context,name,data):
        path=theme/'scalable'/context/(name+'.svg');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    for key,names in app_names.items():
        for name in names:copy('apps',name,art[key])
    for name in ('folder','folder-documents','folder-download','folder-downloads','folder-publicshare','folder-videos','folder-templates','folder-music','folder-pictures'):
        copy('places',name,art['folder'])
    copy('apps','start-here',art['logo-dark' if variant=='-Dark' else 'logo-light'])
    copy('mimetypes','text-x-generic',art['notes'])
    for name in ('image-x-generic','image-png','image-jpeg'):copy('mimetypes',name,art['photos'])
    index=theme/'index.theme';text=index.read_text(encoding='utf-8')
    if 'scalable/mimetypes' not in text:
        text=text.replace('Directories=scalable/places,scalable/apps,scalable/devices','Directories=scalable/places,scalable/apps,scalable/devices,scalable/mimetypes')
        text+='\n[scalable/mimetypes]\nSize=48\nMinSize=16\nMaxSize=512\nType=Scalable\nContext=MimeTypes\n'
    index.write_text(text,encoding='utf-8',newline='\n')
for name,key in {'logo.svg':'logo-light','logo-light.svg':'logo-light','logo-dark.svg':'logo-dark',
                 'logo-login-1x.svg':'logo-light','logo-login-2x.svg':'logo-light'}.items():
    (dest/'kokage/azure'/name).write_bytes(art[key])
import base64
for variant in ('light','dark'):
    logo=art['logo-'+variant]
    (dest/f'lxqt/themes/Kokage-Azure-{variant.title()}/mainmenu.svg').write_bytes(logo)
    wallpaper=(dest/f'backgrounds/kokage-azure/azure-{variant}.svg').read_text(encoding='utf-8')
    # Centre above the native clock; preserve the complete source SVG as an image.
    image='<image x="1160" y="300" width="240" height="160" href="data:image/svg+xml;base64,'+base64.b64encode(logo).decode()+'"/>'
    wallpaper=wallpaper.replace('</svg>',image+'</svg>')
    (dest/f'kokage/azure/lock-{variant}.svg').write_text(wallpaper,encoding='utf-8',newline='\n')
# The currently active comparison is the original/candidate sheet, not the old
# explanatory icon grid. Historical candidate sources remain in git history.
(ROOT/'design/icon-comparison.svg').write_bytes((ROOT/'design/azure-product-asset-comparison.svg').read_bytes())

# Standard Plasma FrameSvg states. The running/active indicators belong to the
# dock, never to the app artwork, so icon silhouettes remain transparent.
tokens=json.loads((ROOT/'design/azure.tokens.json').read_text(encoding='utf-8'))
for variant,palette in tokens['palettes'].items():
    states=('normal','focus','minimized','hover','launcher-hover','normal-hover','focus-hover','attention')
    parts=[]
    for index,state in enumerate(states):
        offset=index*40
        active=state.startswith('focus');hover='hover' in state
        opacity=1 if active else .55 if hover else .12
        fill=palette['selection'];accent=palette['focus'] if active else tokens['semantic']['sand'] if state=='attention' else palette['muted']
        pieces={
            'topleft':'M0 8V7Q0 0 7 0H8V8Z','topright':'M24 0H25Q32 0 32 7V8H24Z',
            'bottomleft':'M0 24H8V32H7Q0 32 0 25Z','bottomright':'M24 24H32V25Q32 32 25 32H24Z'}
        for key,path in pieces.items():parts.append(f'<path id="{state}-{key}" d="{path}" transform="translate({offset} 0)" fill="{fill}" opacity="{opacity}"/>')
        for key,x,y,w,h in [('center',8,8,16,16),('top',8,0,16,8),('left',0,8,8,16),('right',24,8,8,16),('bottom',8,24,16,8)]:
            content=f'<rect x="{offset+x}" y="{y}" width="{w}" height="{h}" fill="{fill}" opacity="{opacity}"/>'
            if key=='bottom' and (active or state in ('normal','minimized','attention')):
                content+=f'<rect x="{offset+x}" y="28" width="{w}" height="{3 if active else 2}" rx="1" fill="{accent}" opacity="{1 if active else .65}"/>'
            parts.append(f'<g id="{state}-{key}">{content}</g>')
    data=f'<svg xmlns="http://www.w3.org/2000/svg" width="{len(states)*40}" height="32" viewBox="0 0 {len(states)*40} 32">'+''.join(parts)+'</svg>\n'
    path=dest/('plasma/desktoptheme/KokageAzure'+variant.title()+'/widgets/tasks.svg');path.parent.mkdir(parents=True,exist_ok=True);path.write_text(data,encoding='utf-8',newline='\n')
print('Copied source SVGs byte-for-byte; retired rejected runtime tile icons; Breeze fallback retained')
