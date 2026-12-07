"""Kokage UI Kit — SVG 참조 렌더러.

design/components/components.json 규격을 그대로 그림으로 옮긴다. 컴포넌트 시트와 대표 화면이
모두 이 함수들만 써서 그려지므로, 화면은 같은 컴포넌트의 조합이라는 것이 코드로 보장된다.
Qt 구현(Codex)의 시각 기준이며, 실제 앱 코드가 아니다.

모든 함수는 (svg 문자열, 너비, 높이)를 돌려준다. 좌표는 논리 px.
"""
import json
import pathlib
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOK = json.loads((ROOT / "design/tokens/kokage-tokens.json").read_text(encoding="utf-8"))
SPEC = json.loads((ROOT / "design/components/components.json").read_text(encoding="utf-8"))
BRAND = {k: v["hex"] for k, v in TOK["brand"].items()}
FONT_UI = "'Pretendard Variable', Pretendard, 'Noto Sans CJK KR', sans-serif"
FONT_MONO = "'JetBrains Mono', 'Noto Sans Mono CJK KR', monospace"

# ------------------------------------------------------------------ 글자 폭 측정
_FONT_FILES = [pathlib.Path.home() / ".local/share/fonts/PretendardVariable.ttf",
               pathlib.Path("/usr/share/fonts/truetype/kokage/PretendardVariable.ttf"),
               pathlib.Path("/usr/share/fonts/opentype/pretendard/PretendardVariable.ttf")]
_WEIGHT_NAMES = {400: b"Regular", 500: b"Medium", 600: b"SemiBold", 700: b"Bold", 800: b"ExtraBold"}
_cache = {}
try:
    from PIL import ImageFont
    _FONT = next((f for f in _FONT_FILES if f.exists()), None)
except ImportError:  # pragma: no cover
    _FONT = None


def tw(s, size=13, weight=400, mono=False):
    """문자열 너비(논리 px). Pretendard가 있으면 실측, 없으면 근사."""
    if mono:
        return len(s) * size * 0.6
    if _FONT:
        key = (size, weight)
        if key not in _cache:
            f = ImageFont.truetype(str(_FONT), size * 4)
            try:
                f.set_variation_by_name(_WEIGHT_NAMES.get(weight, b"Regular"))
            except Exception:
                pass
            _cache[key] = f
        return _cache[key].getlength(s) / 4
    w = 0
    for ch in s:
        w += size * (0.92 if ord(ch) > 0x1100 else 0.56)
    return w


def f(n):
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


# ------------------------------------------------------------------ 아이콘 (24 격자, 선 1.8)
ICONS = {
    "chevron-down": "M6 9l6 6 6-6", "chevron-up": "M6 15l6-6 6 6", "chevron-right": "M9 6l6 6-6 6",
    "chevron-left": "M15 6l-6 6 6 6", "arrow-up": "M12 19V5M6 11l6-6 6 6",
    "search": "M10.5 4a6.5 6.5 0 1 0 0 13a6.5 6.5 0 1 0 0-13zM15.5 15.5L20 20",
    "close": "M6 6l12 12M18 6L6 18", "check": "M5 12.5l4.5 4.5L19 7.5", "minus": "M6 12h12",
    "plus": "M12 5v14M5 12h14", "more": "M5.5 12h.01M12 12h.01M18.5 12h.01",
    "home": "M4 11l8-7 8 7M6 9.5V20h12V9.5", "desktop": "M3 5h18v12H3zM8 21h8M12 17v4",
    "folder": "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
    "file": "M7 3h7l4 4v14H7zM14 3v4h4", "download": "M12 4v11M7 10.5l5 5 5-5M5 20h14",
    "image": "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15 8a1.5 1.5 0 1 0 0.01 0",
    "music": "M9 18V6l10-2v12M9 18a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0zM19 16a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0z",
    "video": "M3 6h13v12H3zM16 10l5-3v10l-5-3",
    "drive": "M4 14h16v5H4zM6 14l2-9h8l2 9M16.5 16.5h.01", "usb": "M9 3h6v6H9zM7 9h10v8a5 5 0 0 1-10 0z",
    "eject": "M6 14l6-7 6 7zM6 18h12", "trash": "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13",
    "cpu": "M7 7h10v10H7zM10 10h4v4h-4zM9 4v3M15 4v3M9 17v3M15 17v3M4 9h3M4 15h3M17 9h3M17 15h3",
    "memory": "M3 8h18v8H3zM7 8v8M11 8v8M15 8v8M6 16v3M18 16v3",
    "wifi": "M2 9a15 15 0 0 1 20 0M5 13a10 10 0 0 1 14 0M8.5 16.5a5 5 0 0 1 7 0M12 20h.01",
    "sound": "M11 5L6 9H2v6h4l5 4zM15.5 8.5a5 5 0 0 1 0 7",
    "bluetooth": "M7 7l10 10-5 5V2l5 5L7 17",
    "battery": "M2.5 8h16v8h-16zM21 11v2", "bolt": "M13 3L5 14h6l-1 7 8-11h-6z",
    "power": "M12 3v8M6.4 6.4a8 8 0 1 0 11.2 0",
    "shield": "M12 3l7 3v5c0 4.5-3 8-7 10c-4-2-7-5.5-7-10V6z",
    "lock": "M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3",
    "info": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 11v5M12 8h.01",
    "warning": "M12 4l9 16H3zM12 10v4M12 17h.01",
    "error": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM9 9l6 6M15 9l-6 6",
    "success": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM8 12.5l3 3 5-6",
    "refresh": "M20 12a8 8 0 1 1-2.3-5.6M20 4v4h-4",
    "grid": "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
    "list": "M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01",
    "display": "M3 5h18v12H3zM8 21h8M12 17v4",
    "keyboard": "M3 6h18v12H3zM7 10h.01M11 10h.01M15 10h.01M7 14h10",
    "palette": "M12 3a9 9 0 0 0 0 18c1.2 0 1.6-.8 1.6-1.6 0-1.1-1-1.4-1-2.4 0-.8.6-1.5 1.5-1.5H17a4 4 0 0 0 4-4C21 6.6 17 3 12 3zM7.5 11h.01M10 7.5h.01M15 7.5h.01",
    "person": "M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM4 21a8 8 0 0 1 16 0",
    "package": "M4 7.5l8-4 8 4v9l-8 4-8-4zM4 7.5l8 4 8-4M12 11.5v9",
    "eye": "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6z",
    "moon": "M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z",
    "sun": "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4",
    "leaf": "M5 19c0-8 6-14 15-14 0 9-6 15-14 15M5 19l7-7",
    "gauge": "M4 16a8 8 0 1 1 16 0M4 19h16M12 16l4-5",
    "gear": "M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M5.6 18.4l1.8-1.8M16.6 7.4l1.8-1.8M12 8.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7z",
    "clock": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 7v5l3 2",
    "globe": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM3 12h18M12 3c3 3 3 15 0 18c-3-3-3-15 0-18z",
    "terminal": "M4 5h16v14H4zM8 10l3 2-3 2M13 15h3", "sort-up": "M8 14l4-4 4 4", "sort-down": "M8 10l4 4 4-4",
    "sidebar": "M4 5h16v14H4zM9 5v14", "copy": "M8 8h11v11H8zM5 16V5h11",
    # Kokage Capture / screen layouts (v3)
    "crop": "M7 3v14h14M3 7h14v14", "arrow-draw": "M5 19L18 6M10 5.5h8.5V14",
    "rect": "M4 6h16v12H4z", "mosaic": "M4 4h16v16H4zM4 9.5h16M4 14.5h16M9.5 4v16M14.5 4v16",
    "undo": "M9 6L4 11l5 5M4 11h10a5 5 0 0 1 0 10h-3", "redo": "M15 6l5 5-5 5M20 11H10a5 5 0 0 0 0 10h3",
    "camera": "M4 8h3l2-3h6l2 3h3v11H4zM12 10a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7",
    "window": "M4 5h16v14H4zM4 9h16", "region": "M5 8V5h3M11 5h2M16 5h3v3M19 11v2M19 16v3h-3M13 19h-2M8 19H5v-3M5 13v-2",
    "fullscreen": "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5", "columns": "M4 5h16v14H4zM12 5v14",
    "external": "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6",
    "logout": "M14 4h5v16h-5M10 8l-4 4 4 4M6 12h10",
}


def icon(name, x, y, size=16, color="#000", width=None, accent=None, accent_paths=None):
    """24 격자 아이콘을 (x, y)에 size로 그림. accent_paths는 강조색 경로."""
    sw = width if width is not None else (1.8 if size >= 18 else 2.0)
    s = size / 24
    out = [f'<g transform="translate({f(x)} {f(y)}) scale({f(s)})" fill="none" stroke-linecap="round" '
           f'stroke-linejoin="round" stroke-width="{f(sw)}">']
    out.append(f'<path d="{ICONS[name]}" stroke="{color}"/>')
    for d in (accent_paths or []):
        out.append(f'<path d="{d}" stroke="{accent}"/>')
    out.append("</g>")
    return "".join(out)


# ------------------------------------------------------------------ 로고
import math as _m


def _circ(cx, cy, r):
    return f"M{f(cx - r)} {f(cy)}a{f(r)} {f(r)} 0 1 0 {f(2 * r)} 0a{f(r)} {f(r)} 0 1 0 {f(-2 * r)} 0z"


def _drop(cx, cy, r, ay):
    a = _m.acos(r / (cy - ay))
    tx, ty = r * _m.sin(a), r * _m.cos(a)
    return f"M{f(cx)} {f(ay)}L{f(cx + tx)} {f(cy - ty)}A{f(r)} {f(r)} 0 1 1 {f(cx - tx)} {f(cy - ty)}Z"


_L = TOK["logo"]
MARK = _circ(**_L["sun"]) + _drop(_L["drop"]["cx"], _L["drop"]["cy"], _L["drop"]["r"], _L["drop"]["apexY"])
MARK_SMALL = _circ(**_L["small"]["sun"]) + _drop(_L["small"]["drop"]["cx"], _L["small"]["drop"]["cy"],
                                                 _L["small"]["drop"]["r"], _L["small"]["drop"]["apexY"])
_uid = [0]


def logo(x, y, size, fill="#5195E1"):
    """확정 로고. fill='gradient'면 다크용 블루→물빛."""
    d = MARK_SMALL if size <= 24 else MARK
    defs = ""
    if fill == "gradient":
        _uid[0] += 1
        gid = f"kkLogo{_uid[0]}"
        defs = (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5195E1"/>'
                f'<stop offset="1" stop-color="#A8D8F6"/></linearGradient></defs>')
        fill = f"url(#{gid})"
    return (f'{defs}<path d="{d}" fill="{fill}" fill-rule="evenodd" '
            f'transform="translate({f(x)} {f(y)}) scale({f(size / 100)})"/>')


# ------------------------------------------------------------------ 기본 도형
def rect(x, y, w, h, fill="none", stroke=None, r=0, sw=1, extra=""):
    st = f' stroke="{stroke}" stroke-width="{f(sw)}"' if stroke else ""
    # 1px 선은 반 픽셀 안쪽으로 맞춰 흐려지지 않게
    if stroke and sw == 1:
        x, y, w, h = x + 0.5, y + 0.5, w - 1, h - 1
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(r)}" fill="{fill}"{st}{extra}/>'


def line(x1, y1, x2, y2, color, sw=1, extra=""):
    if sw == 1 and x1 == x2:
        x1 = x2 = x1 + 0.5
    if sw == 1 and y1 == y2:
        y1 = y2 = y1 + 0.5
    return f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{color}" stroke-width="{f(sw)}"{extra}/>'


ROLE = TOK["type"]["roles"]


def text(x, y, s, role="body", color="#000", anchor="start", size=None, weight=None, mono=False, extra=""):
    """y는 글자 상자 위쪽. 기준선은 role의 줄 높이로 계산한다."""
    r = ROLE[role]
    size = size or r["px"]
    weight = weight or r["weight"]
    lh = r["line"] if size == r["px"] else round(size * 1.45)
    base = y + lh / 2 + size * 0.36
    fam = FONT_MONO if mono else FONT_UI
    return (f'<text x="{f(x)}" y="{f(base)}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}"{extra}>{escape(s)}</text>')


def focus_ring(x, y, w, h, r, color):
    o = TOK["line"]["focusOffset"]
    return rect(x - o - 1, y - o - 1, w + 2 * o + 2, h + 2 * o + 2, "none", color, r + o + 1, 2)


class Kit:
    """한 모드(light/dark)의 컴포넌트 묶음."""

    def __init__(self, mode, theme="azure"):
        self.mode = mode
        self.c = dict(TOK["themes"][theme][mode])
        self.R = TOK["radius"]
        self.S = TOK["size"]

    # -------------------------------------------------------------- 단추
    def button(self, x, y, label, variant="secondary", state="default", size="md", ic=None, w=None):
        c, h = self.c, self.S["control"][size]
        pad = {"sm": 10, "md": 14, "lg": 18}[size]
        fs = 13 if size != "lg" else 14
        tw_ = tw(label, fs, 500) if label else 0
        iw = (16 + (6 if label else 0)) if (ic or state == "busy") else 0
        width = w or max(72 if label else h, tw_ + iw + 2 * pad)
        if not label:
            width = h
        st = SPEC_STATES["button"][variant]
        cur = dict(st["default"])
        if state in st and isinstance(st[state], dict):
            cur.update(st[state])
        bg = self._c(cur.get("bg", "transparent"))
        fg = self._c(cur.get("fg", "text"))
        if variant == "danger" and state == "subtle":
            bg, fg = "none", c["danger"]
        out = []
        border = self._c(cur["border"]) if "border" in cur else None
        out.append(rect(x, y, width, h, bg if bg != "transparent" else "none", border, self.R["control"]))
        if state == "focus":
            out.append(focus_ring(x, y, width, h, self.R["control"], c["focus"]))
        cx = x + (width - (tw_ + iw)) / 2
        if state == "busy":
            out.append(self._spinner(cx, y + h / 2 - 8, 16, fg))
        elif ic:
            out.append(icon(ic, cx, y + (h - 16) / 2, 16, fg))
        if label:
            out.append(text(cx + iw, y + (h - 20) / 2, label, "label", fg, size=fs))
        return "".join(out), width, h

    def icon_button(self, x, y, ic, state="default", size="md", tip=None):
        c = self.c
        s = 32 if size == "md" else 28
        bg = {"hover": c["controlHover"], "pressed": c["controlPressed"], "checked": c["selection"]}.get(state, "none")
        fg = {"disabled": c["disabled"], "checked": c["accent"]}.get(state, c["iconBase"])
        out = [rect(x, y, s, s, bg, None, self.R["control"])]
        isz = 20 if size == "md" else 16
        out.append(icon(ic, x + (s - isz) / 2, y + (s - isz) / 2, isz, fg))
        if state == "focus":
            out.append(focus_ring(x, y, s, s, self.R["control"], c["focus"]))
        return "".join(out), s, s

    def segmented(self, x, y, items, selected=0, state=None, w_item=None, icons=None):
        c = self.c
        h = 32
        widths = [w_item or (tw(t, 13, 500) + 24 + (22 if icons else 0)) for t in items]
        total = sum(widths) + 4
        out = [rect(x, y, total, h, c["surfaceSunken"], c["border"], self.R["control"])]
        cx = x + 2
        for i, (t, wi) in enumerate(zip(items, widths)):
            if i == selected:
                out.append(rect(cx, y + 2, wi, h - 4, c["surface"], c["strokeStrong"], 6))
            fg = c["text"] if i == selected else c["textSub"]
            ox = cx + 12
            if icons:
                out.append(icon(icons[i], ox, y + 8, 16, fg))
                ox += 22
            out.append(text(ox, y + 6, t, "label", fg, weight=600 if i == selected else 500))
            if state == ("focus", i):
                out.append(focus_ring(cx, y + 2, wi, h - 4, 6, c["focus"]))
            cx += wi
        return "".join(out), total, h

    # -------------------------------------------------------------- 입력
    def field(self, x, y, w, value="", placeholder="", state="default", label=None, help=None, lead=None,
              trail=None, size="md", password=False, help_kind=None):
        c = self.c
        out, oy = [], y
        if label:
            out.append(text(x, y, label, "small", c["textSub"], weight=500))
            oy = y + 18 + 6
        h = self.S["control"][size]
        bg, bd = c["surface"], c["strokeStrong"]
        fg = c["text"]
        if state == "hover":
            bd = c["textSub"]
        if state == "focus":
            bd = c["focus"]
        if state == "error":
            bd = c["danger"]
        if state in ("disabled", "readonly"):
            bg, bd = c["surfaceSunken"], c["line"]
            fg = c["disabled"] if state == "disabled" else c["text"]
        out.append(rect(x, oy, w, h, bg, bd, self.R["control"]))
        if state == "focus":
            out.append(rect(x - 1, oy - 1, w + 2, h + 2, "none", c["focus"], self.R["control"] + 1, 2))
        tx = x + 10
        if lead:
            out.append(icon(lead, x + 10, oy + (h - 16) / 2, 16, c["textSub"]))
            tx += 22
        if value:
            shown = "•" * len(value) if password else value
            out.append(text(tx, oy + (h - 20) / 2, shown, "body", fg, size=13 if size == "md" else 14,
                            extra=' letter-spacing="2"' if password else ""))
            if state == "focus":
                cw = tw(shown, 13) + (len(shown) * 2 if password else 0)
                out.append(line(tx + cw + 1, oy + 8, tx + cw + 1, oy + h - 8, c["text"], 1))
        elif placeholder:
            out.append(text(tx + (3 if state == "focus" else 0), oy + (h - 20) / 2, placeholder, "body", c["textSub"]))
            if state == "focus":
                out.append(line(tx, oy + 8, tx, oy + h - 8, c["text"], 1))
        if trail:
            out.append(icon(trail, x + w - 26, oy + (h - 16) / 2, 16, c["textSub"]))
        hh = oy - y + h
        if help:
            kind = "danger" if state == "error" else help_kind
            col = c[kind] if kind else c["textSub"]
            hx = x
            if kind:
                out.append(icon("warning", x, oy + h + 6, 14, col, 2))
                hx += 18
            out.append(text(hx, oy + h + 4, help, "small", col))
            hh += 4 + 18
        return "".join(out), w, hh

    def search(self, x, y, w, value="", state="default", placeholder="검색", count=None):
        c = self.c
        h = 32
        bg, bd = c["surfaceSunken"], c["line"]
        if state == "hover":
            bd = c["strokeStrong"]
        if state == "focus":
            bg, bd = c["surface"], c["focus"]
        out = [rect(x, y, w, h, bg, bd, h / 2)]
        if state == "focus":
            out.append(rect(x - 1, y - 1, w + 2, h + 2, "none", c["focus"], h / 2 + 1, 2))
        out.append(icon("search", x + 10, y + 8, 16, c["textSub"]))
        if value:
            out.append(text(x + 32, y + 6, value, "body", c["text"]))
            out.append(icon("close", x + w - 24, y + 10, 12, c["textSub"], 2.2))
            if count is not None:
                out.append(text(x + w - 32, y + 6, count, "small", c["textSub"], anchor="end"))
        else:
            out.append(text(x + 32, y + 6, placeholder, "body", c["textSub"]))
        return "".join(out), w, h

    # -------------------------------------------------------------- 선택
    def checkbox(self, x, y, label="", checked=False, state="default", sub=None):
        c = self.c
        b = 18
        bg, bd = c["surface"], c["strokeStrong"]
        if state == "hover":
            bg, bd = c["controlHover"], c["textSub"]
        if checked:
            bg, bd = c["accent"], c["accent"]
        if state == "disabled":
            bg, bd = c["surfaceSunken"], c["border"]
        out = [rect(x, y + 1, b, b, bg, None if checked and state != "disabled" else bd, self.R["checkbox"], 1.5)]
        mk = c["onAccent"] if state != "disabled" else c["disabled"]
        if checked == "mixed":
            out.append(line(x + 5, y + 10, x + 13, y + 10, mk, 2, ' stroke-linecap="round"'))
        elif checked:
            out.append(f'<path d="M{x + 4.5} {y + 10.2}l3.2 3.2 6-6.4" fill="none" stroke="{mk}" stroke-width="2" '
                       f'stroke-linecap="round" stroke-linejoin="round"/>')
        if state == "focus":
            out.append(focus_ring(x, y + 1, b, b, self.R["checkbox"], c["focus"]))
        w = b
        if label:
            fg = c["disabled"] if state == "disabled" else c["text"]
            out.append(text(x + b + 8, y, label, "body", fg))
            w = b + 8 + tw(label)
        h = 20
        if sub:
            out.append(text(x + b + 8, y + 20, sub, "small", c["textSub"]))
            h = 38
            w = max(w, b + 8 + tw(sub, 12))
        return "".join(out), w, h

    def radio(self, x, y, label="", on=False, state="default"):
        c = self.c
        r = 9
        bd = c["accent"] if on else (c["textSub"] if state == "hover" else c["strokeStrong"])
        bg = c["surface"] if state != "disabled" else c["surfaceSunken"]
        if state == "disabled":
            bd = c["border"]
        out = [f'<circle cx="{x + r}" cy="{y + 10}" r="{r - 0.75}" fill="{bg}" stroke="{bd}" stroke-width="1.5"/>']
        if on:
            out.append(f'<circle cx="{x + r}" cy="{y + 10}" r="4" fill="{c["accent"] if state != "disabled" else c["disabled"]}"/>')
        if state == "focus":
            out.append(f'<circle cx="{x + r}" cy="{y + 10}" r="{r + 3}" fill="none" stroke="{c["focus"]}" stroke-width="2"/>')
        w = 18
        if label:
            out.append(text(x + 26, y, label, "body", c["disabled"] if state == "disabled" else c["text"]))
            w = 26 + tw(label)
        return "".join(out), w, 20

    def switch(self, x, y, on=False, state="default"):
        c = self.c
        tw_, th = 36, 20
        track = c["accent"] if on else c["strokeStrong"]
        if state == "hover":
            track = c["accentHover"] if on else c["textSub"]
        knob = c["knob"]
        if state == "disabled":
            track, knob = c["border"], c["surfaceSunken"]
            if on:  # 켜진 채 잠김: 강조색을 흐리게 — 켬 상태가 읽히도록
                out_dis = rect(x, y, tw_, th, c["accent"], None, th / 2, extra=' fill-opacity="0.45"')
                kx = x + tw_ - 18
                return (out_dis + f'<circle cx="{kx + 8}" cy="{y + 10}" r="8" fill="{c["knob"]}" fill-opacity="0.8"/>'), tw_, th
        out = [rect(x, y, tw_, th, track, None, th / 2)]
        kx = x + (tw_ - 18 if on else 2)
        if state == "busy":
            out.append(f'<circle cx="{kx + 8}" cy="{y + 10}" r="8" fill="{knob}"/>')
            out.append(self._spinner(kx + 2, y + 4, 12, c["accent"] if on else c["strokeStrong"]))
        else:
            out.append(f'<circle cx="{kx + 8}" cy="{y + 10}" r="8" fill="{knob}"/>')
        if state == "focus":
            out.append(focus_ring(x, y, tw_, th, th / 2, c["focus"]))
        return "".join(out), tw_, th

    def setting_row(self, x, y, w, title, sub=None, control=None, divider=True):
        """라벨 + 보조 문구 + 오른쪽 컨트롤 (스위치/드롭다운 등) 한 줄."""
        c = self.c
        h = 56 if sub else 44
        out = [text(x, y + (8 if sub else 12), title, "body", c["text"])]
        if sub:
            out.append(text(x, y + 28, sub, "small", c["textSub"]))
        if control:
            svg, cw, ch = control(x + w, y + h / 2)
            out.append(svg)
        if divider:
            out.append(line(x, y + h - 1, x + w, y + h - 1, c["line"]))
        return "".join(out), w, h

    def dropdown(self, x, y, w, value, state="default", options=None, selected=None, hover=None):
        c = self.c
        h = 32
        bg, bd = c["controlBg"], c["strokeStrong"]
        if state == "hover":
            bg = c["controlHover"]
        if state == "open":
            bd = c["focus"]
        fg = c["text"]
        if state == "disabled":
            bg, bd, fg = c["surfaceSunken"], c["line"], c["disabled"]
        out = [rect(x, y, w, h, bg, bd, self.R["control"])]
        out.append(text(x + 10, y + 6, value, "body", fg))
        out.append(icon("chevron-up" if state == "open" else "chevron-down", x + w - 26, y + 8, 16,
                        c["textSub"] if state != "disabled" else c["disabled"]))
        if state == "focus":
            out.append(focus_ring(x, y, w, h, self.R["control"], c["focus"]))
        hh = h
        if state == "open" and options:
            py = y + h + 4
            ph = len(options) * 32 + 8
            out.append(rect(x, py, w, ph, c["surfaceRaised"], c["border"], self.R["control"]))
            for i, o in enumerate(options):
                iy = py + 4 + i * 32
                if i == hover:
                    out.append(rect(x + 4, iy, w - 8, 32, c["rowHover"], None, 6))
                out.append(text(x + 30, iy + 6, o, "body", c["text"]))
                if i == selected:
                    out.append(icon("check", x + 10, iy + 9, 14, c["accent"], 2.2))
            hh = py + ph - y
        return "".join(out), w, hh

    def slider(self, x, y, w, value, state="default", label=None, value_text=None, ticks=0):
        c = self.c
        out = []
        oy = y
        if label:
            out.append(text(x, y, label, "small", c["textSub"], weight=500))
            if value_text:
                out.append(text(x + w, y, value_text, "small", c["text"], anchor="end", weight=500))
            oy += 24
        cy = oy + 14
        fill = c["accent"] if state != "disabled" else c["border"]
        out.append(rect(x, cy - 2, w, 4, c["track"], None, 2))
        out.append(rect(x, cy - 2, w * value, 4, fill, None, 2))
        for i in range(ticks):
            tx = x + w * i / (ticks - 1)
            out.append(line(tx, cy + 8, tx, cy + 12, c["strokeStrong"]))
        hx = x + w * value
        hb = c["accent"] if state in ("hover", "dragging") else c["strokeStrong"]
        if state == "disabled":
            hb = c["line"]
        out.append(f'<circle cx="{f(hx)}" cy="{cy}" r="{8 if state != "dragging" else 9}" fill="{c["surface"]}" '
                   f'stroke="{hb}" stroke-width="{2 if state == "dragging" else 1.5}"/>')
        if state == "focus":
            out.append(f'<circle cx="{f(hx)}" cy="{cy}" r="12" fill="none" stroke="{c["focus"]}" stroke-width="2"/>')
        if state == "dragging" and value_text:
            tsvg, tw2, _ = self.tooltip(0, 0, value_text, measure=True)
            out.append(self.tooltip(hx - tw2 / 2, cy - 44, value_text)[0])
        return "".join(out), w, oy - y + 28 + (8 if ticks else 0)

    # -------------------------------------------------------------- 내비게이션
    def sidebar(self, x, y, w, h, sections, selected=None, hover=None, focus=None, bg=True):
        """sections: [(제목 or None, [(아이콘, 글자, 뒤정보 or None), ...]), ...]"""
        c = self.c
        out = []
        if bg:
            out.append(rect(x, y, w, h, c["window"]))
            out.append(line(x + w - 1, y, x + w - 1, y + h, c["line"]))
        cy = y + 12
        for title, items in sections:
            if title:
                out.append(text(x + 20, cy, title, "caption", c["textSub"], weight=600))
                cy += 24
            for it in items:
                ic, lab = it[0], it[1]
                trail = it[2] if len(it) > 2 else None
                key = lab
                ix, iw = x + 8, w - 16
                sel = key == selected
                if sel:
                    out.append(rect(ix, cy, iw, 36, c["selection"], None, 8))
                    out.append(rect(ix, cy + 8, 3, 20, c["accentDeco"], None, 1.5))
                elif key == hover:
                    out.append(rect(ix, cy, iw, 36, c["rowHover"], None, 8))
                fg = c["text"] if (sel or key == hover) else c["textSub"]
                out.append(icon(ic, ix + 12, cy + 9, 18, c["iconAccent"] if sel else c["iconBase"]))
                out.append(text(ix + 40, cy + 8, lab, "label", fg, weight=600 if sel else 500))
                if trail:
                    if isinstance(trail, tuple) and trail[0] == "meter":
                        out.append(rect(ix + 40, cy + 30, iw - 52, 3, c["track"], None, 1.5))
                        out.append(rect(ix + 40, cy + 30, (iw - 52) * trail[1], 3, c["accentDeco"], None, 1.5))
                    elif isinstance(trail, tuple) and trail[0] == "eject":
                        out.append(icon("eject", ix + iw - 26, cy + 10, 16, c["textSub"]))
                    elif isinstance(trail, tuple) and trail[0] == "badge":
                        out.append(self.tag(ix + iw - 10, cy + 8, trail[1], "accent", align="end")[0])
                    else:
                        out.append(text(ix + iw - 10, cy + 8, trail, "small", c["textSub"], anchor="end"))
                if key == focus:
                    out.append(rect(ix + 1, cy + 1, iw - 2, 34, "none", c["focus"], 7, 2))
                cy += 36 + (6 if isinstance(trail, tuple) and trail[0] == "meter" else 2)
            cy += 14
        return "".join(out), w, h

    def tabs(self, x, y, items, selected=0, hover=None, focus=None, disabled=(), counts=None, w=None):
        c = self.c
        out = []
        cx = x
        for i, t in enumerate(items):
            wt = tw(t, 13, 600 if i == selected else 500) + 24
            if counts and counts.get(i):
                wt += tw(counts[i], 11, 500) + 22
            if i == hover:
                out.append(f'<path d="M{cx} {y + 36}V{y + 6}a6 6 0 0 1 6-6h{f(wt - 12)}a6 6 0 0 1 6 6V{y + 36}z" fill="{c["rowHover"]}"/>')
            fg = c["text"] if i in (selected, hover) else c["textSub"]
            if i in disabled:
                fg = c["disabled"]
            out.append(text(cx + 12, y + 8, t, "label", fg, weight=600 if i == selected else 500))
            if counts and counts.get(i):
                out.append(self.tag(cx + 12 + tw(t, 13, 600 if i == selected else 500) + 6, y + 8, counts[i], "accent")[0])
            if i == selected:
                out.append(rect(cx + 8, y + 34, wt - 16, 2, c["accentDeco"], None, 1))
            if i == focus:
                out.append(rect(cx + 2, y + 3, wt - 4, 30, "none", c["focus"], 6, 2))
            cx += wt + 4
        total = w or (cx - x)
        out.insert(0, line(x, y + 35, x + total, y + 35, c["line"]))
        return "".join(out), total, 36

    def menu(self, x, y, items, w=220, hover=None):
        """items: ('글자', 아이콘, 단축키, kind) kind: None|'check'|'danger'|'disabled'|'sub'  또는 '-'"""
        c = self.c
        h = 8 + sum(9 if it == "-" else 32 for it in items)
        out = [rect(x, y, w, h, c["surfaceRaised"], c["border"], self.R["control"])]
        cy = y + 4
        for i, it in enumerate(items):
            if it == "-":
                out.append(line(x + 10, cy + 4, x + w - 10, cy + 4, c["line"]))
                cy += 9
                continue
            lab, ic, sc, kind = (list(it) + [None] * 4)[:4]
            fg = {"danger": c["danger"], "disabled": c["disabled"]}.get(kind, c["text"])
            if i == hover:
                out.append(rect(x + 4, cy, w - 8, 32, c["dangerBg"] if kind == "danger" else c["selection"], None, 6))
            if kind == "check":
                out.append(icon("check", x + 12, cy + 9, 14, c["accent"], 2.2))
            elif ic:
                out.append(icon(ic, x + 12, cy + 8, 16, fg if kind in ("danger", "disabled") else c["iconBase"]))
            out.append(text(x + 38, cy + 6, lab, "label", fg))
            if sc:
                out.append(text(x + w - 12, cy + 6, sc, "small", c["textSub"] if kind != "disabled" else c["disabled"], anchor="end"))
            if kind == "sub":
                out.append(icon("chevron-right", x + w - 26, cy + 8, 16, c["textSub"]))
            cy += 32
        return "".join(out), w, h

    def breadcrumb(self, x, y, parts, w=None):
        c = self.c
        out = []
        cx = x
        for i, p in enumerate(parts):
            last = i == len(parts) - 1
            out.append(text(cx, y + 6, p, "label", c["text"] if last else c["textSub"], weight=600 if last else 500))
            cx += tw(p, 13, 600 if last else 500)
            if not last:
                out.append(icon("chevron-right", cx + 4, y + 9, 14, c["textSub"]))
                cx += 22
        return "".join(out), cx - x, 32

    # -------------------------------------------------------------- 그릇
    def card(self, x, y, w, h, title=None, sub=None, action=None, state="default", body=None, inset=False, check=True):
        c = self.c
        if inset:
            return rect(x, y, w, h, c["surfaceSunken"], None, 8) + (body or ""), w, h
        bd = {"hover": c["strokeStrong"], "selected": c["accent"]}.get(state, c["border"])
        out = [rect(x, y, w, h, c["surface"], bd, self.R["card"], 1.5 if state == "selected" else 1)]
        if state == "selected" and check:
            out.append(f'<circle cx="{x + w - 20}" cy="{y + 20}" r="9" fill="{c["accent"]}"/>')
            out.append(f'<path d="M{x + w - 24} {y + 20}l2.8 2.8 5-5.4" fill="none" stroke="{c["onAccent"]}" stroke-width="2" '
                       f'stroke-linecap="round" stroke-linejoin="round"/>')
        if state == "focus":
            out.append(focus_ring(x, y, w, h, self.R["card"], c["focus"]))
        if title:
            out.append(text(x + 16, y + 14, title, "subtitle", c["text"]))
            if sub:
                out.append(text(x + 16, y + 34, sub, "small", c["textSub"]))
        if action:
            out.append(action)
        if body:
            out.append(body)
        return "".join(out), w, h

    def stat(self, x, y, w, label, value, unit="", sub=None, sub_kind=None, h=104, spark=None):
        c = self.c
        body = [text(x + 16, y + 14, label, "small", c["textSub"], weight=500)]
        body.append(text(x + 16, y + 36, value, "metric", c["text"]))
        if unit:
            body.append(text(x + 16 + tw(value, 28, 600) + 4, y + 46, unit, "body", c["textSub"]))
        if sub:
            body.append(text(x + 16, y + 74, sub, "small", {"warning": c["warning"], "danger": c["danger"], "success": c["success"]}.get(sub_kind, c["textSub"])))
        if spark:
            body.append(self.sparkline(x + w - 96, y + 44, 80, 28, spark)[0])
        return self.card(x, y, w, h, body="".join(body))

    def message(self, x, y, w, kind, title, body=None, action=None, closable=False):
        c = self.c
        bg = {"info": c["infoBg"], "success": c["successBg"], "warning": c["warningBg"], "danger": c["dangerBg"]}[kind]
        col = {"info": c["accent"], "success": c["success"], "warning": c["warning"], "danger": c["danger"]}[kind]
        ic = {"info": "info", "success": "success", "warning": "warning", "danger": "error"}[kind]
        h = 64 if body else 44
        out = [rect(x, y, w, h, bg, None, 8), icon(ic, x + 14, y + 14, 16, col, 2)]
        out.append(text(x + 40, y + 12, title, "bodyStrong", c["text"]))
        if body:
            out.append(text(x + 40, y + 32, body, "small", c["textSub"] if self.mode == "light" else c["text"]))
        if action:
            bsvg, bw, _ = self.button(0, 0, action, "secondary", size="sm")
            out.append(self.button(x + w - bw - (44 if closable else 14), y + (h - 28) / 2, action, "secondary", size="sm")[0])
        if closable:
            out.append(icon("close", x + w - 30, y + (h - 14) / 2, 14, c["textSub"], 2))
        return "".join(out), w, h

    def properties(self, x, y, w, rows, key_w=150):
        c = self.c
        out = []
        for i, (k, v) in enumerate(rows):
            ry = y + i * 30
            out.append(text(x, ry + 5, k, "body", c["textSub"]))
            if isinstance(v, tuple):
                vt, tg, kind = v
                out.append(text(x + key_w, ry + 5, vt, "body", c["text"]))
                out.append(self.tag(x + key_w + tw(vt) + 8, ry + 5, tg, kind)[0])
            else:
                out.append(text(x + key_w, ry + 5, v, "body", c["text"]))
        return "".join(out), w, len(rows) * 30

    def tag(self, x, y, label, kind="neutral", align="start"):
        c = self.c
        bg, fg = {"neutral": (c["track"], c["textSub"]), "accent": (c["selection"], c["accent"]),
                  "success": (c["successBg"], c["success"]), "warning": (c["warningBg"], c["warning"]),
                  "danger": (c["dangerBg"], c["danger"])}[kind]
        w = tw(label, 11, 600) + 16
        if align == "end":
            x -= w
        return rect(x, y, w, 20, bg, None, 10) + text(x + 8, y + 2, label, "caption", fg, weight=600, size=11), w, 20

    # -------------------------------------------------------------- 데이터
    def table(self, x, y, w, cols, rows, selected=(), hover=None, sort=None, focus_view=True, row_h=36, icons=None):
        """cols: [(제목, 너비 or None(나머지), 'l'|'r')], rows: [[셀...]]"""
        c = self.c
        fixed = sum(cw for _, cw, _ in cols if cw)
        flex = [i for i, (_, cw, _) in enumerate(cols) if not cw]
        widths = [cw or (w - fixed) / max(1, len(flex)) for _, cw, _ in cols]
        out = [line(x, y + 31, x + w, y + 31, c["line"])]
        cx = x
        for i, ((t, _, al), cw) in enumerate(zip(cols, widths)):
            tx = cx + 12 if al == "l" else cx + cw - 12
            srt = sort and sort[0] == i
            out.append(text(tx - (18 if (srt and al == "r") else 0), y + 6, t, "small", c["text"] if srt else c["textSub"], weight=600 if srt else 500,
                            anchor="start" if al == "l" else "end"))
            if srt:
                ax = tx + tw(t, 12, 600) + 4 if al == "l" else tx - 14
                out.append(icon("sort-up" if sort[1] == "asc" else "sort-down", ax, y + 9, 14, c["text"], 2))
            cx += cw
        ry = y + 32
        for r_i, row in enumerate(rows):
            if r_i in selected:
                out.append(rect(x, ry, w, row_h, c["selection"]))
                if focus_view:
                    out.append(rect(x, ry, 3, row_h, c["accentDeco"]))
            elif r_i == hover:
                out.append(rect(x, ry, w, row_h, c["rowHover"]))
            cx = x
            for ci, (cell, (_, _, al), cw) in enumerate(zip(row, cols, widths)):
                tx = cx + 12 if al == "l" else cx + cw - 12
                if isinstance(cell, tuple) and cell[0] == "meter":
                    _, frac, lab = cell
                    out.append(text(cx + cw - 12, ry + (row_h - 20) / 2, lab, "body", c["text"], anchor="end"))
                    mw = cw - 24 - 48
                    out.append(rect(cx + 12, ry + row_h / 2 - 2, mw, 4, c["track"], None, 2))
                    out.append(rect(cx + 12, ry + row_h / 2 - 2, mw * frac, 4, c["accentDeco"], None, 2))
                elif isinstance(cell, tuple) and cell[0] == "tag":
                    out.append(self.tag(tx, ry + (row_h - 20) / 2, cell[1], cell[2], align="start" if al == "l" else "end")[0])
                elif isinstance(cell, tuple) and cell[0] == "icon":
                    _, ic, lab, accent = cell
                    out.append(icon(ic, tx, ry + (row_h - 16) / 2, 16, c["iconAccent"] if accent else c["iconBase"]))
                    out.append(text(tx + 26, ry + (row_h - 20) / 2, lab, "body", c["text"]))
                elif isinstance(cell, tuple) and cell[0] == "check":
                    out.append(self.checkbox(tx, ry + (row_h - 20) / 2, "", cell[1])[0])
                else:
                    col = c["textSub"] if (ci > 0 and al == "l" and not isinstance(cell, tuple)) else c["text"]
                    if isinstance(cell, tuple) and cell[0] == "sub":
                        cell, col = cell[1], c["textSub"]
                    out.append(text(tx, ry + (row_h - 20) / 2, str(cell), "body", col, anchor="start" if al == "l" else "end"))
                cx += cw
            out.append(line(x, ry + row_h - 1, x + w, ry + row_h - 1, c["line"]))
            ry += row_h
        return "".join(out), w, ry - y

    def list_rows(self, x, y, w, rows, selected=None, hover=None):
        """rows: (아이콘, 제목, 보조, 뒤 svg 함수 or 글자, 앞 체크 None/bool)"""
        c = self.c
        out = []
        ry = y
        for i, (ic, t, s, trail, chk) in enumerate(rows):
            h = 52 if s else 36
            if i == selected:
                out.append(rect(x, ry, w, h, c["selection"], None, 8))
            elif i == hover:
                out.append(rect(x, ry, w, h, c["rowHover"], None, 8))
            lx = x + 12
            if chk is not None:
                out.append(self.checkbox(lx, ry + (h - 20) / 2, "", chk)[0])
                lx += 30
            if ic:
                out.append(rect(lx, ry + (h - 32) / 2, 32, 32, c["surfaceSunken"], None, 8))
                out.append(icon(ic, lx + 6, ry + (h - 20) / 2, 20, c["iconBase"]))
                lx += 44
            out.append(text(lx, ry + (8 if s else 8), t, "bodyStrong", c["text"]))
            if s:
                out.append(text(lx, ry + 27, s, "small", c["textSub"]))
            if callable(trail):
                r = trail(x + w - 12, ry + h / 2)
                out.append(r[0] if isinstance(r, tuple) else r)
            elif trail:
                out.append(text(x + w - 12, ry + (h - 20) / 2, trail, "body", c["textSub"], anchor="end"))
            if i < len(rows) - 1 and i != selected and i + 1 != selected:
                out.append(line(lx, ry + h - 1, x + w - 12, ry + h - 1, c["line"]))
            ry += h
        return "".join(out), w, ry - y

    def tree(self, x, y, w, nodes, selected=None, hover=None):
        """nodes: (깊이, 아이콘, 글자, 상태: 'open'|'closed'|None|'loading')"""
        c = self.c
        out = []
        for i, (d, ic, t, st) in enumerate(nodes):
            ry = y + i * 32
            if i == selected:
                out.append(rect(x, ry, w, 32, c["selection"], None, 6))
                out.append(rect(x, ry + 6, 3, 20, c["accentDeco"], None, 1.5))
            elif i == hover:
                out.append(rect(x, ry, w, 32, c["rowHover"], None, 6))
            ix = x + 8 + d * 20
            if st in ("open", "closed"):
                out.append(icon("chevron-down" if st == "open" else "chevron-right", ix, ry + 8, 16, c["textSub"]))
            elif st == "loading":
                out.append(self._spinner(ix + 2, ry + 10, 12, c["textSub"]))
            out.append(icon(ic, ix + 20, ry + 8, 16, c["iconAccent"] if i == selected else c["iconBase"]))
            out.append(text(ix + 44, ry + 6, t, "body", c["text"]))
        return "".join(out), w, len(nodes) * 32

    def line_chart(self, x, y, w, h, series, ymax=100, yticks=(0, 50, 100), unit="%", xlabels=None, hover=None,
                   fill=True, legend=None, labels_last=True):
        c = self.c
        out = []
        lw = 36
        px, pw, ph = x + lw, w - lw - (44 if labels_last else 8), h - 24
        for t in yticks:
            ty = y + ph - ph * t / ymax
            out.append(line(px, ty, px + pw, ty, c["chartGrid"]))
            out.append(text(px - 8, ty - 10, f"{t}{unit}" if t == yticks[-1] else str(t), "caption", c["textSub"], anchor="end"))
        if xlabels:
            for i, lab in enumerate(xlabels):
                lx = px + pw * i / (len(xlabels) - 1)
                out.append(text(lx, y + ph + 4, lab, "caption", c["textSub"], anchor="middle" if 0 < i < len(xlabels) - 1 else ("start" if i == 0 else "end")))
        for si, data in enumerate(series):
            col = c["chart"][si]
            n = len(data)
            pts = [(px + pw * i / (n - 1), y + ph - ph * v / ymax) for i, v in enumerate(data)]
            d = "M" + "L".join(f"{f(a)} {f(b)}" for a, b in pts)
            if fill and si == 0:
                out.append(f'<path d="{d}L{f(pts[-1][0])} {f(y + ph)}L{f(pts[0][0])} {f(y + ph)}Z" fill="{col}" fill-opacity="0.12"/>')
            out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
            if labels_last:
                lx, ly = pts[-1]
                out.append(f'<circle cx="{f(lx)}" cy="{f(ly)}" r="3.5" fill="{col}" stroke="{c["surface"]}" stroke-width="2"/>')
                out.append(text(lx + 8, ly - 10, f"{data[-1]:g}{unit}", "small", c["text"], weight=600))
        if hover is not None:
            i, txt = hover
            n = len(series[0])
            hx = px + pw * i / (n - 1)
            out.append(line(hx, y, hx, y + ph, c["strokeStrong"]))
            for si, data in enumerate(series):
                hy = y + ph - ph * data[i] / ymax
                out.append(f'<circle cx="{f(hx)}" cy="{f(hy)}" r="4" fill="{c["chart"][si]}" stroke="{c["surface"]}" stroke-width="2"/>')
            tsvg, tw2, th2 = self.tooltip(0, 0, txt, measure=True)
            out.append(self.tooltip(min(hx + 10, px + pw - tw2), y + 4, txt)[0])
        if legend:
            lx = px
            for si, lab in enumerate(legend):
                out.append(rect(lx, y - 22, 10, 10, c["chart"][si], None, 2, extra=""))
                out.append(text(lx + 14, y - 27, lab, "caption", c["textSub"]))
                lx += 14 + tw(lab, 11) + 16
        return "".join(out), w, h

    def sparkline(self, x, y, w, h, data):
        c = self.c
        mx = max(data) or 1
        pts = [(x + w * i / (len(data) - 1), y + h - h * v / mx) for i, v in enumerate(data)]
        d = "M" + "L".join(f"{f(a)} {f(b)}" for a, b in pts)
        return f'<path d="{d}" fill="none" stroke="{c["chart"][0]}" stroke-width="1.5" stroke-linejoin="round"/>', w, h

    def stacked_bar(self, x, y, w, parts, total, h=12, legend=True):
        """parts: [(라벨, 값, 표시값)] — 2px 표면색 틈, 양 끝 둥글게."""
        c = self.c
        out = [rect(x, y, w, h, c["track"], None, h / 2)]
        cx = x
        for i, (lab, v, shown) in enumerate(parts):
            pw = w * v / total
            out.append(f'<rect x="{f(cx)}" y="{y}" width="{f(max(pw - 2, 1))}" height="{h}" rx="{3 if 0 < i else h / 2}" fill="{c["chart"][i]}"/>')
            cx += pw
        if legend:
            lx = x
            for i, (lab, v, shown) in enumerate(parts):
                out.append(rect(lx, y + h + 12, 10, 10, c["chart"][i], None, 2))
                out.append(text(lx + 16, y + h + 7, f"{lab} {shown}", "small", c["textSub"]))
                lx += 16 + tw(f"{lab} {shown}", 12) + 20
        return "".join(out), w, h + (30 if legend else 0)

    def progress(self, x, y, w, value=None, label=None, value_text=None, kind="default", thin=False, phase=0.35):
        c = self.c
        th = 4 if thin else 6
        out = []
        oy = y
        if label or value_text:
            if label:
                out.append(text(x, y, label, "small", c["text"], weight=500))
            if value_text:
                out.append(text(x + w, y, value_text, "small", c["textSub"], anchor="end"))
            oy += 24
        out.append(rect(x, oy, w, th, c["track"], None, th / 2))
        col = {"default": c["accentDeco"], "paused": c["textSub"], "error": c["danger"], "done": c["success"],
               "warning": c["warning"]}[kind]
        if value is None:  # 불확정: 30% 길이 막대
            out.append(rect(x + w * phase, oy, w * 0.3, th, col, None, th / 2))
        else:
            out.append(rect(x, oy, max(w * value, th), th, col, None, th / 2))
        return "".join(out), w, oy - y + th

    def scrollbar(self, x, y, h, pos=0.2, size=0.35, state="idle"):
        c = self.c
        out = []
        wdt = 10 if state in ("hover", "pressed") else 6
        if state in ("hover", "pressed"):
            out.append(rect(x, y, 12, h, c["surfaceSunken"], None, 6))
        col = {"idle": c["border"], "hover": c["strokeStrong"], "pressed": c["textSub"]}[state]
        out.append(rect(x + (12 - wdt) / 2, y + 2 + (h - 4) * pos, wdt, max(32, (h - 4) * size), col, None, wdt / 2))
        return "".join(out), 12, h

    def tooltip(self, x, y, s, measure=False, shortcut=None):
        c = self.c
        w = tw(s, 12) + 16 + (tw(shortcut, 12) + 10 if shortcut else 0)
        h = 26
        if measure:
            return "", w, h
        out = [rect(x, y, w, h, c["tooltipBg"], c["tooltipBorder"], self.R["tooltip"])]
        out.append(text(x + 8, y + 3, s, "small", c["tooltipText"]))
        if shortcut:
            out.append(text(x + w - 8, y + 3, shortcut, "small", c["tooltipText"], anchor="end", extra=' opacity="0.7"'))
        return "".join(out), w, h

    # -------------------------------------------------------------- 상태 화면
    def state_view(self, x, y, w, h, kind, title, body, actions=(), compact=False):
        c = self.c
        isz = 32 if compact else 48
        ic, accent = {"loading": ("refresh", None), "empty": ("folder", None), "unsupported": ("info", None),
                      "error": ("warning", None), "noPermission": ("lock", None)}[kind]
        lines = body.split("\n")
        total = isz + 16 + 24 + 6 + len(lines) * 20 + (20 + 32 if actions else 0)
        if kind == "loading":
            total = 6 + 16 + 24 + len(lines) * 20
        top = y + (h - total) / 2
        cx = x + w / 2
        out = []
        if kind == "loading":
            out.append(self.progress(cx - 80, top, 160, None)[0])
            ty = top + 22
        else:
            out.append(rect(cx - isz / 2 - 12, top - 12, isz + 24, isz + 24, c["surfaceSunken"], None, (isz + 24) / 2))
            col = {"error": c["warning"]}.get(kind, c["iconBase"])
            out.append(icon(ic, cx - isz / 2, top, isz, col, 1.6))
            ty = top + isz + 16 + 6
        out.append(text(cx, ty, title, "subtitle" if compact else "title", c["text"], anchor="middle"))
        ty += 28
        for ln in lines:
            out.append(text(cx, ty, ln, "body", c["textSub"], anchor="middle"))
            ty += 20
        if actions:
            ty += 16
            widths = [self.button(0, 0, a, v, size="md")[1] for a, v in actions]
            bx = cx - (sum(widths) + 8 * (len(widths) - 1)) / 2
            for (a, v), bw in zip(actions, widths):
                out.append(self.button(bx, ty, a, v)[0])
                bx += bw + 8
        return "".join(out), w, h

    def state_inline(self, x, y, w, h, kind, title, body, action=None):
        """넓고 낮은 영역용 stateView: 아이콘 왼쪽, 글자 오른쪽, 동작 끝."""
        c = self.c
        ic = {"empty": "folder", "unsupported": "info", "error": "warning", "noPermission": "lock"}[kind]
        cy = y + h / 2
        out = [rect(x, cy - 22, 44, 44, c["surfaceSunken"], None, 22),
               icon(ic, x + 10, cy - 12, 24, c["warning"] if kind == "error" else c["iconBase"], 1.8),
               text(x + 60, cy - 22, title, "bodyStrong", c["text"]), text(x + 60, cy, body, "small", c["textSub"])]
        if action:
            _, bw, _ = self.button(0, 0, action, "secondary")
            out.append(self.button(x + w - bw, cy - 16, action, "secondary")[0])
        return "".join(out), w, h

    def skeleton_rows(self, x, y, w, n=4):
        c = self.c
        out = []
        for i in range(n):
            ry = y + i * 52
            out.append(rect(x + 12, ry + 10, 32, 32, c["surfaceSunken"], None, 8))
            out.append(rect(x + 56, ry + 14, w * (0.42 - 0.05 * (i % 3)), 10, c["surfaceSunken"], None, 5))
            out.append(rect(x + 56, ry + 31, w * 0.24, 8, c["surfaceSunken"], None, 4))
        return "".join(out), w, n * 52

    # -------------------------------------------------------------- 창과 대화상자
    def window(self, x, y, w, h, title, active=True, app_icon=None, close_hover=False):
        """KWin Breeze 장식 + KokageAzure 색 구성. 본문 영역 좌표를 함께 돌려준다."""
        c = self.c
        out = [rect(x, y, w, h, c["window"], c["border"] if active else c["line"], self.R["window"])]
        tb = c["surface"] if active else c["window"]
        out.append(f'<path d="M{x + 0.5} {y + 32}V{y + 12.5}a12 12 0 0 1 12-12h{w - 25}a12 12 0 0 1 12 12V{y + 32}z" fill="{tb}"/>')
        out.append(line(x + 1, y + 32, x + w - 1, y + 32, c["line"]))
        tx = x + 14
        if app_icon:
            out.append(icon(app_icon, x + 12, y + 8, 16, c["iconAccent"] if active else c["textSub"]))
            tx += 22
        out.append(text(tx, y + 6, title, "subtitle", c["text"] if active else c["textSub"], size=13, weight=600))
        bx = x + w - 34
        for i, ic in enumerate(("close", "external", "minus")):
            ix = bx - i * 30
            if ic == "close" and close_hover:
                out.append(rect(ix, y + 2, 28, 28, c["dangerFill"], None, 6))
            col = c["onDanger"] if (ic == "close" and close_hover) else (c["textSub"] if active else c["disabled"])
            if ic == "external":
                out.append(rect(ix + 8.5, y + 10.5, 11, 11, "none", col, 2, 1.5))
            else:
                out.append(icon(ic, ix + 7, y + 9, 14, col, 2))
        return "".join(out), (x + 1, y + 33, w - 2, h - 34)

    def dialog(self, x, y, kind, title, body, buttons, w=440, extra=None, extra_h=0, app="Kokage"):
        """kind: confirm|destructive|error|permission. buttons: [(글자, 변형, 상태)] 오른쪽 정렬."""
        c = self.c
        lines = body.split("\n")
        h = 33 + 24 + 32 + 12 + 26 + len(lines) * 20 + extra_h + 24 + 32 + 24
        out = []
        wsvg, (bx, by, bw, bh) = self.window(x, y, w, h, app, True)
        out.append(wsvg)
        out.append(rect(bx, by, bw, bh - 11, c["surface"]))
        out.append(f'<path d="M{bx} {by + bh - 12}h{bw}v0a11 11 0 0 1-11 11H{bx + 11}a11 11 0 0 1-11-11z" fill="{c["surface"]}"/>')
        ic, col = {"confirm": ("info", c["accent"]), "destructive": ("warning", c["danger"]), "error": ("error", c["danger"]),
                   "permission": ("shield", c["accent"])}[kind]
        cy = by + 24
        out.append(icon(ic, x + 24, cy, 32, col, 1.8))
        cy += 44
        out.append(text(x + 24, cy, title, "title", c["text"]))
        cy += 30
        for ln in lines:
            out.append(text(x + 24, cy, ln, "body", c["textSub"]))
            cy += 20
        if extra:
            out.append(extra(x + 24, cy + 8, w - 48))
            cy += extra_h
        cy += 24
        rx = x + w - 24
        for lab, var, st in reversed(buttons):
            _, bw2, _ = self.button(0, 0, lab, var)
            rx -= bw2
            out.append(self.button(rx, cy, lab, var, st or "default")[0])
            rx -= 8
        return "".join(out), w, h

    # -------------------------------------------------------------- 패널(위쪽 띠)
    def panel(self, x, y, w, active="파일", apps=("파일", "메모장", "브라우저"), status=("78%", "6.1W", "5시간 12분"),
              clock="12월 7일 (월) 오전 11:04"):
        c = self.c
        out = [rect(x, y, w, 34, c["bar"]), line(x, y + 33, x + w, y + 33, c["border"])]
        out.append(rect(x + 10, y + 4, 26 + tw("코카게", 13, 600) + 14, 26, c["chip"], None, 7))
        out.append(logo(x + 18, y + 9, 16, c["logoSmall"]))
        out.append(text(x + 40, y + 7, "코카게", "label", c["text"], weight=600))
        cx = x + 10 + 26 + tw("코카게", 13, 600) + 14 + 12
        out.append(line(cx, y + 9, cx, y + 25, c["border"]))
        cx += 10
        for a in apps:
            aw = tw(a, 13, 500) + 20
            out.append(text(cx + 10, y + 7, a, "label", c["text"] if a == active else c["textSub"]))
            if a == active:
                out.append(rect(cx + 6, y + 30, aw - 12, 2, c["accentDeco"], None, 1))
            cx += aw
        rx = x + w - 12
        out.append(text(rx, y + 7, clock, "small", c["text"], anchor="end", size=13))
        rx -= tw(clock, 13) + 14
        if status:
            pill = "  ".join(status)
            pw = tw(pill, 12) + 50
            out.append(rect(rx - pw, y + 5, pw, 24, "none", c["border"], 12))
            out.append(rect(rx - pw + 10, y + 12, 18, 10, "none", c["textSub"], 2.5, 1.2))
            out.append(rect(rx - pw + 12, y + 14, 10, 6, c["accentDeco"], None, 1))
            out.append(text(rx - pw + 36, y + 7, pill, "small", c["text"]))
            rx -= pw + 12
        for ic in ("sound", "wifi"):
            out.append(icon(ic, rx - 16, y + 9, 16, c["textSub"], 2))
            rx -= 28
        return "".join(out), w, 34

    # -------------------------------------------------------------- 알림 · 앱 타일
    def app_tile(self, x, y, size, ic, accent_path=None):
        """앱 아이콘 타일(아이콘 테마 scalable/apps 축소형): tile 바탕 + tileBorder + 글리프."""
        c = self.c
        r = size * 0.27
        g = size * 0.56
        out = [rect(x, y, size, size, c["tile"], c["tileBorder"], r)]
        out.append(icon(ic, x + (size - g) / 2, y + (size - g) / 2, g, c["iconBase"], 1.8 if g >= 18 else 2,
                        c["iconAccent"], [accent_path] if accent_path else None))
        return "".join(out), size, size

    def notification(self, x, y, app, app_icon, title, body=None, time="지금", actions=(), progress=None,
                     kind="normal", w=360, hover=False, count=None):
        """lxqt-notificationd 팝업 규격. kind: normal|critical|low."""
        c = self.c
        lines = body.split("\n") if body else []
        h = 14 + 18 + 8 + 20 + len(lines) * 18 + (14 + 6 if progress is not None else 0) + (12 + 28 if actions else 0) + 14
        bd = c["strokeStrong"] if hover else c["border"]
        out = [rect(x, y, w, h, c["surfaceRaised"], bd, self.R["card"])]
        if kind == "critical":
            out.append(f'<path d="M{x + 1.5} {y + 12}v{h - 24}" stroke="{c["danger"]}" stroke-width="3" stroke-linecap="round"/>')
        cy = y + 14
        col = c["danger"] if kind == "critical" else c["iconBase"]
        out.append(icon(app_icon, x + 16, cy + 1, 16, col, 2))
        meta = f"{app} · {time}" + (f" · {count}개" if count else "")
        out.append(text(x + 40, cy, meta, "caption", c["textSub"], size=11, weight=500))
        out.append(icon("close", x + w - 28, cy + 3, 12, c["textSub"], 2.2))
        cy += 26
        out.append(text(x + 16, cy, title, "bodyStrong", c["text"]))
        cy += 22
        for ln in lines:
            out.append(text(x + 16, cy, ln, "small", c["textSub"]))
            cy += 18
        if progress is not None:
            cy += 8
            out.append(self.progress(x + 16, cy, w - 32, progress, thin=True)[0])
            cy += 12
        if actions:
            cy += 10
            rx = x + w - 16
            for lab, var in reversed(actions):
                _, bw, _ = self.button(0, 0, lab, var, size="sm")
                rx -= bw
                out.append(self.button(rx, cy, lab, var, size="sm")[0])
                rx -= 8
        return "".join(out), w, h

    def _spinner(self, x, y, s, color):
        r = s / 2 - 1.5
        cx, cy = x + s / 2, y + s / 2
        return (f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="none" stroke="{color}" stroke-opacity="0.25" stroke-width="2"/>'
                f'<path d="M{f(cx)} {f(cy - r)}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(r)}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round"/>')

    def _c(self, key):
        if key in ("transparent", "none"):
            return "none"
        return self.c.get(key, key)


SPEC_STATES = {c["id"]: c["states"] for c in SPEC["components"]}


def svg_doc(w, h, body, bg=None, title=""):
    b = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<title>{escape(title)}</title>{b}{body}</svg>')
