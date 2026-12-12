"""Original SVG artwork for the optional Kokage Studio looks. No fonts or external assets."""
from pathlib import Path

STYLES = ('line', 'ink', 'pearl')
APPS = {
    'files': 'system-file-manager pcmanfm-qt kokage-files kokage-files-preview',
    'web': 'web-browser internet-web-browser applications-internet',
    'terminal': 'utilities-terminal qterminal org.kde.konsole',
    'photo': 'image-viewer lximage-qt multimedia-photo-viewer',
    'settings': 'preferences-system preferences-desktop kokage-control lxqt-config',
    'capture': 'camera-photo screengrab kokage-capture',
    'notes': 'accessories-text-editor featherpad kokage-notes org.kde.kwrite kwrite',
    'system': 'utilities-system-monitor qps kokage-diagnostics',
    'update': 'system-software-update system-software-install kokage-update',
    'computer': 'computer computer-laptop laptop kokage-computer',
    'theme': 'preferences-desktop-theme preferences-desktop-wallpaper',
    'split': 'view-split-left-right kokage-snap',
    'power': 'preferences-system-power-management preferences-system-power',
    'music': 'multimedia-player audio-player applications-multimedia',
    'archive': 'lxqt-archiver package-x-generic utilities-file-archiver',
    'calendar': 'office-calendar x-office-calendar',
}
# Optical grid 48. Every visible surface uses one ink. Counters are transparent.
def ring(x,y,r):
    return f'M{x-r} {y}a{r} {r} 0 1 0 {2*r} 0a{r} {r} 0 1 0 {-2*r} 0Z'

def box(x,y,w,h,r):
    return f'M{x+r} {y}h{w-2*r}q{r} 0 {r} {r}v{h-2*r}q0 {r} {-r} {r}h{2*r-w}q{-r} 0 {-r} {-r}v{2*r-h}q0 {-r} {r} {-r}Z'

def path(d,color,stroke=0):
    if stroke:
        return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round"/>'
    return f'<path d="{d}" fill="{color}" fill-rule="evenodd"/>'

folder='M5 14Q5 9 10 9H19L24 14H38Q43 14 43 19V34Q43 39 38 39H10Q5 39 5 34Z'
screen=box(5,7,38,28,5)
cam='M5 19Q5 14 10 14H15L19 9H29L33 14H38Q43 14 43 19V34Q43 39 38 39H10Q5 39 5 34Z'
dial='M35 13L28 28L13 35L20 20Z'
bolt='M27 4L9 27H21L19 44L39 19H26Z'
drop='M24 4C19 11 9 20 9 29A15 15 0 0 0 39 29C39 20 29 11 24 4Z'
mono={
'files':(folder+'M6 19H42',folder+box(10,18,28,3,1.5)),
'web':(ring(24,24,18)+'M32 16L27 27L16 32L21 21Z',ring(24,24,20)+dial+ring(24,24,2)),
'terminal':(box(5,8,38,32,6)+'M14 17L21 24L14 31M26 31H34',box(5,8,38,32,6)+'M12 18L15 15L24 24L15 33L12 30L18 24Z'+box(25,29,11,4,2)),
'photo':(box(7,7,34,34,7)+ring(17,17,3)+'M8 34L17 26L22 31L31 21L41 31',box(6,6,36,36,7)+ring(17,17,4)+'M10 34L18 26L22 30L31 20L38 28V34Q38 38 34 38H14Q10 38 10 34Z'),
'settings':('M6 15H13M23 15H42M6 33H25M35 33H42'+ring(18,15,5)+ring(30,33,5),
    'M7 12H11A7 7 0 0 1 24 12H41A3 3 0 0 1 41 18H24A7 7 0 0 1 11 18H7A3 3 0 0 1 7 12Z'+ring(17.5,15,3.1)
   +'M7 30H24A7 7 0 0 1 37 30H41A3 3 0 0 1 41 36H37A7 7 0 0 1 24 36H7A3 3 0 0 1 7 30Z'+ring(30.5,33,3.1)),
'capture':(cam+ring(24,26,8),cam+ring(24,26,8.5)),
'notes':('M10 11Q10 6 15 6H33Q38 6 38 11V31L27 42H15Q10 42 10 37ZM27 42V34Q27 31 30 31H38M17 16H31M17 23H27',
    'M9 11Q9 5 15 5H33Q39 5 39 11V28H30Q24 28 24 34V43H15Q9 43 9 37ZM28 43V35Q28 32 31 32H39Z'+box(15,14,18,3.5,1.75)+box(15,21,13,3.5,1.75)),
'system':('M5 25H13L19 10L28 38L34 22H43',
    box(4,7,40,34,7)+'M8 22H14L20 12L28 29L32 22H40V26H34L28 37L20 20L16 26H8Z'),
'update':('M39 18A17 17 0 1 0 40 30M39 8V18H29M24 16V32M17 25L24 32L31 25',
    ring(24,24,19)+'M21 12H27V25L32 20L36 24L24 36L12 24L16 20L21 25Z'),
'computer':(screen+'M24 35V41M15 41H33',screen+box(9,11,30,20,2)+box(15,38,18,4,2)),
'theme':(drop+'M16 28Q16 34 22 36',drop+'M15 28Q15 20 23 14V37Q15 36 15 28Z'),
'split':(box(5,8,38,32,5)+'M20 8V40',box(4,7,40,34,6)+box(9,12,10,24,2)+box(23,12,16,24,2)),
'power':(bolt,bolt),
'music':('M17 35V12L38 7V30'+ring(11.5,35,5.5)+ring(32.5,30,5.5),
    'M14 28V11L40 5V30A7 7 0 1 1 35 23V16L19 20V35A7 7 0 1 1 14 28Z'),
'archive':('M24 4L42 14V34L24 44L6 34V14ZM6 14L24 24L42 14M24 24V44M15 9L33 19',
    'M24 3L41 12L24 21L7 12ZM5 16L22 25V44L5 35ZM43 16V35L26 44V25Z'),
'calendar':(box(6,10,36,31,5)+'M6 20H42M15 6V14M33 6V14M17 30L22 35L32 25',
    box(5,8,38,34,6)+box(10,18,28,19,3)+box(12,10,5,5,2)+box(31,10,5,5,2)),
}

def svg(body):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 48 48">'+body+'</svg>'

def icon(key,style,dark):
    ink='#ffffff' if dark else '#162a48'
    outline,solid=mono[key]
    if style=='line':
        return svg(path(outline,ink,3))
    if style=='ink':
        return svg(path(solid,ink))
    # Draw a negative-space cutout without a painted backing, mask or raster.
    # Shape definitions mix absolute and relative coordinates. Scaling the whole
    # path, including its outer plate, keeps arc flags and stroke widths intact.
    large='M24 -5.5C47 -5.5 53.5 -1 53.5 21V27C53.5 49 47 53.5 24 53.5C1 53.5 -5.5 49 -5.5 27V21C-5.5 -1 1 -5.5 24 -5.5Z'
    return svg('<g transform="translate(6.24 6.24) scale(.74)">'+path(large+solid,ink)+'</g>')

# Use shared artwork, with a tiny family-specific theme choosing the fallback.
# Unrelated tray indicators, the distribution mark and vendor logos stay native.
def build(icons, families):
    def write(directory, suffix, data):
        p=icons/directory/suffix
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(data+'\n',encoding='utf-8')

    def index(name, dirs, parents=''):
        content=f'[Icon Theme]\nName={name}\n'
        if parents:
            content+=f'Inherits={parents}\n'
        content+='Directories='+','.join('scalable/'+k for k in dirs)+'\n'
        for k,v in dirs.items():
            content+=f'\n[scalable/{k}]\nSize=48\nMinSize=12\nMaxSize=512\nType=Scalable\nContext={v}\n'
        write(name,'index.theme',content)

    for mode in ('Dark','Light'):
        for style in STYLES:
            dark=mode=='Dark'
            shared=f'Kokage-Studio-{style}-{mode}'
            index(shared,{'apps':'Applications','places':'Places','actions':'Actions'})
            for key, aliases in APPS.items():
                for alias in aliases.split():
                    write(shared,f'scalable/apps/{alias}.svg',icon(key,style,dark))
            base=icon('files',style,dark)
            rear='#ffffff' if dark else '#162a48'
            for aliases,shape in [('folder folder-blue folder-open inode-directory folder-drag-accept','files'),
                                  ('folder-download folder-downloads','update'),('folder-home','files'),
                                  ('folder-desktop','computer'),('folder-documents','notes'),
                                  ('folder-images folder-pictures','photo'),('folder-music','music'),
                                  ('folder-videos','files')]:
                # Keep the folder silhouette distinct from launchers in file lists.
                if shape=='files':
                    glyph=svg(path(folder+'M6 19H42',rear,3))
                else:
                    glyph=svg(path(folder,rear,3)+'<g transform="translate(13.44 15) scale(.44)">'+path(mono[shape][1],rear)+'</g>')
                for item in aliases.split():
                    write(shared,'scalable/places/'+item+'.svg',glyph)
            for key,glyph in {
                'go-previous':'M76 50H24M46 25L21 50L46 75',
                'go-next':'M24 50H76M54 25L79 50L54 75',
                'go-up':'M50 76V24M25 46L50 21L75 46',
                'view-refresh':'M76 43A28 28 0 1 0 75 65M78 23V44H57',
                'edit-find':'M61 61L81 81M67 43A24 24 0 1 1 19 43A24 24 0 1 1 67 43',
                'tab-new':'M20 74V26H80V74ZM37 50H63M50 37V63',
                'folder-new':'M15 74V26H40L50 36H85V74ZM39 55H61M50 44V66',
                'go-home':'M14 48L50 18L86 48M24 43V80H43V59H57V80H76V43'
            }.items():
                write(shared,f'scalable/actions/{key}.svg',svg('<g transform="scale(.48)">'+path(glyph,rear,7)+'</g>'))
            for family in families:
                parent=f'Kokage-{family}-{mode}'
                wrapper=f'{parent}-{style}'
                index(wrapper,{'apps':'Applications'},shared+','+parent)
                write(wrapper,'scalable/apps/system-file-manager.svg',base)
