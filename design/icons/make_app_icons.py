#!/usr/bin/env python3
"""Kokage app icons v2 (2026-12-09): glyph only, no tile.

The user asked for icons without a square behind them. Each app is one flat glyph on a
48-unit grid (content inside 6..42), drawn with brand colours only: a main ink, an accent
and a quiet line colour. The Light and Dark themes get their own inks so the glyph reads
on white panels and on the night background alike. No metal, no paper props, no shadows.

    python3 design/icons/make_app_icons.py [--preview out.png]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ICONS_DIR = ROOT / "config/includes.chroot/usr/share/icons"

# Brand tokens (design/tokens/kokage-tokens.json): blueStrong #2F6DB8, blue #5195E1,
# sky #A8D8F6. "quiet" is the line colour between ink and background.
INKS = {
    "Kokage-Azure-Light": {"ink": "#2F6DB8", "accent": "#5195E1", "quiet": "#9FB3CC"},
    "Kokage-Azure-Dark": {"ink": "#A8D8F6", "accent": "#5195E1", "quiet": "#4A5D80"},
}


def line(color, width=3.2):
    return f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" fill="none"'


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">\n{body}\n</svg>\n'


def icons(c):
    ink, accent, quiet = c["ink"], c["accent"], c["quiet"]
    settings = svg(f'''<path d="M8 13h32M8 24h32M8 35h32" {line(quiet)}/>
<circle cx="31" cy="13" r="5" fill="{ink}"/><circle cx="16" cy="24" r="5" fill="{accent}"/><circle cx="27" cy="35" r="5" fill="{ink}"/>''')
    appearance = svg(f'''<circle cx="24" cy="24" r="16" {line(ink)}/>
<path d="M24 8a16 16 0 0 1 0 32z" fill="{accent}"/>''')
    performance = svg(f'''<path d="M7 33a17 17 0 0 1 34 0" {line(quiet)}/>
<path d="M7 33a17 17 0 0 1 22-16.2" {line(ink)}/>
<path d="M24 33l8.5-10" {line(accent)}/><circle cx="24" cy="33" r="3.4" fill="{ink}"/>''')
    files = svg(f'''<path d="M6 14a4 4 0 0 1 4-4h9l4 4h15a4 4 0 0 1 4 4v2H6z" fill="{ink}"/>
<path d="M6 19h36v15a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4z" fill="{accent}"/>''')
    terminal = svg(f'''<path d="M9 14l10 10-10 10" {line(ink, 4)}/><path d="M24 35h15" {line(accent, 4)}/>''')
    text = svg(f'''<path d="M12 6h16l10 10v22a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V10a4 4 0 0 1 4-4z" {line(ink)}/>
<path d="M28 6v10h10" {line(ink)}/><path d="M15 25h17M15 32h11" {line(accent)}/>''')
    image = svg(f'''<rect x="6" y="9" width="36" height="30" rx="5" {line(ink)}/>
<path d="M8 36l11-11 7 7 5-5 10 10" {line(accent)}/><circle cx="32" cy="18" r="3.6" fill="{accent}"/>''')
    music = svg(f'''<path d="M19 35V11l20-4v24" {line(ink)}/><path d="M19 17l20-4" {line(ink)}/>
<circle cx="14" cy="35" r="5.5" fill="{accent}"/><circle cx="34" cy="31" r="5.5" fill="{accent}"/>''')
    return {
        "kokage-control.svg": settings, "preferences-system.svg": settings, "lxqt-config.svg": settings,
        "preferences-desktop.svg": appearance, "preferences-system-performance.svg": performance,
        "pcmanfm-qt.svg": files, "system-file-manager.svg": files,
        "qterminal.svg": terminal, "utilities-terminal.svg": terminal,
        "accessories-text-editor.svg": text, "kwrite.svg": text,
        "lximage-qt.svg": image, "image-x-generic.svg": image,
        "multimedia-audio-player.svg": music, "audio-x-generic.svg": music,
    }


PREVIEW = ["kokage-control", "preferences-desktop", "preferences-system-performance", "pcmanfm-qt",
           "qterminal", "kwrite", "lximage-qt", "multimedia-audio-player"]


def main():
    for theme, inks in INKS.items():
        for name, data in icons(inks).items():
            (ICONS_DIR / theme / "scalable/apps" / name).write_text(data, encoding="utf-8")
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        tmp = Path("/tmp/kokage-icon-preview")
        tmp.mkdir(exist_ok=True)
        rows = []
        for theme, bg in (("Kokage-Azure-Light", "#FBFCFE"), ("Kokage-Azure-Dark", "#0C1222")):
            pngs = []
            for n in PREVIEW:
                png = tmp / f"{theme}-{n}.png"
                subprocess.run(["rsvg-convert", "-w", "96", "-h", "96",
                                str(ICONS_DIR / theme / "scalable/apps" / f"{n}.svg"), "-o", str(png)], check=True)
                pngs.append(str(png))
            row = tmp / f"row-{theme}.png"
            subprocess.run(["montage", *pngs, "-tile", "8x1", "-geometry", "96x96+30+24", "-background", bg,
                            str(row)], check=True)
            rows.append(str(row))
        subprocess.run(["convert", *rows, "-append", str(out)], check=True)


if __name__ == "__main__":
    main()
