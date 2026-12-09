#!/usr/bin/env python3
"""Kokage app icons v2 (2026-12-09): one tile, one glyph.

Every app icon is the same rounded tile (48-unit grid, 40-unit tile, radius 11) in a
brand colour, with a single white line glyph (2.6 stroke, round caps). No metal, no
paper props: the colour says the family, the glyph says the app. Writes the SVGs for
both Kokage-Azure-Light and -Dark (the tile reads on light and dark panels; a faint
inner rim keeps navy tiles visible on the night background).

    python3 design/icons/make_app_icons.py [--preview out.png]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THEMES = [ROOT / "config/includes.chroot/usr/share/icons" / t / "scalable/apps"
          for t in ("Kokage-Azure-Light", "Kokage-Azure-Dark")]

# Brand tokens (design/tokens/kokage-tokens.json).
NAVY, NAVY_HI = "#1C2747", "#2A3A66"
BLUE, BLUE_HI = "#2F6DB8", "#5195E1"
NIGHT, NIGHT_HI = "#0C1222", "#1E2A45"
SKY, SKY_PALE = "#A8D8F6", "#E4F3FD"

def S(color="#FFFFFF", opacity=1):
    return (f'stroke="{color}" stroke-opacity="{opacity}" stroke-width="2.6" stroke-linecap="round" '
            f'stroke-linejoin="round" fill="none"')


def tile(top, bottom, glyph, rim="#FFFFFF", rim_opacity=0.10):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">
<defs><linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>
<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#t)"/>
<rect x="4.5" y="4.5" width="39" height="39" rx="10.5" fill="none" stroke="{rim}" stroke-opacity="{rim_opacity}"/>
{glyph}
</svg>
'''


SETTINGS = tile(NAVY_HI, NAVY, f'''<path d="M14 17h20M14 24h20M14 31h20" {S(opacity=0.55)}/>
<circle cx="29" cy="17" r="3.4" fill="{SKY}"/><circle cx="19" cy="24" r="3.4" fill="#FFFFFF"/><circle cx="26" cy="31" r="3.4" fill="{SKY}"/>''')

APPEARANCE = tile(NAVY_HI, NAVY, f'''<circle cx="24" cy="24" r="10" {S()}/>
<path d="M24 14a10 10 0 0 1 0 20z" fill="{SKY}"/>''')

PERFORMANCE = tile(NAVY_HI, NAVY, f'''<path d="M13 30a11 11 0 0 1 22 0" {S()}/>
<path d="M24 30l5.5-7" {S(SKY)}/><circle cx="24" cy="30" r="2.2" fill="#FFFFFF"/>''')

FILES = tile(BLUE_HI, BLUE, f'''<path d="M13 17.5a2.5 2.5 0 0 1 2.5-2.5h5l2.5 3h9.5a2.5 2.5 0 0 1 2.5 2.5v9a2.5 2.5 0 0 1-2.5 2.5h-17a2.5 2.5 0 0 1-2.5-2.5z" {S()}/>
<path d="M13 22h22" {S(opacity=0.55)}/>''')

TERMINAL = tile(NIGHT_HI, NIGHT, f'''<path d="M15 18l6 6-6 6" {S(SKY)}/><path d="M25 31h8" {S()}/>''', rim_opacity=0.16)

TEXT = tile("#FFFFFF", SKY_PALE, f'''<path d="M16 17h16M16 23h16M16 29h10" stroke="{BLUE}" stroke-width="2.6" stroke-linecap="round" fill="none"/>''',
            rim=BLUE, rim_opacity=0.22)

IMAGE = tile(BLUE_HI, BLUE, f'''<rect x="13" y="15" width="22" height="18" rx="3" {S()}/>
<path d="M15 30l6-6 4 4 3-3 5 5" {S(opacity=0.9)}/><circle cx="29" cy="20.5" r="2" fill="#FFFFFF"/>''')

MUSIC = tile(NAVY_HI, NAVY, f'''<path d="M21 31V16l12-2.5V28" {S()}/><circle cx="18" cy="31" r="3" fill="{SKY}"/><circle cx="30" cy="28" r="3" fill="{SKY}"/>''')

ICONS = {
    "kokage-control.svg": SETTINGS, "preferences-system.svg": SETTINGS, "lxqt-config.svg": SETTINGS,
    "preferences-desktop.svg": APPEARANCE, "preferences-system-performance.svg": PERFORMANCE,
    "pcmanfm-qt.svg": FILES, "system-file-manager.svg": FILES,
    "qterminal.svg": TERMINAL, "utilities-terminal.svg": TERMINAL,
    "accessories-text-editor.svg": TEXT, "kwrite.svg": TEXT,
    "lximage-qt.svg": IMAGE, "image-x-generic.svg": IMAGE,
    "multimedia-audio-player.svg": MUSIC, "audio-x-generic.svg": MUSIC,
}


def main():
    for theme in THEMES:
        for name, svg in ICONS.items():
            (theme / name).write_text(svg, encoding="utf-8")
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        tmp = Path("/tmp/kokage-icon-preview")
        tmp.mkdir(exist_ok=True)
        names = ["kokage-control", "preferences-desktop", "preferences-system-performance", "pcmanfm-qt",
                 "qterminal", "kwrite", "lximage-qt", "multimedia-audio-player"]
        for n in names:
            subprocess.run(["rsvg-convert", "-w", "128", "-h", "128", str(THEMES[0] / f"{n}.svg"),
                            "-o", str(tmp / f"{n}.png")], check=True)
        pngs = [str(tmp / f"{n}.png") for n in names]
        for bg, suffix in (("#FBFCFE", "light"), ("#0C1222", "dark")):
            subprocess.run(["montage", *pngs, "-tile", "8x1", "-geometry", "128x128+18+18", "-background", bg,
                            str(tmp / f"row-{suffix}.png")], check=True)
        subprocess.run(["convert", str(tmp / "row-light.png"), str(tmp / "row-dark.png"), "-append", str(out)], check=True)


if __name__ == "__main__":
    main()
