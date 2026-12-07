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
#panel_window menubar > menuitem {{ padding: 4px 8px; border-radius: 6px; }}
#panel_window menubar > menuitem:hover {{ background-color: {c['rowHover']}; }}
#login_window {{ background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']}; border-radius: 16px; padding: 24px 28px; box-shadow: none; }}
#content_frame, #buttonbox_frame, #user_image_border {{ background: transparent; border: 0; box-shadow: none; padding: 0; }}
#login_window label {{ color: {c['textSub']}; }}
#login_window entry {{ min-width: 280px; min-height: 26px; padding: 6px 12px; margin: 4px 0; border-radius: 8px; border: 1px solid {c['strokeStrong']}; background-color: {c['surface']}; color: {c['text']}; box-shadow: none; }}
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    if not (args.root / "usr/share/kokage/kwin-session").is_file():
        parser.error("LXQt + KWin build tree required")
    install(args.root)
