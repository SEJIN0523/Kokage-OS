#!/usr/bin/env python3
"""Kokage OS 디자인 산출물 생성기.

design/tokens/kokage-tokens.json 하나를 원본으로 삼아 다음을 다시 만든다.
  design/logo/         확정 로고(해 속의 그늘 — 다듬은 안) SVG 변형과 앱 타일
  design/icons/        24px 격자 원본 글리프(currentColor)
  design/contrast-report.md   WCAG 2.2 명도 대비 검사 결과
  themes/              LXQt 팔레트·패널 QSS, Openbox, KWin 색 구성, 아이콘 테마, 배경화면

표준 라이브러리만 쓴다. --png를 주면 rsvg-convert로 build/design/에 PNG를 만든다(커밋하지 않음).
사용법: python3 design/tools/build_assets.py [--check | --png]
  --check  파일을 쓰지 않고 대비 기준 미달만 검사한다(미달 시 종료 코드 1).
"""
import json
import math
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOKENS = json.loads((ROOT / "design/tokens/kokage-tokens.json").read_text(encoding="utf-8"))
BRAND = {k: v["hex"] for k, v in TOKENS["brand"].items()}
AZ = TOKENS["themes"]["azure"]
WRITTEN = []


def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    WRITTEN.append(rel)


# ---------------------------------------------------------------- 로고 작도
def _f(n):
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def circle_path(cx, cy, r):
    return f"M{_f(cx - r)} {_f(cy)}a{_f(r)} {_f(r)} 0 1 0 {_f(2 * r)} 0a{_f(r)} {_f(r)} 0 1 0 {_f(-2 * r)} 0z"


def drop_path(cx, cy, r, apex_y):
    """물방울 = 원 + 꼭짓점(cx, apex_y)에서 그은 두 접선."""
    a = math.acos(r / (cy - apex_y))
    tx, ty = r * math.sin(a), r * math.cos(a)
    return (f"M{_f(cx)} {_f(apex_y)}L{_f(cx + tx)} {_f(cy - ty)}"
            f"A{_f(r)} {_f(r)} 0 1 1 {_f(cx - tx)} {_f(cy - ty)}Z")


L = TOKENS["logo"]
MARK = circle_path(**L["sun"]) + drop_path(L["drop"]["cx"], L["drop"]["cy"], L["drop"]["r"], L["drop"]["apexY"])
SMALL = circle_path(**L["small"]["sun"]) + drop_path(L["small"]["drop"]["cx"], L["small"]["drop"]["cy"],
                                                     L["small"]["drop"]["r"], L["small"]["drop"]["apexY"])
GRAD_TOP, GRAD_BOTTOM = L["fills"]["onDark"]["gradient"]


def mark_svg(fill, d=MARK, title="Kokage", size=None, uid=""):
    dims = f' width="{size}" height="{size}"' if size else ""
    defs = ""
    if fill == "gradient":
        defs = (f'<defs><linearGradient id="kg{uid}" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" stop-color="{GRAD_TOP}"/><stop offset="1" stop-color="{GRAD_BOTTOM}"/>'
                f'</linearGradient></defs>')
        fill = f"url(#kg{uid})"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"{dims} role="img">'
            f'<title>{title}</title>{defs}<path d="{d}" fill="{fill}" fill-rule="evenodd"/></svg>')


def tile_svg(kind, uid=""):
    t = L["appTiles"][kind]
    rx = _f(100 * L["appTiles"]["radiusRatio"])
    scale = L["appTiles"]["markRatio"]
    off = _f(50 - 50 * scale)
    defs, bg = [], t["background"]
    if len(bg) == 2:
        # CSS linear-gradient(160deg) ≈ 위(살짝 왼쪽) → 아래(살짝 오른쪽)
        ang = math.radians(t["angle"] - 90)
        dx, dy = math.cos(ang) / 2, math.sin(ang) / 2
        defs.append(f'<linearGradient id="bg{uid}" x1="{_f(0.5 - dx)}" y1="{_f(0.5 - dy)}" x2="{_f(0.5 + dx)}" y2="{_f(0.5 + dy)}">'
                    f'<stop offset="0" stop-color="{bg[0]}"/><stop offset="1" stop-color="{bg[1]}"/></linearGradient>')
        bg_fill = f"url(#bg{uid})"
    else:
        bg_fill = bg[0]
    mark_fill = t["mark"]
    if mark_fill == "onDark":
        defs.append(f'<linearGradient id="kg{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GRAD_TOP}"/>'
                    f'<stop offset="1" stop-color="{GRAD_BOTTOM}"/></linearGradient>')
        mark_fill = f"url(#kg{uid})"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img"><title>Kokage OS</title>'
            f'<defs>{"".join(defs)}</defs><rect width="100" height="100" rx="{rx}" fill="{bg_fill}"/>'
            f'<path d="{MARK}" fill="{mark_fill}" fill-rule="evenodd" transform="translate({off} {off}) scale({_f(scale)})"/></svg>')


def construction_svg():
    d = L["drop"]
    a = math.acos(d["r"] / (d["cy"] - d["apexY"]))
    tx, ty = d["r"] * math.sin(a), d["r"] * math.cos(a)
    grid = "".join(f'<path d="M{i} 0V100M0 {i}H100"/>' for i in range(0, 101, 10))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 108 108" width="432" height="432" role="img">'
            f'<title>Kokage 로고 작도</title><rect x="-4" y="-4" width="108" height="108" fill="#FFFFFF"/>'
            f'<g stroke="#E6ECF5" stroke-width="0.4" fill="none">{grid}</g>'
            f'<path d="{circle_path(**L["sun"])}" fill="#5195E1" fill-opacity="0.14" stroke="#5195E1" stroke-width="0.6"/>'
            f'<path d="{circle_path(d["cx"], d["cy"], d["r"])}" fill="none" stroke="#1C2747" stroke-width="0.5" stroke-dasharray="1.5 1.5"/>'
            f'<path d="M{d["cx"]} {d["apexY"]}L{_f(d["cx"] + tx)} {_f(d["cy"] - ty)}M{d["cx"]} {d["apexY"]}L{_f(d["cx"] - tx)} {_f(d["cy"] - ty)}'
            f'M{d["cx"]} {d["apexY"]}V{d["cy"]}" fill="none" stroke="#1C2747" stroke-width="0.5"/>'
            f'<path d="M46 50h8M50 46v8" stroke="#E0683A" stroke-width="0.6"/>'
            f'<path d="M44 {d["centroidY"]}h12" stroke="#2F6DB8" stroke-width="0.6" stroke-dasharray="1 1"/>'
            f'<path d="{drop_path(d["cx"], d["cy"], d["r"], d["apexY"])}" fill="#FFFFFF" fill-opacity="0.7" stroke="#1C2747" stroke-width="0.7"/></svg>')


def build_logo():
    f = L["fills"]
    write("design/logo/kokage-mark.svg", mark_svg(f["onLight"]))
    write("design/logo/kokage-mark-on-dark.svg", mark_svg("gradient"))
    write("design/logo/kokage-mark-mono.svg", mark_svg(f["mono"]))
    write("design/logo/kokage-mark-white.svg", mark_svg(f["onBlue"]))
    write("design/logo/kokage-mark-small.svg", mark_svg(f["onLight"], SMALL, "Kokage (16~24px)"))
    write("design/logo/kokage-mark-small-on-dark.svg", mark_svg(f["onDarkSmall"], SMALL, "Kokage (16~24px)"))
    write("design/logo/kokage-mark-current.svg", mark_svg("currentColor"))
    for kind in ("navy", "blue", "sky"):
        write(f"design/logo/kokage-app-tile-{kind}.svg", tile_svg(kind))
    write("design/logo/kokage-construction.svg", construction_svg())


# ---------------------------------------------------------------- 아이콘
# 캔버스 '아이콘' 보드: [기본 선들, 강조 선들]. 24px 격자, 선 1.8, 둥근 끝.
GLYPHS = {
    "files":    (["M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"], ["M3 10.5h18"]),
    "editor":   (["M7 3h7l4 4v14H7z", "M14 3v4h4"], ["M10 12h5M10 16h3"]),
    "notes":    (["M5 5h14v9l-5 5H5z", "M14 19v-5h5"], ["M10 7.5c0 0-2 2.4-2 3.5a2 2 0 0 0 4 0c0-1.1-2-3.5-2-3.5z"]),
    "settings": (["M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M5.6 18.4l1.8-1.8M16.6 7.4l1.8-1.8"],
                 ["M12 8.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7z"]),
    "terminal": (["M4 5h16v14H4z"], ["M8 10l3 2-3 2M13 15h3"]),
    "browser":  (["M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z", "M3 12h18"], ["M12 3c3 3 3 15 0 18c-3-3-3-15 0-18z"]),
    "monitor":  (["M4 16a8 8 0 1 1 16 0", "M4 19h16"], ["M12 16l4-5"]),
    "power":    (["M3.5 8h14v8h-14z", "M20 11v2"], ["M10.5 9.5c0 0-1.8 2.2-1.8 3.1a1.8 1.8 0 0 0 3.6 0c0-.9-1.8-3.1-1.8-3.1z"]),
    "update":   (["M20 12a8 8 0 1 1-2.3-5.6", "M20 4v4h-4"], ["M12 8v4.5l3 2"]),
    "photos":   (["M4 5h16v14H4z", "M15 8a1.5 1.5 0 1 0 0.01 0"], ["M4 16l5-5 4 4 3-3 4 4"]),
}
GLYPH_KO = {"files": "파일", "editor": "메모장", "notes": "메모", "settings": "설정", "terminal": "터미널",
            "browser": "브라우저", "monitor": "자원", "power": "배터리 · 전원", "update": "업데이트", "photos": "사진"}
# freedesktop 아이콘 이름 및 Debian 13 LXQt 기본 앱의 Icon= 값. 브랜드 아이콘(Firefox 등)은 덮어쓰지 않는다.
ICON_NAMES = {
    "files": ["system-file-manager", "pcmanfm-qt"],
    "editor": ["accessories-text-editor", "featherpad"],
    "notes": ["kokage-notes"],
    "settings": ["preferences-system", "preferences-desktop"],
    "terminal": ["utilities-terminal", "qterminal"],
    "browser": ["web-browser"],
    "monitor": ["utilities-system-monitor", "qps"],
    "power": ["preferences-system-power-management", "preferences-system-power"],
    "update": ["system-software-update"],
    "photos": ["image-viewer", "lximage-qt"],
}
TRAY = {
    "network-wireless": ["M2 9a15 15 0 0 1 20 0M5 13a10 10 0 0 1 14 0M8.5 16.5a5 5 0 0 1 7 0M12 20h.01"],
    "audio-volume": ["M11 5L6 9H2v6h4l5 4zM15.5 8.5a5 5 0 0 1 0 7"],
    "bluetooth": ["M7 7l10 10-5 5V2l5 5L7 17"],
    "battery": ["M2.5 8h16v8h-16zM21 11v2"],
    "system-shutdown": ["M12 3v8M6.4 6.4a8 8 0 1 0 11.2 0"],
}


def glyph_paths(key, base, accent, width=1.8):
    b, a = GLYPHS[key]
    return (f'<g fill="none" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">'
            + "".join(f'<path d="{d}" stroke="{base}"/>' for d in b)
            + "".join(f'<path d="{d}" stroke="{accent}"/>' for d in a) + "</g>")


def icon_small(key, c):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">'
            f'{glyph_paths(key, c["iconBase"], c["iconAccent"])}</svg>')


def icon_tile(key, c):
    # 캔버스: 88px 타일(반경 24) 안에 48px 글리프 → 96 격자에 4px 여백.
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="96" height="96">'
            f'<rect x="4.5" y="4.5" width="87" height="87" rx="23.5" fill="{c["tile"]}" stroke="{c["tileBorder"]}"/>'
            f'<g transform="translate(24 24) scale(2)">{glyph_paths(key, c["iconBase"], c["iconAccent"])}</g></svg>')


def build_icons():
    for key in GLYPHS:
        write(f"design/icons/glyphs/{key}.svg",
              f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">'
              f'<!-- {GLYPH_KO[key]}: 기본 선 currentColor, 강조 선 #5195E1 -->'
              f'{glyph_paths(key, "currentColor", BRAND["blue"])}</svg>')
    for name, ds in TRAY.items():
        write(f"design/icons/tray/{name}.svg",
              f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16">'
              f'<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
              + "".join(f'<path d="{d}"/>' for d in ds) + "</g></svg>")

    for mode, inherit in (("light", "breeze"), ("dark", "breeze-dark")):
        theme = f"Kokage-Azure-{mode.title()}"
        c = AZ[mode]
        base = f"themes/icons/{theme}"
        _ = inherit
        # index.theme는 build_icons.py가 모든 디렉터리(apps · status · places · mimetypes · devices)를 포함해 쓴다.
        for key, names in ICON_NAMES.items():
            for n in names:
                write(f"{base}/24x24/apps/{n}.svg", icon_small(key, c))
                write(f"{base}/scalable/apps/{n}.svg", icon_tile(key, c))
        small_fill = c["logoSmall"]
        big = mark_svg("gradient" if mode == "dark" else c["logo"])
        for n in ("start-here", "start-here-kokage", "distributor-logo", "distributor-logo-kokage"):
            write(f"{base}/24x24/apps/{n}.svg", mark_svg(small_fill, SMALL))
            write(f"{base}/scalable/apps/{n}.svg", big)


# ---------------------------------------------------------------- 색 유틸
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_csv(h):
    return ",".join(str(v) for v in rgb(h))


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    ra, rb = rgb(a), rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ra, rb))


# ---------------------------------------------------------------- LXQt
def lxqt_palette(mode):
    c = AZ[mode]
    return "\n".join([
        f"# Kokage Azure {mode.title()} — LXQt 위젯 팔레트 (설정 > 모양 > 위젯 스타일 > 팔레트)",
        "[Palette]",
        f"base_color={c['surface']}",
        f"highlight_color={c['accent']}",
        f"highlighted_text_color={c['onAccent']}",
        f"link_color={c['link']}",
        f"link_visited_color={c['linkVisited']}",
        f"text_color={c['text']}",
        f"window_color={c['window']}",
        f"window_text_color={c['text']}",
    ])


def panel_qss(mode):
    c = AZ[mode]
    return f"""/* Kokage Azure {mode.title()} — lxqt-panel
 * 원칙: 블러·그림자·반투명 없음. 1px 선과 명도 차이로만 구분한다.
 * 기본 배치는 위쪽 34px 띠(panel.conf position=Top, panelSize=34). */

LXQtPanel #BackgroundWidget {{
    background-color: {c['bar']};
    border: 0;
    border-bottom: 1px solid {c['border']};
}}
/* 아래 도크: 둥근 섬 — 표면색 + 1px 테두리 (모양은 Kokage 스타일의 12px 마스크) */
LXQtPanel[position="Bottom"] #BackgroundWidget {{
    background-color: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 12px;
}}

LXQtPanel QToolButton,
LXQtPanel QLabel {{
    color: {c['text']};
}}
LXQtPanel QToolButton {{
    border: 0;
    border-radius: 8px;
    padding: 2px 6px;
    margin: 3px 1px;
    background: transparent;
}}
LXQtPanel QToolButton:hover {{
    background-color: {c['chip']};
}}
LXQtPanel QToolButton:pressed {{
    background-color: {c['selection']};
}}

/* 작업 표시줄: 지금 창은 2px 강조 밑줄, 나머지는 보조 글자색 */
#TaskBar QToolButton {{
    color: {c['textSub']};
    padding: 0 10px;
    border-radius: 0;
    border-bottom: 2px solid transparent;
}}
#TaskBar QToolButton:hover {{
    color: {c['text']};
    background-color: {c['chip']};
    border-radius: 8px;
}}
#TaskBar QToolButton:checked {{
    color: {c['text']};
    background: transparent;
    border-bottom: 2px solid {c['accentDeco']};
}}
#TaskBar QToolButton[urgent="true"] {{
    color: {c['text']};
    border-bottom: 2px solid {c['warning']};
}}

#DesktopSwitch QToolButton:checked {{
    background-color: {c['selection']};
    color: {c['text']};
}}

#WorldClock QLabel, #WorldClockContent QLabel {{
    color: {c['text']};
    padding: 0 6px;
}}

/* 앱 런처 (fancymenu) — 검색 알약, 목록 행 32px, 선택은 selection 색 */
#TopLevelFancyMenu {{
    background-color: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 12px;
}}
#TopLevelFancyMenu QLineEdit {{
    background-color: {c['surfaceSunken']};
    border: 1px solid {c['line']};
    border-radius: 17px;
    padding: 6px 14px;
    min-height: 20px;
}}
#TopLevelFancyMenu QLineEdit:focus {{
    background-color: {c['surface']};
    border: 2px solid {c['focus']};
}}
#TopLevelFancyMenu #AppView, #TopLevelFancyMenu #CategoryView {{
    background: transparent;
    border: 0;
}}
#TopLevelFancyMenu #CategoryView {{
    border-left: 1px solid {c['line']};
}}
#TopLevelFancyMenu #AppView::item, #TopLevelFancyMenu #CategoryView::item {{
    color: {c['text']};
    padding: 4px 8px;
    min-height: 26px;
    border-radius: 6px;
}}
#TopLevelFancyMenu #AppView::item:hover, #TopLevelFancyMenu #CategoryView::item:hover {{
    background-color: {c['rowHover']};
}}
#TopLevelFancyMenu #AppView::item:selected, #TopLevelFancyMenu #CategoryView::item:selected {{
    background-color: {c['selection']};
    color: {c['text']};
}}
#TopLevelFancyMenu QToolButton {{
    border-radius: 8px;
    padding: 6px;
    margin: 0;
}}

QToolTip {{
    background-color: {c['tooltipBg']};
    color: {c['tooltipText']};
    border: 1px solid {c['tooltipBorder']};
    border-radius: 7px;
    padding: 4px 8px;
}}

QMenu {{
    background-color: {c['surfaceRaised']};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 24px 6px 10px;
    border-radius: 6px;
}}
QMenu::item:selected {{
    background-color: {c['selection']};
    color: {c['text']};
}}
QMenu::item:disabled {{
    color: {c['disabled']};
}}
QMenu::separator {{
    height: 1px;
    background: {c['line']};
    margin: 4px 8px;
}}

QLineEdit {{
    background-color: {c['field']};
    color: {c['text']};
    border: 1px solid {c['strokeStrong']};
    border-radius: 8px;
    padding: 3px 8px;
    selection-background-color: {c['accent']};
    selection-color: {c['onAccent']};
}}
QLineEdit:focus {{
    border: 1px solid {c['focus']};
}}
"""


def notification_qss(mode):
    c = AZ[mode]
    return f"""/* Kokage Azure {mode.title()} — lxqt-notificationd */
Notification {{
    background-color: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 12px;
}}
Notification QLabel {{
    color: {c['text']};
}}
#summaryLabel {{
    color: {c['text']};
    font-weight: bold;
}}
#bodyLabel, #appLabel {{
    color: {c['textSub']};
}}
Notification QPushButton {{
    background-color: {c['surface']};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: 8px;
    padding: 4px 12px;
}}
Notification QPushButton:hover {{
    background-color: {c['chip']};
}}
#closeButton {{
    border: 0;
    background: transparent;
}}
"""


def build_lxqt():
    for mode in ("light", "dark"):
        c = AZ[mode]
        base = f"themes/lxqt/kokage-azure-{mode}"
        write(f"{base}/lxqt-panel.qss", panel_qss(mode))
        write(f"{base}/lxqt-notificationd.qss", notification_qss(mode))
        write(f"{base}/mainmenu.svg", mark_svg(c["logoSmall"], SMALL))
        write(f"themes/lxqt/palettes/Kokage-Azure-{mode.title()}.conf", lxqt_palette(mode))


# ---------------------------------------------------------------- Openbox
def openbox_themerc(mode):
    c = AZ[mode]
    dim = c["disabled"]
    lines = [
        f"# Kokage Azure {mode.title()} — Openbox 3",
        "# 평평한 단색, 1px 테두리, 그림자 없음. 글꼴은 rc.xml에서 Noto Sans CJK KR 지정.",
        "border.width: 1",
        "padding.width: 6",
        "padding.height: 5",
        "window.handle.width: 0",
        "window.client.padding.width: 0",
        "window.client.padding.height: 0",
        "window.label.text.justify: left",
        "menu.overlap: 0",
        "menu.separator.width: 1",
        "menu.separator.padding.width: 8",
        "menu.separator.padding.height: 3",
        "",
        f"window.active.border.color: {c['border']}",
        f"window.inactive.border.color: {c['line']}",
        f"window.active.client.color: {c['window']}",
        f"window.inactive.client.color: {c['window']}",
        "window.active.title.bg: flat solid",
        f"window.active.title.bg.color: {c['surface']}",
        "window.inactive.title.bg: flat solid",
        f"window.inactive.title.bg.color: {c['window']}",
        f"window.active.title.separator.color: {c['line']}",
        f"window.inactive.title.separator.color: {c['line']}",
        "window.active.label.bg: parentrelative",
        f"window.active.label.text.color: {c['text']}",
        "window.inactive.label.bg: parentrelative",
        f"window.inactive.label.text.color: {c['textSub']}",
        "window.active.handle.bg: flat solid",
        f"window.active.handle.bg.color: {c['surface']}",
        "window.inactive.handle.bg: flat solid",
        f"window.inactive.handle.bg.color: {c['window']}",
        "window.active.grip.bg: flat solid",
        f"window.active.grip.bg.color: {c['surface']}",
        "window.inactive.grip.bg: flat solid",
        f"window.inactive.grip.bg.color: {c['window']}",
    ]
    for state, img in (("active", c["textSub"]), ("inactive", dim)):
        lines += [
            f"window.{state}.button.unpressed.bg: parentrelative",
            f"window.{state}.button.unpressed.image.color: {img}",
            f"window.{state}.button.hover.bg: flat solid",
            f"window.{state}.button.hover.bg.color: {c['chip']}",
            f"window.{state}.button.hover.image.color: {c['text']}",
            f"window.{state}.button.pressed.bg: flat solid",
            f"window.{state}.button.pressed.bg.color: {c['selection']}",
            f"window.{state}.button.pressed.image.color: {c['text']}",
            f"window.{state}.button.disabled.bg: parentrelative",
            f"window.{state}.button.disabled.image.color: {mix(dim, c['window'], 0.4)}",
            f"window.{state}.button.toggled.unpressed.bg: parentrelative",
            f"window.{state}.button.toggled.unpressed.image.color: {c['accentDeco']}",
            f"window.{state}.button.toggled.hover.bg: flat solid",
            f"window.{state}.button.toggled.hover.bg.color: {c['chip']}",
            f"window.{state}.button.toggled.hover.image.color: {c['accentDeco']}",
            f"window.{state}.button.toggled.pressed.bg: flat solid",
            f"window.{state}.button.toggled.pressed.bg.color: {c['selection']}",
            f"window.{state}.button.toggled.pressed.image.color: {c['accentDeco']}",
        ]
    lines += [
        "",
        "menu.border.width: 1",
        f"menu.border.color: {c['border']}",
        "menu.title.bg: flat solid",
        f"menu.title.bg.color: {c['window']}",
        f"menu.title.text.color: {c['textSub']}",
        "menu.title.text.justify: left",
        "menu.items.bg: flat solid",
        f"menu.items.bg.color: {c['surface']}",
        f"menu.items.text.color: {c['text']}",
        f"menu.items.disabled.text.color: {dim}",
        "menu.items.active.bg: flat solid",
        f"menu.items.active.bg.color: {c['selection']}",
        f"menu.items.active.text.color: {c['text']}",
        f"menu.items.active.disabled.text.color: {dim}",
        f"menu.separator.color: {c['line']}",
        "",
        "osd.border.width: 1",
        f"osd.border.color: {c['border']}",
        "osd.bg: flat solid",
        f"osd.bg.color: {c['surface']}",
        "osd.label.bg: parentrelative",
        f"osd.label.text.color: {c['text']}",
        "osd.hilight.bg: flat solid",
        f"osd.hilight.bg.color: {c['accentDeco']}",
        "osd.unhilight.bg: flat solid",
        f"osd.unhilight.bg.color: {c['track']}",
        "osd.button.unpressed.bg: flat solid",
        f"osd.button.unpressed.bg.color: {c['surface']}",
        f"osd.button.unpressed.text.color: {c['text']}",
        "osd.button.focused.bg: flat solid",
        f"osd.button.focused.bg.color: {c['selection']}",
        f"osd.button.focused.text.color: {c['text']}",
        f"osd.button.focused.box.color: {c['focus']}",
        "osd.button.pressed.bg: flat solid",
        f"osd.button.pressed.bg.color: {c['chip']}",
        f"osd.button.pressed.text.color: {c['text']}",
    ]
    return "\n".join(lines)


def build_openbox():
    for mode in ("light", "dark"):
        write(f"themes/openbox/Kokage-Azure-{mode.title()}/openbox-3/themerc", openbox_themerc(mode))


# ---------------------------------------------------------------- KWin / KDE 색 구성
def kde_colors(mode):
    c = AZ[mode]
    name = f"Kokage Azure {mode.title()}"
    common = {
        "ForegroundNormal": c["text"], "ForegroundInactive": c["textSub"], "ForegroundActive": c["accentDeco"],
        "ForegroundLink": c["link"], "ForegroundVisited": c["linkVisited"], "ForegroundNegative": c["danger"],
        "ForegroundNeutral": c["warning"], "ForegroundPositive": c["success"],
        "DecorationFocus": c["focus"], "DecorationHover": c["accentDeco"],
    }

    def section(title, bg, alt, extra=None):
        vals = dict(common, BackgroundNormal=bg, BackgroundAlternate=alt)
        if extra:
            vals.update(extra)
        return [f"[{title}]"] + [f"{k}={rgb_csv(v)}" for k, v in sorted(vals.items())] + [""]

    out = [f"# {name} — KDE/KWin 색 구성 (KWin 창 장식과 Qt 앱 공용)", ""]
    out += section("Colors:Window", c["window"], c["surface"])
    out += section("Colors:View", c["surface"], mix(c["surface"], c["window"], 0.5))
    out += section("Colors:Button", c["surface"], c["chip"])
    out += section("Colors:Selection", c["accent"], c["selection"],
                   {"ForegroundNormal": c["onAccent"], "ForegroundInactive": c["onAccent"], "ForegroundActive": c["onAccent"]})
    out += section("Colors:Tooltip", c["surface"], c["window"])
    out += section("Colors:Header", c["surface"], c["window"])
    out += section("Colors:Complementary", AZ["dark"]["bar"], AZ["dark"]["surface"],
                   {"ForegroundNormal": AZ["dark"]["text"], "ForegroundInactive": AZ["dark"]["textSub"]})
    out += ["[General]", f"ColorScheme=KokageAzure{mode.title()}", f"Name={name}", "shadeSortColumn=false", ""]
    out += ["[KDE]", "contrast=4", ""]
    out += ["[WM]",
            f"activeBackground={rgb_csv(c['surface'])}",
            f"activeBlend={rgb_csv(c['surface'])}",
            f"activeForeground={rgb_csv(c['text'])}",
            f"inactiveBackground={rgb_csv(c['window'])}",
            f"inactiveBlend={rgb_csv(c['window'])}",
            f"inactiveForeground={rgb_csv(c['textSub'])}"]
    return "\n".join(out)


def build_kwin():
    for mode in ("light", "dark"):
        write(f"themes/kwin/KokageAzure{mode.title()}.colors", kde_colors(mode))


# ---------------------------------------------------------------- 배경화면
DAPPLE = {
    # (가로 비율, 세로 비율, rx, ry, 색, 진하기) — 캔버스 '바탕화면' 보드의 radial-gradient 세 개
    "dark": [(0.20, 0.74, 520, 300, "#5195E1", 0.14), (0.80, 0.22, 360, 220, "#A8D8F6", 0.09), (0.62, 0.88, 240, 150, "#5195E1", 0.08)],
    "light": [(0.20, 0.74, 520, 300, "#FFFFFF", 0.90), (0.80, 0.22, 380, 240, "#A8D8F6", 0.45), (0.60, 0.88, 260, 160, "#5195E1", 0.12)],
}


def wallpaper_svg(mode):
    w, h = 1440, 900
    parts, defs = [], []
    for i, (px, py, rx, ry, col, op) in enumerate(DAPPLE[mode]):
        defs.append(f'<radialGradient id="d{i}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
                    f'<stop offset="0.7" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        parts.append(f'<ellipse cx="{_f(px * w)}" cy="{_f(py * h)}" rx="{rx}" ry="{ry}" fill="url(#d{i})"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="2880" height="1800" '
            f'preserveAspectRatio="xMidYMid slice"><title>Kokage — 그늘 사이 햇살 ({mode})</title>'
            f'<defs>{"".join(defs)}</defs><rect width="{w}" height="{h}" fill="{AZ[mode]["wall"]}"/>{"".join(parts)}</svg>')


def build_wallpapers():
    for mode in ("dark", "light"):
        write(f"themes/wallpapers/kokage-dapple-{mode}.svg", wallpaper_svg(mode))


# ---------------------------------------------------------------- 대비 보고서
def contrast_rows():
    rows = []  # (theme, mode, label, fg, bg, need)
    for mode in ("light", "dark"):
        c = AZ[mode]
        checks = [
            ("본문 / 창 바탕", c["text"], c["window"], 4.5),
            ("본문 / 표면", c["text"], c["surface"], 4.5),
            ("보조 글자 / 창 바탕", c["textSub"], c["window"], 4.5),
            ("보조 글자 / 표면", c["textSub"], c["surface"], 4.5),
            ("보조 글자 / 위쪽 띠", c["textSub"], c["bar"], 4.5),
            ("본문 / 선택 줄", c["text"], c["selection"], 4.5),
            ("링크 / 표면", c["link"], c["surface"], 4.5),
            ("채움 단추 글자 / 강조", c["onAccent"], c["accent"], 4.5),
            ("강조(UI 요소) / 표면", c["accent"], c["surface"], 3.0),
            ("포커스 링 / 표면", c["focus"], c["surface"], 3.0),
            ("작업 표시줄 밑줄 / 위쪽 띠", c["accentDeco"], c["bar"], 3.0),
            ("테두리 / 표면 (장식, 기준 없음)", c["border"], c["surface"], 0),
            ("아이콘 기본 선 / 타일", c["iconBase"], c["tile"], 3.0),
            ("아이콘 강조 선 / 타일", c["iconAccent"], c["tile"], 3.0),
            ("성공 / 표면", c["success"], c["surface"], 4.5),
            ("경고 / 표면", c["warning"], c["surface"], 4.5),
            ("위험 / 표면", c["danger"], c["surface"], 4.5),
            ("메모 글자 / 메모 바탕", c["noteText"], c["note"], 4.5),
            ("입력 경계 strokeStrong / 표면", c["strokeStrong"], c["surface"], 3.0),
            ("입력 경계 strokeStrong / 창 바탕", c["strokeStrong"], c["window"], 3.0),
            ("포커스 링 / 창 바탕", c["focus"], c["window"], 3.0),
            ("채움 단추 글자 / 강조 hover", c["onAccent"], c["accentHover"], 4.5),
            ("채움 단추 글자 / 강조 pressed", c["onAccent"], c["accentPressed"], 4.5),
            ("위험 단추 글자 / 위험 채움", c["onDanger"], c["dangerFill"], 4.5),
            ("위험 단추 글자 / 위험 hover", c["onDanger"], c["dangerHover"], 4.5),
            ("툴팁 글자 / 툴팁", c["tooltipText"], c["tooltipBg"], 4.5),
            ("보조 글자 / 행 hover", c["textSub"], c["rowHover"], 4.5),
            ("보조 글자 / 메뉴 · 팝업", c["textSub"], c["surfaceRaised"], 4.5),
            ("보조 글자 / 선택 줄", c["textSub"], c["selection"], 4.5),
            ("보조 글자 / 태그(neutral)", c["textSub"], c["track"], 4.5),
            ("본문 / 정보 바탕", c["text"], c["infoBg"], 4.5),
            ("성공 글자 / 성공 바탕", c["success"], c["successBg"], 4.5),
            ("경고 글자 / 경고 바탕", c["warning"], c["warningBg"], 4.5),
            ("위험 글자 / 위험 바탕", c["danger"], c["dangerBg"], 4.5),
            ("스위치 끔 트랙 / 표면", c["strokeStrong"], c["surface"], 3.0),
            ("스위치 손잡이 / 켬 트랙", c["knob"], c["accent"], 3.0),
        ] + [(f"차트 계열 {i + 1} / 표면", col, c["surface"], 3.0) for i, col in enumerate(c["chart"])]
        rows += [("Kokage Azure", mode, *x) for x in checks]
    for key, t in TOKENS["themes"].items():
        if key == "azure":
            continue
        for mode in ("light", "dark"):
            c = t[mode]
            rows += [
                (t["name"], mode, "본문 / 표면", c["text"], c["surface"], 4.5),
                (t["name"], mode, "보조 글자 / 창 바탕", c["textSub"], c["window"], 4.5),
                (t["name"], mode, "채움 단추 글자 / 강조", c["onAccent"], c["accent"], 4.5),
                (t["name"], mode, "강조(UI 요소) / 표면", c["accent"], c["surface"], 3.0),
            ]
    logo_checks = [
        ("로고 #5195E1 / 흰 바탕", BRAND["blue"], "#FFFFFF", 3.0),
        ("로고 #5195E1 / 밤 #0C1222", BRAND["blue"], BRAND["night"], 3.0),
        ("작은 로고 물빛 / 다크 위쪽 띠", BRAND["sky"], AZ["dark"]["bar"], 3.0),
        ("흰 로고 / 블루 타일 아래쪽", "#FFFFFF", "#3F82D2", 3.0),
        ("진한 블루 로고 / 하늘색 타일", BRAND["blueStrong"], BRAND["skyPale"], 3.0),
        ("#5195E1 작은 글자 / 흰 바탕 (금지 사례)", BRAND["blue"], "#FFFFFF", 4.5),
    ]
    rows += [("브랜드", "-", *x) for x in logo_checks]
    return rows


def contrast_report():
    rows = contrast_rows()
    out = ["# 명도 대비 검사 (WCAG 2.2)", "",
           "`design/tools/build_assets.py`가 `design/tokens/kokage-tokens.json`에서 자동 생성한다. 손으로 고치지 않는다.", "",
           "기준: 본문 글자 4.5:1, 큰 글자·필수 UI 요소(아이콘, 포커스 링, 단추 경계) 3:1. 비활성 요소와 장식선은 기준 대상이 아니다.", "",
           "| 테마 | 모드 | 쌍 | 앞 | 뒤 | 대비 | 기준 | 결과 |", "|---|---|---|---|---|---:|---:|---|"]
    fails = []
    for theme, mode, label, fg, bg, need in rows:
        r = contrast(fg, bg)
        if need == 0:
            verdict = "참고"
        elif r >= need:
            verdict = "PASS"
        else:
            verdict = "FAIL"
        if verdict == "FAIL" and "금지 사례" not in label:
            fails.append(f"{theme} {mode} {label}: {r:.2f} < {need}")
        if "금지 사례" in label:
            verdict = "FAIL (의도된 금지 사례)"
        out.append(f"| {theme} | {mode} | {label} | `{fg}` | `{bg}` | {r:.2f} | {need or '-'} | {verdict} |")
    out += ["", "OLED 효과, HiDPI, 실제 Qt/GTK 앱 화면 대비는 이 표로 대신하지 않는다. VM 스크린샷과 실기기 확인은 NOT TESTED."]
    return "\n".join(out), fails


# ---------------------------------------------------------------- 미리보기
def preview_svg():
    W, H = 1440, 900
    d, lgt = AZ["dark"], AZ["light"]
    el = [f'<rect width="{W}" height="{H}" fill="{lgt["window"]}"/>',
          f'<text x="64" y="76" font-family="Noto Sans CJK KR" font-weight="800" font-size="34" fill="{BRAND["navy"]}">Kokage Azure — 디자인 v1</text>',
          f'<text x="64" y="108" font-family="Noto Sans CJK KR" font-size="15" fill="{lgt["textSub"]}">해 속의 그늘(다듬은 안) · 토큰 · 아이콘 · 라이트/다크</text>']
    # 로고 카드
    cards = [(lgt["surface"], "kokage-mark.svg", L["fills"]["onLight"]), (BRAND["night"], None, "gradient")]
    x = 64
    for bg, _, fill in cards:
        el.append(f'<rect x="{x}" y="140" width="250" height="250" rx="20" fill="{bg}" stroke="{lgt["border"]}"/>')
        el.append(f'<g transform="translate({x + 45} 185) scale(1.6)">{mark_svg(fill, uid="p" + str(x)).replace("<svg", "<svg width=\"100\" height=\"100\"")}</g>')
        x += 274
    for kind in ("navy", "blue", "sky"):
        el.append(f'<g transform="translate({x} 175)">{tile_svg(kind, uid=kind).replace("<svg", "<svg width=\"120\" height=\"120\"")}</g>')
        x += 140
    el.append(f'<g transform="translate({x + 10} 140)">{construction_svg().replace("width=\"432\" height=\"432\"", "width=\"250\" height=\"250\"")}</g>')
    # 색
    x, y = 64, 430
    for k, v in TOKENS["brand"].items():
        el.append(f'<rect x="{x}" y="{y}" width="150" height="70" rx="12" fill="{v["hex"]}" stroke="{lgt["border"]}"/>')
        el.append(f'<text x="{x}" y="{y + 92}" font-family="Noto Sans CJK KR" font-weight="700" font-size="13" fill="{lgt["text"]}">{v["ko"]}</text>')
        el.append(f'<text x="{x}" y="{y + 110}" font-family="Noto Sans CJK KR" font-size="12" fill="{lgt["textSub"]}">{v["hex"]}</text>')
        x += 166
    # 아이콘 라이트/다크 띠
    y = 580
    el.append(f'<rect x="0" y="{y}" width="{W}" height="160" fill="{lgt["window"]}"/>')
    el.append(f'<rect x="0" y="{y + 160}" width="{W}" height="160" fill="{d["window"]}"/>')
    for row, c in ((0, lgt), (1, d)):
        x = 64
        for key in GLYPHS:
            el.append(f'<g transform="translate({x} {y + 20 + row * 160}) scale(1.0)">{icon_tile(key, c)}</g>')
            el.append(f'<text x="{x + 48}" y="{y + 140 + row * 160}" text-anchor="middle" font-family="Noto Sans CJK KR" font-size="13" fill="{c["text"]}">{GLYPH_KO[key]}</text>')
            x += 130
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">' + "".join(el) + "</svg>")


def render_png(svg_rel, png_rel, width):
    tool = shutil.which("rsvg-convert")
    if not tool:
        print(f"skip PNG (rsvg-convert 없음): {png_rel}")
        return
    (ROOT / png_rel).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([tool, "-w", str(width), "-o", str(ROOT / png_rel), str(ROOT / svg_rel)], check=True)
    WRITTEN.append(png_rel)


def main():
    report, fails = contrast_report()
    if "--check" in sys.argv:
        if fails:
            print("\n".join(fails), file=sys.stderr)
            raise SystemExit(1)
        print("PASS: Kokage 디자인 토큰 대비 기준")
        return
    build_logo()
    build_icons()
    build_lxqt()
    build_openbox()
    build_kwin()
    build_wallpapers()
    write("design/contrast-report.md", report)
    write("design/preview/overview.svg", preview_svg())
    if "--png" in sys.argv:
        # PNG는 저장소에 커밋하지 않는다(check-source의 LF 검사). 빌드 단계나 로컬 미리보기에서만 만든다.
        render_png("design/preview/overview.svg", "build/design/overview.png", 1440)
        for mode in ("dark", "light"):
            render_png(f"themes/wallpapers/kokage-dapple-{mode}.svg", f"build/design/kokage-dapple-{mode}-1920x1200.png", 1920)
    print(f"{len(WRITTEN)} files")
    if fails:
        print("대비 기준 미달:\n" + "\n".join(fails), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
