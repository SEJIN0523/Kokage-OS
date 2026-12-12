"""Install Claude's source assets verbatim into a disposable Debian build tree."""
import argparse
import configparser
import json
from pathlib import Path
import shutil
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "themes"
DESIGN = ROOT / "design"


def editor_theme(variant, c):
    """KSyntaxHighlighting theme for KWrite (Kokage 노트), from the same tokens."""
    chart = c["chart"]
    def style(color, bold=False, italic=False):
        value = {"text-color": color, "selected-text-color": color}
        if bold: value["bold"] = True
        if italic: value["italic"] = True
        return value
    return {
        "metadata": {"name": "Kokage Azure " + variant.title(), "revision": 1, "license": "MIT",
                     "copyright": ["Kokage OS design tokens"]},
        "editor-colors": {
            "BackgroundColor": c["surface"], "TextSelection": c["selection"], "CurrentLine": c["surfaceSunken"],
            "IconBorder": c["surface"], "LineNumbers": c["disabled"], "CurrentLineNumber": c["textSub"],
            "Separator": c["line"], "IndentationLine": c["line"], "TabMarker": c["line"], "WordWrapMarker": c["line"],
            "BracketMatching": c["selection"], "CodeFolding": c["selection"], "SearchHighlight": c["warningBg"],
            "ReplaceHighlight": c["successBg"], "ModifiedLines": c["warning"], "SavedLines": c["success"],
            "SpellChecking": c["danger"], "MarkBookmark": c["accent"], "MarkError": c["danger"], "MarkWarning": c["warning"],
            "MarkExecution": c["textSub"], "MarkBreakpointActive": c["danger"], "MarkBreakpointReached": c["warning"],
            "MarkBreakpointDisabled": c["disabled"], "TemplateBackground": c["surfaceSunken"],
            "TemplatePlaceholder": c["selection"], "TemplateFocusedPlaceholder": c["selection"],
            "TemplateReadOnlyPlaceholder": c["surfaceSunken"]},
        "text-styles": {
            "Normal": style(c["text"]), "Keyword": style(chart[3], bold=True), "ControlFlow": style(chart[3], bold=True),
            "Function": style(chart[0]), "Variable": style(c["text"]), "Operator": style(c["textSub"]),
            "BuiltIn": style(chart[0]), "Extension": style(chart[0]), "Preprocessor": style(chart[1]),
            "Attribute": style(chart[1]), "Char": style(chart[2]), "SpecialChar": style(chart[2]),
            "String": style(chart[2]), "VerbatimString": style(chart[2]), "SpecialString": style(chart[2]),
            "Import": style(chart[1]), "DataType": style(chart[0], bold=True), "DecVal": style(chart[1]),
            "BaseN": style(chart[1]), "Float": style(chart[1]), "Constant": style(chart[1]),
            "Comment": style(c["textSub"], italic=True), "Documentation": style(c["textSub"]),
            "Annotation": style(c["textSub"]), "CommentVar": style(c["textSub"], bold=True),
            "RegionMarker": style(c["textSub"]), "Information": style(c["accent"]), "Warning": style(c["warning"]),
            "Alert": style(c["danger"], bold=True), "Error": style(c["danger"], bold=True), "Others": style(c["text"])},
    }


def greeter_css(c):
    """LightDM GTK greeter card (design/system/README.md §1). Appearance only;
    authentication stays in lightdm-gtk-greeter and PAM."""
    return f"""
/* Kokage login card */
#panel_window {{ background-color: {c['bar']}; color: {c['text']}; border-bottom: 1px solid {c['border']}; }}
#panel_window menubar > menuitem {{ padding: 7px 10px; border-radius: 8px; }}
#panel_window menubar > menuitem:hover {{ background-color: {c['rowHover']}; }}
#login_window {{ background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']}; border-radius: 20px; padding: 32px 34px; box-shadow: none; }}
#content_frame, #buttonbox_frame, #user_image_border {{ background: transparent; border: 0; box-shadow: none; padding: 0; }}
#login_window label {{ color: {c['textSub']}; }}
#login_window entry {{ min-width: 292px; min-height: 30px; padding: 6px 12px; margin: 4px 0; border-radius: 8px; border: 1px solid {c['strokeStrong']}; background-color: {c['surface']}; color: {c['text']}; box-shadow: none; }}
#login_window entry:focus {{ border: 2px solid {c['focus']}; padding: 5px 11px; }}
#login_window combobox button {{ min-height: 20px; padding: 6px 10px; border-radius: 8px; border: 1px solid {c['strokeStrong']}; background-image: none; background-color: {c['controlBg']}; color: {c['text']}; }}
#login_button {{ background-image: none; background-color: {c['accent']}; color: {c['onAccent']}; border: 0; border-radius: 8px; min-height: 28px; padding: 6px 22px; font-weight: 600; box-shadow: none; }}
#login_button label {{ color: {c['onAccent']}; font-weight: 600; }}
#login_button:hover {{ background-color: {c['accentHover']}; }}
#login_button:active {{ background-color: {c['accentPressed']}; }}
#cancel_button {{ background-image: none; background-color: transparent; color: {c['textSub']}; border: 0; box-shadow: none; }}
#cancel_button:hover {{ background-color: {c['controlHover']}; color: {c['text']}; }}
#greeter_infobar {{ border-radius: 8px; border: 0; }}
#greeter_infobar.error, #greeter_infobar.error > revealer > box {{ background-color: {c['dangerBg']}; color: {c['text']}; }}
"""


def install(root):
    install_foundation(root)
    apply_studio(root)
    import runpy
    runpy.run_path(str(ROOT/'scripts/studio_glyphs.py'))['build'](root/'usr/share/icons', FAMILY_TITLES.values())


def apply_studio(root):
    share = root / 'usr/share'
    studio_surfaces(share, json.loads((share/'kokage/design/kokage-themes.json').read_bytes()))


def install_foundation(root):
    share = root / "usr/share"
    azure = share / "kokage/azure"
    def copy(source, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    source = DESIGN / "tokens/kokage-tokens.json"
    copy(source, share / "kokage/design/kokage-tokens.json")
    copy(DESIGN / "tokens/kokage-ui-tokens.json", share / "kokage/design/kokage-ui-tokens.json")
    tokens = json.loads(source.read_bytes())
    for variant in ("light", "dark"):
        name = "Kokage-Azure-" + variant.title()
        icons = THEMES / "icons" / name
        # Remove retired aliases only inside the disposable image's app theme.
        for old in (share / "icons" / name / "scalable/apps").glob("*.svg"):
            if not (icons / old.relative_to(share / "icons" / name)).exists():
                old.unlink()
        shutil.copytree(icons, share / "icons" / name, dirs_exist_ok=True)
        shutil.copytree(THEMES / "fcitx5" / name, share / "fcitx5/themes" / name, dirs_exist_ok=True)
        copy(DESIGN / "logo/wordmark" / f"kokage-lockup-{variant}.svg", azure / f"wordmark-{variant}.svg")
        lxqt = THEMES / "lxqt" / name.lower()
        shutil.copytree(lxqt, share / "lxqt/themes" / lxqt.name, dirs_exist_ok=True)
        copy(THEMES / "lxqt/palettes" / (name + ".conf"), share / "lxqt/palettes" / (name + ".conf"))
        scheme = "KokageAzure" + variant.title() + ".colors"
        copy(THEMES / "kwin" / scheme, share / "color-schemes" / scheme)
        wall = THEMES / "wallpapers" / ("kokage-dapple-" + variant + ".svg")
        copy(wall, share / "backgrounds/kokage-azure" / ("azure-" + variant + ".svg"))
        copy(wall, azure / ("lock-" + variant + ".svg"))
        colors = tokens["themes"]["azure"][variant]
        terminal = share / "qtermwidget6/color-schemes" / ("KokageAzure" + variant.title() + ".colorscheme")
        if terminal.exists():
            settings = configparser.ConfigParser()
            settings.optionxform = str
            settings.read(terminal, encoding="utf-8")
            for role, token in (("Foreground", "text"), ("Background", "window"), ("Color0", "window"),
                                ("Color7", "text"), ("Color0Intense", "window"), ("Color7Intense", "text")):
                settings[role]["Color"] = ",".join(str(n) for n in bytes.fromhex(colors[token][1:]))
            with terminal.open("w", encoding="utf-8") as stream:
                settings.write(stream, space_around_delimiters=False)
        editor = share / "org.kde.syntax-highlighting/themes" / ("kokage-azure-" + variant + ".theme")
        editor.parent.mkdir(parents=True, exist_ok=True)
        editor.write_text(json.dumps(editor_theme(variant, colors), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        # PR11 has no GTK skin. Retain GTK's controls and map semantic roles.
        css = share / "themes" / name / "gtk-3.0/gtk.css"
        css.parent.mkdir(parents=True, exist_ok=True)
        base = "gtk-contained-dark.css" if variant == "dark" else "gtk-contained.css"
        css.write_text(f'@import url("resource:///org/gtk/libgtk/theme/Adwaita/{base}");\n'
                       f"window.background {{ background-color: {colors['window']}; color: {colors['text']}; }}\n"
                       f"entry {{ background-color: {colors['field']}; color: {colors['text']}; }}\n"
                       f"selection {{ background-color: {colors['accent']}; color: {colors['onAccent']}; }}\n"
                       + greeter_css(colors), encoding="utf-8")
    mark = DESIGN / "logo/kokage-mark-on-dark.svg"
    copy(mark, azure / "logo.svg")
    copy(DESIGN / "logo/kokage-app-tile-navy.svg", azure / "avatar-placeholder.svg")
    # Product tile for Kokage's own apps (Control Center system page, about boxes).
    copy(DESIGN / "logo/kokage-app-tile-navy.svg", azure / "app-tile.svg")
    greeter = share / "lightdm/lightdm-gtk-greeter.conf.d/50-kokage-azure.conf"
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(greeter, encoding="utf-8")
    cfg["greeter"]["font-name"] = tokens["type"]["ui"]["family"] + " " + str(tokens["type"]["roles"]["body"]["pt"])
    # design/system/README.md §1: host left, clock centre, input/a11y/session/power right.
    cfg["greeter"]["indicators"] = "~host;~spacer;~clock;~spacer;~layout;~a11y;~session;~power"
    cfg["greeter"]["clock-format"] = "%-m월 %-d일 (%a) %p %-I:%M"
    cfg["greeter"]["round-user-image"] = "true"
    cfg["greeter"]["icon-theme-name"] = "Kokage-Azure-Dark"
    with greeter.open("w", encoding="utf-8") as stream:
        cfg.write(stream, space_around_delimiters=False)
    fonts = ET.Element("fontconfig")
    for generic, role in (("sans-serif", "ui"), ("monospace", "mono")):
        alias = ET.SubElement(fonts, "alias")
        ET.SubElement(alias, "family").text = generic
        prefer = ET.SubElement(alias, "prefer")
        ET.SubElement(prefer, "family").text = tokens["type"][role]["family"]
    target = root / "etc/fonts/conf.d/60-kokage-fonts.conf"
    target.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(fonts).write(target, encoding="utf-8", xml_declaration=True)
    install_families(root, tokens)


FAMILY_TITLES = {"azure": "Azure", "sakura": "Sakura", "forest": "Forest", "mist": "Mist",
                 "sunset": "Sunset", "mono": "Mono", "heritage": "Heritage", "lumen": "Lumen", "shizuku": "Shizuku"}


def recolor_map(source, target):
    """Azure token value -> family value, hex and KDE "r,g,b" forms. Accent
    tokens win when two tokens share a value."""
    order = ["accent", "accentHover", "accentPressed", "accentDeco", "focus", "link", "iconAccent", "selection",
             "chip", "infoBg", "note", "noteBorder", "noteText"] + [k for k in source if k not in (
             "accent", "accentHover", "accentPressed", "accentDeco", "focus", "link", "iconAccent", "selection",
             "chip", "infoBg", "note", "noteBorder", "noteText")]
    mapping = {}
    for key in order:
        old, new = source.get(key), target.get(key)
        if isinstance(old, str) and isinstance(new, str) and old.startswith("#") and new.startswith("#"):
            mapping.setdefault(old.upper(), new.upper())
    return mapping


def recolor(text, mapping):
    import re
    def hexed(match):
        return mapping.get(match.group(0).upper(), match.group(0))
    text = re.sub(r"#[0-9A-Fa-f]{6}\b", hexed, text)
    decimal = {",".join(str(int(k[i:i + 2], 16)) for i in (1, 3, 5)): ",".join(str(int(v[i:i + 2], 16)) for i in (1, 3, 5))
               for k, v in mapping.items()}
    return re.sub(r"(?<![0-9,])(\d{1,3},\d{1,3},\d{1,3})(?![0-9,])", lambda m: decimal.get(m.group(1), m.group(1)), text)


def wallpaper_svg(family, mode, paint):
    """Kokage 'sunlight through shade' wallpaper in the family's colours. The
    Heritage family starts from a sky-to-morning gradient (Hiyori's clear day)."""
    top, middle, bottom = paint["gradient"]
    glow, deco, tint = paint["glow"], paint["deco"], paint["tint"]
    strength = 0.85 if mode == "light" else 0.35
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" width="2880" height="1800" preserveAspectRatio="xMidYMid slice"><title>Kokage {FAMILY_TITLES[family]} ({mode})</title><defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="0.55" stop-color="{middle}"/><stop offset="1" stop-color="{bottom}"/></linearGradient><radialGradient id="d0"><stop offset="0" stop-color="{glow}" stop-opacity="{strength}"/><stop offset="0.7" stop-color="{glow}" stop-opacity="0"/></radialGradient><radialGradient id="d1"><stop offset="0" stop-color="{tint}" stop-opacity="0.45"/><stop offset="0.7" stop-color="{tint}" stop-opacity="0"/></radialGradient><radialGradient id="d2"><stop offset="0" stop-color="{deco}" stop-opacity="0.14"/><stop offset="0.7" stop-color="{deco}" stop-opacity="0"/></radialGradient></defs><rect width="1440" height="900" fill="url(#bg)"/><ellipse cx="288" cy="666" rx="520" ry="300" fill="url(#d0)"/><ellipse cx="1152" cy="198" rx="380" ry="240" fill="url(#d1)"/><ellipse cx="864" cy="792" rx="260" ry="160" fill="url(#d2)"/></svg>
"""


def render_png(svg, png, width, height):
    import subprocess
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", str(width), "-h", str(height), str(svg), "-o", str(png)], check=True)


COLLECTIONS = ("lumen", "shizuku")


def collection_icons(root, fid, data):
    # Keep vendor app IDs and the system logo. Ship symbolic launchers in
    # small sizes and a quiet, consistent folder silhouette in icon view.
    ink = data["colors"]["text"]
    aliases = {"files": ("system-file-manager", "pcmanfm-qt"),
               "terminal": ("utilities-terminal", "qterminal"),
               "settings": ("preferences-system", "preferences-desktop"),
               "photos-" + fid: ("image-viewer", "lximage-qt")}
    for key, names in aliases.items():
        source = THEMES / "collections/symbols" / (key + ".svg")
        text = source.read_text(encoding="utf-8").replace("currentColor", ink)
        for kind in ("24x24", "scalable"):
            out = root / kind / "apps"
            out.mkdir(parents=True, exist_ok=True)
            for name in names:
                (out / (name + ".svg")).write_text(text, encoding="utf-8")
    back, top, bottom = data["folders"]
    image = (f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">'
             f'<defs><linearGradient id="f" x2="0" y2="1"><stop stop-color="{top}"/>'
             f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
             f'<path fill="{back}" d="M1 24Q1 16 9 16H35C42 16 42 24 50 24H91Q99 24 99 32V78Q99 87 90 87H10Q1 87 1 78Z"/>'
             '<rect x="5" y="28" width="90" height="50" rx="4" fill="#F8FAFF"/>'
             '<rect x="1" y="31" width="98" height="56" rx="7" fill="url(#f)"/></svg>\n')
    out = root / "scalable/places"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("folder", "folder-blue", "inode-directory"):
        (out / (name + ".svg")).write_text(image, encoding="utf-8")


def studio_surfaces(share, themes):
    """One set of native surfaces for every palette, including the original Azure."""
    for family in themes["families"]:
        for mode,variant in family["variants"].items():
            c=variant["colors"]
            name=f"Kokage-{FAMILY_TITLES[family['id']]}-{mode.title()}"
            lx=share/'lxqt/themes'/name.lower()
            css=share/'themes'/name/'gtk-3.0/gtk.css'
            if not lx.is_dir() or not css.is_file():
                continue
            # Deliberately omit tool-button backgrounds: the Qt style paints running
            # and active applications and switches between text and icon layouts.
            panel=lx/'lxqt-panel.qss'
            with panel.open('a',encoding='utf-8') as f:
                f.write("""
/* Studio shell */
LXQtPanel #BackgroundWidget {background:%(bar)s;border-top:1px solid %(border)s;}
LXQtPanel[position="Top"] #BackgroundWidget {border:0;border-bottom:1px solid %(line)s;}
LXQtPanel[position="Bottom"] #BackgroundWidget {background:%(surface)s;border:1px solid %(border)s;border-radius:16px;}
#WorldClockContent {background:transparent;color:%(text)s;border:0;padding:0 10px;margin:4px 5px;}
#TopLevelFancyMenu {background:%(surface)s;border-radius:16px;border:1px solid %(border)s;padding:10px;}
#TopLevelFancyMenu QLineEdit {background:%(window)s;color:%(text)s;border:1px solid %(line)s;border-radius:11px;min-height:25px;margin:5px 6px 10px 6px;padding:7px 13px;}
#TopLevelFancyMenu QLineEdit:focus {border:1px solid %(focus)s;background:%(surface)s;}
#TopLevelFancyMenu #AppView {border:0;background:%(surface)s;padding:3px;}
#TopLevelFancyMenu #CategoryView {background:%(window)s;border:0;border-radius:12px;padding:5px;}
#TopLevelFancyMenu #AppView::item, #TopLevelFancyMenu #CategoryView::item {min-height:32px;border-radius:9px;padding:4px 10px;margin:1px 2px;color:%(text)s;}
#TopLevelFancyMenu #AppView::item:selected, #TopLevelFancyMenu #CategoryView::item:selected {background:%(selection)s;color:%(text)s;font-weight:600;}
#TopLevelFancyMenu QToolButton:hover {background:%(rowHover)s;border-radius:9px;}
QMenu {padding:7px;border-radius:12px;}
QMenu::item {padding:9px 22px 9px 12px;border-radius:8px;}
QToolTip {border-radius:9px;padding:6px 10px;}
""" % c)
            (lx/'lxqt-notificationd.qss').write_text("""
Notification {background:%(surface)s;border:1px solid %(border)s;border-radius:15px;padding:9px;}
Notification QLabel {color:%(text)s;}
#summaryLabel {color:%(text)s;font-weight:600;font-size:15px;padding:2px 0;}
#bodyLabel {color:%(textSub)s;padding:3px 0 5px 0;}
#appLabel {color:%(accent)s;font-weight:600;font-size:12px;}
Notification QPushButton {color:%(text)s;background:%(window)s;border:1px solid %(line)s;border-radius:9px;padding:6px 14px;}
Notification QPushButton:hover, #closeButton:hover {background:%(selection)s;}
#closeButton {border:none;background:transparent;padding:4px;}
""" % c,encoding='utf-8')
            with css.open('a',encoding='utf-8') as f:
                f.write("""
/* Shared desktop controls, keeping the toolkit's focus and disabled states. */
window.background headerbar {background-image:none;background-color:%(bar)s;color:%(text)s;border-bottom:1px solid %(line)s;padding:5px 8px;}
window.background toolbar {background-color:%(bar)s;padding:4px;}
window.background button,window.background entry {border-radius:9px;}
window.background button.suggested-action {background-image:none;background-color:%(accent)s;color:%(onAccent)s;}
window.background .sidebar {background-color:%(window)s;color:%(text)s;padding:6px;}
window.background .sidebar row {border-radius:8px;padding:6px;}
window.background .sidebar row:selected {background-color:%(selection)s;color:%(text)s;}
window.background menu {border-radius:12px;padding:6px;}
window.background menuitem {padding:7px 12px;border-radius:7px;}
window.background menuitem:hover {background-color:%(selection)s;color:%(text)s;}
""" % c)
            studio_icons(share/'icons'/name,c,variant.get('folders'))


def studio_icons(root,c,folder):
    # Optically sized glyphs remain distinct at 18 px. Vendor icons stay intact.
    app_shapes=[
        (('system-file-manager','pcmanfm-qt'), '#4586ce', 'M4 17V7Q4 6 5 6H10L12 8H19Q20 8 20 9V17Q20 18 19 18H5Q4 18 4 17ZM5 10H19'),
        (('utilities-terminal','qterminal'), '#293953', 'M6 8L10 12L6 16M12 16H18'),
        (('preferences-system','preferences-desktop'), '#596b87', 'M5 8H8M12 8H19M5 16H12M16 16H19M8 8A2 2 0 1 1 12 8A2 2 0 1 1 8 8M12 16A2 2 0 1 1 16 16A2 2 0 1 1 12 16'),
        (('image-viewer','lximage-qt'), '#487f88', 'M5 16L9 11L12 14L15 10L19 16ZM8 7A1 1 0 1 1 10 7A1 1 0 1 1 8 7'),
        (('accessories-text-editor','featherpad','kokage-notes'), '#ab7849', 'M7 7H17M7 12H17M7 17H13'),
        (('utilities-system-monitor','qps'), '#496fa8', 'M4 13H8L11 6L14 18L16 13H20'),
        (('system-software-update',), '#5566ac', 'M12 5V15M8 11L12 15L16 11M6 16V19H18V16')]
    for names,tint,path in app_shapes:
        svg=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="48" height="48">'
             f'<rect x="1" y="1" width="22" height="22" rx="6" fill="{tint}"/>'
             f'<path d="{path}" stroke="white" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" fill="none"/></svg>\n')
        for size in ('24x24','scalable'):
            for name in names:
                target=root/size/'apps'/(name+'.svg')
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_text(svg,encoding='utf-8')
    back,top,bottom=folder or (c['accent'],c['accentDeco'],c['accent'])
    badges={'folder':'','folder-blue':'','inode-directory':'','folder-open':'',
        'folder-desktop':'M38 46H62V61H38ZM50 61V67M43 67H57',
        'folder-download':'M50 44V62M42 54L50 62L58 54M39 67H61',
        'folder-documents':'M41 44H55L60 49V68H41ZM46 55H55M46 61H53',
        'folder-pictures':'M37 47H63V66H37ZM38 63L46 55L51 59L56 53L62 60',
        'folder-music':'M45 60V48L59 45V57M45 60A4 4 0 1 1 37 60A4 4 0 1 1 45 60M59 57A4 4 0 1 1 51 57A4 4 0 1 1 59 57',
        'folder-videos':'M42 45L61 56L42 67Z'}
    for name,badge in badges.items():
        for size in ('16x16','scalable'):
            mark=f'<path d="{badge}" fill="none" stroke="{back}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>' if badge and size=='scalable' else ''
            svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">'
                 f'<defs><linearGradient id="face" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
                 f'<path fill="{back}" d="M3 23Q3 14 12 14H35C43 14 42 22 51 22H88Q97 22 97 31V75Q97 85 87 85H13Q3 85 3 75Z"/>'
                 f'<rect x="7" y="27" width="86" height="40" rx="5" fill="#f9fbff"/>'
                 f'<rect x="3" y="31" width="94" height="54" rx="9" fill="url(#face)"/>{mark}</svg>\n')
            target=root/size/'places'/(name+'.svg')
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(svg,encoding='utf-8')


def install_families(root, tokens):
    """Every theme family beyond Azure, derived from the Azure assets by
    recolouring (scripts/generate-themes.py owns the colours). Icon themes
    contain only the files whose colours change and inherit the rest."""
    share = root / "usr/share"
    themes = json.loads((DESIGN / "tokens/kokage-themes.json").read_bytes())
    target_json = share / "kokage/design/kokage-themes.json"
    target_json.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(DESIGN / "tokens/kokage-themes.json", target_json)
    azure = tokens["themes"]["azure"]
    for family in themes["families"]:
        fid = family["id"]
        title = FAMILY_TITLES[fid]
        for mode, data in family["variants"].items():
            colors = data["colors"]
            name = f"Kokage-{title}-{mode.title()}"
            backgrounds = share / "backgrounds/kokage"
            backgrounds.mkdir(parents=True, exist_ok=True)
            svg = backgrounds / f"{fid}-{mode}.svg"
            if fid == "azure":
                shutil.copyfile(THEMES / "wallpapers" / f"kokage-dapple-{mode}.svg", svg)
            else:
                svg.write_text(wallpaper_svg(fid, mode, data["wallpaper"]), encoding="utf-8")
            desktop = backgrounds / f"{fid}-{mode}.png"
            lock = share / "kokage/azure" / f"lock-{fid}-{mode}.png"
            if fid in COLLECTIONS:
                source_image = THEMES / "collections" / desktop.name
                shutil.copyfile(source_image, desktop)
                shutil.copyfile(source_image, lock)
            else:
                render_png(svg, desktop, 2560, 1600)
                render_png(svg, lock, 1920, 1200)
            if fid == "azure":
                continue
            mapping = recolor_map(azure[mode], colors)
            source = f"Kokage-Azure-{mode.title()}"
            # Icons: changed files only; everything else is inherited.
            icons = share / "icons" / name
            for path in (THEMES / "icons" / source).rglob("*.svg"):
                if path.name.startswith(("start-here", "distributor-logo")):
                    continue  # the Kokage mark keeps the brand colours
                text = path.read_text(encoding="utf-8")
                changed = recolor(text, mapping)
                if changed != text:
                    out = icons / path.relative_to(THEMES / "icons" / source)
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_text(changed, encoding="utf-8")
            index = (THEMES / "icons" / source / "index.theme").read_text(encoding="utf-8")
            index = index.replace(f"Name={source}", f"Name={name}").replace("Inherits=breeze,hicolor", f"Inherits={source},breeze,hicolor")
            (icons / "index.theme").parent.mkdir(parents=True, exist_ok=True)
            (icons / "index.theme").write_text(index.replace("Kokage Azure", f"Kokage {title}"), encoding="utf-8")
            if fid in COLLECTIONS:
                collection_icons(icons, fid, data)
            # LXQt theme, palette, KDE colours, input method, terminal: recoloured copies.
            for source_dir, target_dir in ((THEMES / "lxqt" / source.lower(), share / "lxqt/themes" / name.lower()),
                                           (THEMES / "fcitx5" / source, share / "fcitx5/themes" / name)):
                for path in source_dir.iterdir():
                    out = target_dir / path.name
                    out.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        out.write_text(recolor(path.read_text(encoding="utf-8"), mapping).replace("Kokage Azure", f"Kokage {title}")
                                       .replace(source, name), encoding="utf-8")
                    except UnicodeDecodeError:
                        shutil.copyfile(path, out)
            pal = (THEMES / "lxqt/palettes" / f"{source}.conf").read_text(encoding="utf-8")
            pal = recolor(pal, mapping).replace("Kokage Azure", f"Kokage {title}")
            if fid in COLLECTIONS:
                # Shared Azure source colours can map to different target roles.
                roles = {"base_color": "surface", "window_color": "window",
                         "highlight_color": "accent", "highlighted_text_color": "onAccent",
                         "text_color": "text", "window_text_color": "text", "link_color": "link",
                         "link_visited_color": "linkVisited"}
                pal = "[Palette]\n" + "".join(f"{key}={colors[role]}\n" for key, role in roles.items())
            (share / "lxqt/palettes" / f"{name}.conf").write_text(pal, encoding="utf-8")
            scheme = (THEMES / "kwin" / f"KokageAzure{mode.title()}.colors").read_text(encoding="utf-8")
            scheme = recolor(scheme, mapping).replace("Kokage Azure", f"Kokage {title}").replace(f"KokageAzure{mode.title()}", f"Kokage{title}{mode.title()}")
            (share / "color-schemes" / f"Kokage{title}{mode.title()}.colors").write_text(scheme, encoding="utf-8")
            terminal = share / "qtermwidget6/color-schemes" / f"KokageAzure{mode.title()}.colorscheme"
            if terminal.exists():
                text = recolor(terminal.read_text(encoding="utf-8"), mapping).replace("Kokage Azure", f"Kokage {title}")
                (terminal.parent / f"Kokage{title}{mode.title()}.colorscheme").write_text(text, encoding="utf-8")
            editor = share / "org.kde.syntax-highlighting/themes" / f"kokage-{fid}-{mode}.theme"
            theme = editor_theme(mode, colors)
            theme["metadata"]["name"] = f"Kokage {title} {mode.title()}"
            editor.write_text(json.dumps(theme, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            css = share / "themes" / name / "gtk-3.0/gtk.css"
            css.parent.mkdir(parents=True, exist_ok=True)
            base = "gtk-contained-dark.css" if mode == "dark" else "gtk-contained.css"
            css.write_text(f'@import url("resource:///org/gtk/libgtk/theme/Adwaita/{base}");\n'
                           f"window.background {{ background-color: {colors['window']}; color: {colors['text']}; }}\n"
                           f"entry {{ background-color: {colors['field']}; color: {colors['text']}; }}\n"
                           f"selection {{ background-color: {colors['accent']}; color: {colors['onAccent']}; }}\n", encoding="utf-8")

    # QTermWidget6 reads both normal and intense foreground/background roles.
    # Missing intense roles produced empty-color warnings and black fallbacks.
    # Reuse the corresponding existing semantic color; do not invent new hues.
    for terminal in (share / "qtermwidget6/color-schemes").glob("Kokage*.colorscheme"):
        settings = configparser.ConfigParser()
        settings.optionxform = str
        settings.read(terminal, encoding="utf-8")
        for role in ("Foreground", "Background"):
            if not settings.has_section(role + "Intense"):
                settings[role + "Intense"] = {"Color": settings[role]["Color"]}
        with terminal.open("w", encoding="utf-8") as stream:
            settings.write(stream, space_around_delimiters=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    if not (args.root / "usr/share/kokage/kwin-session").is_file():
        parser.error("LXQt + KWin build tree required")
    install(args.root)
