"""Kokage window decoration (KWin Aurorae SVG theme), generated per user.

Title bar in the active colour scheme's WM colours; buttons on the right as
soft squares (squircle-ish, rx = 30 %) in the familiar macOS colours —
minimise yellow, maximise green, close red — each with a small dark glyph
(— □ ✕) so the meaning never depends on colour alone. Inactive windows get
grey buttons. Sizes are written in device pixels for the session scale,
because KWin on X11 does not scale decorations by Xft.dpi.

Written to ~/.local/share/aurorae/themes/Kokage (nothing system-wide), so a
theme or scale change simply regenerates it.
"""
from pathlib import Path

NAME = 'Kokage'
COLORS = {'close': '#FF5F57', 'minimize': '#FEBC2E', 'maximize': '#28C840'}
HOVER = {'close': '#FF7B74', 'minimize': '#FFCB55', 'maximize': '#4CD964'}
PRESSED = {'close': '#E0443E', 'minimize': '#DEA123', 'maximize': '#1FA533'}


def rgb(value, fallback):
    """KDE colour '12,34,56' → '#0c2238'."""
    try:
        parts = [int(p) for p in str(value).split(',')[:3]]
        return '#%02x%02x%02x' % tuple(parts)
    except (ValueError, TypeError):
        return fallback


def frame(prefix, colour, size):
    """Nine-slice frame elements of one solid colour (Aurorae FrameSvg)."""
    s = size
    parts = {'topleft': (0, 0), 'top': (s, 0), 'topright': (2 * s, 0),
             'left': (0, s), 'center': (s, s), 'right': (2 * s, s),
             'bottomleft': (0, 2 * s), 'bottom': (s, 2 * s), 'bottomright': (2 * s, 2 * s)}
    return ''.join(f'<rect id="{prefix}-{n}" x="{x}" y="{y}" width="{s}" height="{s}" fill="{colour}"/>'
                   for n, (x, y) in parts.items())


def glyph(kind, cx, cy, r, stroke):
    w = max(1.2, r * 0.22)
    if kind == 'close':
        d = f'M{cx-r} {cy-r}L{cx+r} {cy+r}M{cx+r} {cy-r}L{cx-r} {cy+r}'
    elif kind == 'minimize':
        d = f'M{cx-r} {cy}L{cx+r} {cy}'
    elif kind == 'maximize':
        d = f'M{cx-r} {cy-r}H{cx+r}V{cy+r}H{cx-r}Z'
    else:  # restore: two overlapping squares
        q = r * 0.75
        d = (f'M{cx-r} {cy-r+q*0.5}H{cx+r-q*0.5}V{cy+r}H{cx-r}Z'
             f'M{cx-r+q*0.5} {cy-r+q*0.5}V{cy-r}H{cx+r}V{cy+r-q*0.5}H{cx+r-q*0.5}')
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{w:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'


def button(kind, size, inactive_fill, glyph_dark):
    colour_key = 'maximize' if kind == 'restore' else kind
    box = size * 0.62                     # the visible square inside the hit area
    off = (size - box) / 2
    rx = box * 0.3
    cx = cy = size / 2
    r = box * 0.22
    states = {'active': COLORS[colour_key], 'hover': HOVER[colour_key], 'pressed': PRESSED[colour_key],
              'inactive': inactive_fill, 'deactivated': inactive_fill}
    out = []
    for index, (state, fill) in enumerate(states.items()):
        y0 = index * size
        mark = glyph(kind, cx, y0 + cy, r, glyph_dark if state != 'inactive' else 'none')
        out.append(f'<g id="{state}-center"><rect x="0" y="{y0}" width="{size}" height="{size}" fill="none"/>'
                   f'<rect x="{off:.2f}" y="{y0+off:.2f}" width="{box:.2f}" height="{box:.2f}" rx="{rx:.2f}" fill="{fill}"/>'
                   f'{mark}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size*len(states)}">'
            + ''.join(out) + '</svg>')


def write(home, scheme_values, variant, scale):
    """Generate the theme; return the kwinrc decoration settings to use."""
    wm = scheme_values.get('WM', {})
    dark = variant == 'dark'
    active_bg = rgb(wm.get('activeBackground'), '#0F1A2B' if dark else '#F4F7FB')
    inactive_bg = rgb(wm.get('inactiveBackground'), active_bg)
    active_fg = rgb(wm.get('activeForeground'), '#E8EEF8' if dark else '#1B2333')
    inactive_fg = rgb(wm.get('inactiveForeground'), '#8A96AA' if dark else '#7A8597')
    inactive_button = '#4A5160' if dark else '#C9CED6'
    glyph_dark = '#00000080'                 # dark glyph, half opacity, on every colour

    k = max(1.0, float(scale or 1))
    px = lambda v: max(1, round(v * k))
    title_h = px(32)
    button_size = px(28)
    unit = 4
    theme = home / '.local/share/aurorae/themes' / NAME
    theme.mkdir(parents=True, exist_ok=True)
    (theme / 'metadata.desktop').write_text(
        '[Desktop Entry]\nName=Kokage\nComment=Kokage OS window decoration\n'
        'X-KDE-PluginInfo-Name=Kokage\nX-KDE-PluginInfo-Category=\n', encoding='utf-8')
    decoration = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{unit*3}" height="{unit*6}">'
                  f'{frame("decoration", active_bg, unit)}'
                  f'<g transform="translate(0,{unit*3})">{frame("decoration-inactive", inactive_bg, unit)}</g></svg>')
    (theme / 'decoration.svg').write_text(decoration, encoding='utf-8')
    for kind in ('close', 'minimize', 'maximize', 'restore'):
        (theme / f'{kind}.svg').write_text(button(kind, button_size, inactive_button, glyph_dark), encoding='utf-8')
    gap = px(2)
    (theme / f'{NAME}rc').write_text(
        '[General]\n'
        f'ActiveTextColor={active_fg}\nInactiveTextColor={inactive_fg}\n'
        'TitleAlignment=Left\nTitleVerticalAlignment=Center\nAnimation=0\nShadow=false\n'
        '[Layout]\n'
        f'BorderLeft=0\nBorderRight=0\nBorderBottom=0\n'
        f'TitleEdgeTop=0\nTitleEdgeBottom=0\nTitleEdgeLeft={px(10)}\nTitleEdgeRight={px(6)}\n'
        f'TitleEdgeTopMaximized=0\nTitleEdgeBottomMaximized=0\nTitleEdgeLeftMaximized={px(10)}\nTitleEdgeRightMaximized={px(6)}\n'
        f'TitleBorderLeft={px(8)}\nTitleBorderRight={px(8)}\nTitleHeight={title_h}\n'
        f'ButtonWidth={button_size}\nButtonHeight={button_size}\nButtonSpacing={gap}\n'
        f'ButtonMarginTop={(title_h - button_size) // 2}\nExplicitButtonSpacer={px(8)}\n'
        'PaddingTop=0\nPaddingBottom=0\nPaddingLeft=0\nPaddingRight=0\n', encoding='utf-8')
    return {'library': 'org.kde.kwin.aurorae', 'theme': f'__aurorae__svg__{NAME}',
            'ButtonsOnLeft': 'M', 'ButtonsOnRight': 'IAX'}
