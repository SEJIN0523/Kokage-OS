#!/usr/bin/env python3
"""Kokage 셸 · 시스템 디자인 v3 생성기.

  design/logo/wordmark/*.svg        글자 로고 · 로고 조합 (윤곽선)
  design/shell/*.svg                런처 · 알림 · 입력기 · 트레이
  design/system/grub*.svg, recovery-*.svg
  themes/fcitx5/Kokage-Azure-*/     Fcitx5 classicui 테마 (theme.conf + SVG)
  themes/grub/kokage/               GRUB 테마 (theme.txt + SVG 원본, PNG/pf2는 빌드 때 생성)

kit.py 컴포넌트와 build_icons.py 상태 아이콘을 그대로 쓴다.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kit  # noqa: E402
import build_icons as bi  # noqa: E402
from kit import Kit, TOK, BRAND, text, rect, line, icon, logo, tw, svg_doc, f, MARK  # noqa: E402

ROOT = kit.ROOT
WRITTEN = []
SW, SH = 1280, 800


def write(rel, s):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if s.endswith("\n") else s + "\n", encoding="utf-8", newline="\n")
    WRITTEN.append(rel)


def wall(k, uid):
    import build_ui
    return build_ui.wallpaper(k, uid=uid)


# ======================================================================= 글자 로고
def wordmarks():
    import outline
    need = ["MPLUSRounded1c-ExtraBold.ttf", "NotoSansKR-800.ttf", "NotoSansKR-500.ttf"]
    if not all(outline.available(n) for n in need):
        print("skip wordmark (글꼴 파일 없음: KOKAGE_FONT_DIR)")
        return
    M, K8, K5 = need
    out = {}
    # 라틴 'kokage' — 캔버스: M PLUS Rounded 1c ExtraBold, 자간 -0.01em
    size = 100
    d, w = outline.text_path(M, "kokage", size, 0, 0, -0.01)
    xh = outline.x_height(M, size)
    asc = outline.cap_height(M, size) * 1.02  # k의 올림 높이 ≈ 대문자 높이
    pad = 4

    def doc(body, w_, h_, title):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f(w_)} {f(h_)}" width="{f(w_)}" height="{f(h_)}" role="img">'
                f'<title>{title}</title>{body}</svg>')
    h = asc + pad * 2 + 8
    base_y = pad + asc
    for name, col in (("kokage-wordmark", BRAND["navy"]), ("kokage-wordmark-white", "#FFFFFF"), ("kokage-wordmark-sky", BRAND["sky"]),
                      ("kokage-wordmark-current", "currentColor")):
        out[name] = doc(f'<path d="{d}" transform="translate({pad} {f(base_y)})" fill="{col}"/>', w + pad * 2, h + 4, "kokage")
    # 로고 + 라틴 (가로) — 로고 크기 = 올림 높이 × 1.22, 간격 = 로고의 30%, 로고 중심 = 글자 높이 중심
    ms = asc * 1.22
    gap = ms * 0.3
    text_mid = base_y - asc / 2

    def lockup(mark_fill, text_fill, word_d, word_w, uid):
        defs = ""
        mf = mark_fill
        if mark_fill == "gradient":
            defs = (f'<defs><linearGradient id="g{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5195E1"/>'
                    f'<stop offset="1" stop-color="#A8D8F6"/></linearGradient></defs>')
            mf = f"url(#g{uid})"
        my = text_mid - ms / 2
        body = (defs + f'<path d="{MARK}" fill="{mf}" fill-rule="evenodd" transform="translate({pad} {f(my)}) scale({f(ms / 100)})"/>' +
                f'<path d="{word_d}" transform="translate({f(pad + ms + gap)} {f(base_y)})" fill="{text_fill}"/>')
        top = min(0, my - pad)
        return body, pad + ms + gap + word_w + pad, max(h, my + ms + pad)
    for name, mfill, tfill in (("kokage-lockup-light", "#5195E1", BRAND["navy"]), ("kokage-lockup-dark", "gradient", "#E8EEF8"),
                               ("kokage-lockup-mono", BRAND["navy"], BRAND["navy"]), ("kokage-lockup-white", "#FFFFFF", "#FFFFFF")):
        body, w_, h_ = lockup(mfill, tfill, d, w, name)
        out[name] = doc(body, w_, h_, "Kokage")
    # 한글 '코카게 OS' — 캔버스: Noto Sans KR ExtraBold(800) 자간 -0.02em + 'OS' Medium(500) 물빛
    kd, kw = outline.text_path(K8, "코카게", size, 0, 0, -0.02)
    od, ow = outline.text_path(K5, "OS", size, 0, 0, -0.02)
    kh = size * 0.74  # 한글 글자면 높이(근사)
    space = size * 0.24
    for name, mfill, tfill, ofill in (("kokage-lockup-ko-light", "#5195E1", BRAND["navy"], "#2F6DB8"),
                                      ("kokage-lockup-ko-dark", "gradient", "#E4F3FD", BRAND["sky"])):
        defs, mf = "", mfill
        if mfill == "gradient":
            defs = (f'<defs><linearGradient id="g{name}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5195E1"/>'
                    f'<stop offset="1" stop-color="#A8D8F6"/></linearGradient></defs>')
            mf = f"url(#g{name})"
        ms2 = kh * 1.25
        by = pad + (ms2 - kh) / 2 + kh * 0.97
        mid = by - kh * 0.47
        body = (defs + f'<path d="{MARK}" fill="{mf}" fill-rule="evenodd" transform="translate({pad} {f(mid - ms2 / 2)}) scale({f(ms2 / 100)})"/>'
                f'<path d="{kd}" transform="translate({f(pad + ms2 * 1.3)} {f(by)})" fill="{tfill}"/>'
                f'<path d="{od}" transform="translate({f(pad + ms2 * 1.3 + kw + space)} {f(by)})" fill="{ofill}"/>')
        out[name] = doc(body, pad + ms2 * 1.3 + kw + space + ow + pad, ms2 + pad * 2 + 6, "코카게 OS")
    # 세로 조합 (블루 타일)
    tile = 240
    msz = 92
    dd, ww = outline.text_path(M, "kokage", 44, 0, 0, -0.01)
    body = (f'<rect width="{tile}" height="{tile}" rx="{tile * 0.276}" fill="#5195E1"/>'
            f'<path d="{MARK}" fill="#FFFFFF" fill-rule="evenodd" transform="translate({(tile - msz) / 2} 50) scale({msz / 100})"/>'
            f'<path d="{dd}" transform="translate({f((tile - ww) / 2)} 196)" fill="#FFFFFF"/>')
    out["kokage-lockup-stacked-blue"] = doc(body, tile, tile, "Kokage")
    for n, s in out.items():
        write(f"design/logo/wordmark/{n}.svg", s)
    # 검수 시트
    k = Kit("light")
    c = k.c
    sh = [rect(0, 0, 1440, 760, "#EEF3FA"), text(64, 40, "글자 로고 — 윤곽선 SVG", "pageTitle", c["text"], size=28, weight=700),
          text(64, 80, "라틴 kokage: M PLUS Rounded 1c ExtraBold · 한글 코카게 OS: Noto Sans KR ExtraBold + Medium (최초 캔버스 정책 유지). OS에 글꼴 설치 없음", "body", c["textSub"])]
    cards = [("kokage-lockup-light", "#FFFFFF"), ("kokage-lockup-dark", "#0C1222"), ("kokage-lockup-ko-light", "#FFFFFF"), ("kokage-lockup-ko-dark", "#0C1222")]
    for i, (n, bg) in enumerate(cards):
        x = 64 + (i % 2) * 664
        y = 130 + (i // 2) * 200
        sh.append(rect(x, y, 640, 176, bg, "#DCE5F1" if bg == "#FFFFFF" else None, 20))
        inner = out[n].split(">", 1)[1].rsplit("</svg>", 1)[0]
        vb = out[n].split('viewBox="')[1].split('"')[0].split()
        vw, vh = float(vb[2]), float(vb[3])
        sc = 64 / vh
        sh.append(f'<g transform="translate({f(x + (640 - vw * sc) / 2)} {f(y + (176 - vh * sc) / 2)}) scale({f(sc)})">{inner}</g>')
        sh.append(text(x + 16, y + 148, n, "caption", "#8D9AB0" if bg != "#FFFFFF" else c["textSub"]))
    inner = out["kokage-lockup-stacked-blue"].split(">", 1)[1].rsplit("</svg>", 1)[0]
    sh.append(f'<g transform="translate(64 540) scale(0.66)">{inner}</g>')
    sh.append(text(240, 560, "세로 조합 · 설치 USB · 웹", "body", c["textSub"]))
    sh.append(text(240, 590, "여백: 로고 지름의 32% 이상 · 간격: 로고 크기의 30% · 최소 크기: 로고 16px, 글자 높이 10px", "small", c["textSub"]))
    sh.append(text(240, 616, "한글 조합의 'OS'는 Medium 물빛/진한 블루. 회전 · 늘이기 · 윤곽선 추가 금지", "small", c["textSub"]))
    write("design/logo/wordmark/sheet.svg", svg_doc(1440, 760, "".join(sh), None, "wordmark sheet"))


# ======================================================================= 런처
APPS = [("folder", "파일", "파일 탐색기"), ("globe", "Firefox ESR", "웹 브라우저"), ("terminal", "터미널", "QTerminal"),
        ("file", "메모장", "KWrite"), ("image", "사진", "LXImage-Qt"), ("gauge", "시스템 모니터", "자원 사용량"),
        ("package", "소프트웨어", "설치 · 업데이트"), ("gear", "설정", "Control Center")]
CATS = ["즐겨찾기", "모든 앱", "보조 프로그램", "그래픽", "인터넷", "멀티미디어", "사무", "시스템", "설정"]


def launcher(k, x, y, state="default"):
    c = k.c
    w, h = 640, 520
    o = [rect(x, y, w, h, c["surfaceRaised"], c["border"], 12)]
    q = {"default": "", "search": "배터", "empty": "zzzz"}[state]
    o.append(k.search(x + 16, y + 16, w - 32, q, "focus", "앱 · 설정 검색", count={"search": "3개", "empty": "결과 없음"}.get(state))[0])
    o.append(line(x, y + 63, x + w, y + 63, c["line"]))
    lw = 440
    if state == "default":
        rows = APPS
        sel = 0
    elif state == "search":
        rows = [("battery", "전원 · 배터리", "설정 › 시스템"), ("gauge", "시스템 모니터", "자원 사용량"), ("leaf", "전원 모드", "설정 › 전원 · 배터리")]
        sel = 0
    else:
        rows, sel = [], None
    for i, (ic, nm, sub) in enumerate(rows):
        ry = y + 72 + i * 48
        if i == sel:
            o.append(rect(x + 8, ry, lw - 16, 44, c["selection"], None, 8))
        o.append(k.app_tile(x + 18, ry + 8, 28, ic)[0])
        o.append(text(x + 58, ry + 3, nm, "bodyStrong", c["text"]))
        o.append(text(x + 58, ry + 22, sub, "small", c["textSub"]))
    if state == "empty":
        o.append(k.state_view(x, y + 64, lw, 360, "empty", "찾는 앱이 없습니다", "다른 이름으로 검색하거나\n소프트웨어에서 설치하세요", [("소프트웨어 열기", "secondary")], compact=True)[0])
    o.append(line(x + lw, y + 64, x + lw, y + h - 56, c["line"]))
    if state == "default":
        for i, cat in enumerate(CATS):
            cy = y + 72 + i * 38
            if i == 0:
                o.append(rect(x + lw + 8, cy, w - lw - 16, 34, c["selection"], None, 8) + rect(x + lw + 8, cy + 7, 3, 20, c["accentDeco"], None, 1.5))
            o.append(text(x + lw + 22, cy + 7, cat, "label", c["text"] if i == 0 else c["textSub"], weight=600 if i == 0 else 500))
    else:
        o.append(text(x + lw + 22, y + 80, "검색 범위", "caption", c["textSub"], weight=600))
        for i, cat in enumerate(("앱", "설정 페이지")):
            o.append(k.checkbox(x + lw + 22, y + 108 + i * 30, cat, True)[0])
    o.append(line(x, y + h - 56, x + w, y + h - 56, c["line"]))
    o.append(f'<circle cx="{x + 32}" cy="{y + h - 28}" r="14" fill="#1C2747"/>' + logo(x + 22, y + h - 38, 20, "gradient"))
    o.append(text(x + 54, y + h - 38, "정세진", "label", c["text"]))
    bx = x + w - 16 - 4 * 36
    for i, ic in enumerate(("lock", "logout", "moon", "power")):
        o.append(k.icon_button(bx + i * 36, y + h - 44, ic)[0])
    return "".join(o)


def screen_launcher(k, state):
    o = [wall(k, "ln"), k.panel(0, 0, SW, active="", apps=("파일", "메모장"))[0], launcher(k, 8, 38, state)]
    return svg_doc(SW, SH, "".join(o), None, f"launcher {state}")


# ======================================================================= 알림
def tray_strip(k, x, y, names, mode):
    c = k.c
    st = {n: b for ns, b, _ in bi.status_set(TOK["themes"]["azure"][mode]) for n in ns}
    o = [rect(x, y, 34 + 26 * len(names), 34, c["bar"])]
    for i, n in enumerate(names):
        o.append(f'<g transform="translate({x + 12 + i * 26} {y + 9})">{bi.svg24(st[n], 16)}</g>')
    return "".join(o)


def screen_notifications(k):
    c = k.c
    mode = k.mode
    o = [wall(k, "nt"), k.panel(0, 0, SW, active="파일")[0]]
    x = SW - 360 - 16
    y = 42
    items = [
        dict(app="소프트웨어", app_icon="package", title="업데이트 3개를 설치했습니다", body="다시 시작하면 새 커널이 적용됩니다", actions=[("나중에", "subtle"), ("다시 시작", "secondary")]),
        dict(app="파일", app_icon="folder", title="복사하는 중 — 사진 128개", body="USB 메모리로 · 약 40초 남음", progress=0.46, time="1분 전"),
        dict(app="전원", app_icon="battery", title="배터리가 7% 남았습니다", body="AC 전원에 연결하세요. 3%에서 최대 절전으로 들어갑니다.", kind="critical", actions=[("절전 모드", "secondary")]),
    ]
    for it in items:
        svg, w, h = k.notification(x, y, **it)
        o.append(svg)
        y += h + 8
    return svg_doc(SW, SH, "".join(o), None, "notifications")


def notification_sheet(k):
    c = k.c
    mode = k.mode
    o = [rect(0, 0, 1440, 980, c["window"]), text(64, 40, "알림 · 알림 상태", "pageTitle", c["text"], size=28, weight=700),
         text(64, 80, "lxqt-notificationd 팝업 규격 (components.json — notification). 360 폭, 오른쪽 위, 그림자 없음", "body", c["textSub"])]
    col = [
        (dict(app="네트워크", app_icon="wifi", title="kokage-5G에 연결했습니다", body="신호 좋음 · 자동 연결"), "normal"),
        (dict(app="소프트웨어", app_icon="package", title="업데이트 3개를 설치할 수 있습니다", body="보안 업데이트 1개 포함", actions=[("나중에", "subtle"), ("보기", "secondary")]), "동작 2개"),
        (dict(app="파일", app_icon="folder", title="복사하는 중 — 사진 128개", body="USB 메모리로 · 약 40초 남음", progress=0.46, time="1분 전"), "진행 (replaces_id로 갱신)"),
        (dict(app="파일", app_icon="folder", title="복사하는 중 — 사진 128개", body="USB 메모리로", hover=True), "hover — 닫힘 타이머 멈춤"),
    ]
    col2 = [
        (dict(app="전원", app_icon="battery", title="배터리가 7% 남았습니다", body="AC 전원에 연결하세요. 3%에서 최대 절전으로 들어갑니다.", kind="critical", actions=[("절전 모드", "secondary")]), "critical — 닫을 때까지 유지"),
        (dict(app="저장장치", app_icon="drive", title="시스템 저장 공간이 부족합니다", body="2.1 GB 남음 (1%) · 업데이트가 실패할 수 있습니다", kind="critical", actions=[("정리하기", "secondary")]), "critical — 저장 공간"),
        (dict(app="디스플레이", app_icon="display", title="기본 그래픽 모드로 시작했습니다", body="그래픽 드라이버를 불러오지 못했습니다.\n진단에서 원인을 볼 수 있습니다.", actions=[("진단 열기", "secondary")]), "복구 안내"),
    ]
    y = 128
    for spec, cap in col:
        svg, w, h = k.notification(64, y, **spec)
        o.append(svg + text(64, y + h + 6, cap, "caption", c["textSub"]))
        y += h + 36
    y = 128
    for spec, cap in col2:
        svg, w, h = k.notification(464, y, **spec)
        o.append(svg + text(464, y + h + 6, cap, "caption", c["textSub"]))
        y += h + 36
    # 방해 금지 + 미확인 목록
    x3 = 880
    o.append(text(x3, 128, "트레이 — 알림 상태", "subtitle", c["text"]))
    for i, (names, cap) in enumerate(((["notifications"], "보통"), (["notifications-new"], "미확인 있음"), (["notifications-disabled"], "방해 금지"))):
        o.append(tray_strip(k, x3, 160 + i * 48, names, mode) + text(x3 + 70, 168 + i * 48, cap, "small", c["textSub"]))
    o.append(text(x3, 320, "미확인 알림 (lxqt-notificationd 'Unattended Notifications')", "subtitle", c["text"]))
    lx, ly, lw = x3, 352, 400
    o.append(rect(lx, ly, lw, 330, c["surfaceRaised"], c["border"], 12))
    o.append(text(lx + 16, ly + 14, "미확인 알림 4개", "bodyStrong", c["text"]))
    o.append(k.button(lx + lw - 16 - 90, ly + 8, "모두 지우기", "subtle", size="sm", w=90)[0])
    o.append(k.setting_row(lx + 16, ly + 44, lw - 32, "방해 금지", "긴급 알림만 팝업으로 표시", lambda rx, cy: k.switch(rx - 36, cy - 10, True))[0])
    rows = [("package", "소프트웨어", "업데이트 3개를 설치할 수 있습니다", "10분 전"), ("wifi", "네트워크", "kokage-5G에 연결했습니다", "32분 전"),
            ("folder", "파일", "복사를 마쳤습니다 — 사진 128개", "1시간 전 · 외 1개")]
    for i, (ic, app, t, tm) in enumerate(rows):
        ry = ly + 112 + i * 64
        if i == 1:
            o.append(rect(lx + 8, ry - 4, lw - 16, 60, c["rowHover"], None, 8))
        o.append(icon(ic, lx + 20, ry + 4, 16, c["iconBase"], 2))
        o.append(text(lx + 46, ry, f"{app} · {tm}", "caption", c["textSub"], size=11))
        o.append(text(lx + 46, ry + 18, t, "body", c["text"]))
    return svg_doc(1440, 980, "".join(o), None, "notification sheet")


# ======================================================================= 입력기 (Fcitx5)
def candidate_window(k, x, y, cands, sel=0, vertical=False, page=True):
    c = k.c
    items = []
    cx = x + 10
    if vertical:
        w = 180
        h = 12 + len(cands) * 30 + (26 if page else 0)
        o = [rect(x, y, w, h, c["surfaceRaised"], c["border"], 8)]
        for i, ch in enumerate(cands):
            iy = y + 6 + i * 30
            if i == sel:
                o.append(rect(x + 4, iy, w - 8, 30, c["accent"], None, 6))
            fg = c["onAccent"] if i == sel else c["text"]
            o.append(text(x + 14, iy + 6, str(i + 1), "caption", fg if i == sel else c["textSub"], size=11, weight=600))
            o.append(text(x + 34, iy + 4, ch, "body", fg, size=15))
        if page:
            o.append(text(x + w - 14, y + h - 24, "‹  1/3  ›", "caption", c["textSub"], anchor="end"))
        return "".join(o), w, h
    o = []
    widths = [tw(ch, 15) + 34 for ch in cands]
    w = sum(widths) + 20 + (56 if page else 0)
    h = 40
    o.append(rect(x, y, w, h, c["surfaceRaised"], c["border"], 8))
    for i, (ch, wi) in enumerate(zip(cands, widths)):
        if i == sel:
            o.append(rect(cx - 4, y + 5, wi, 30, c["accent"], None, 6))
        fg = c["onAccent"] if i == sel else c["text"]
        o.append(text(cx + 4, y + 11, str(i + 1), "caption", fg if i == sel else c["textSub"], size=11, weight=600))
        o.append(text(cx + 18, y + 8, ch, "body", fg, size=15))
        cx += wi
    if page:
        o.append(icon("chevron-left", x + w - 52, y + 12, 16, c["textSub"], 2) + icon("chevron-right", x + w - 28, y + 12, 16, c["textSub"], 2))
    return "".join(o), w, h


def ime_sheet(k):
    c = k.c
    mode = k.mode
    o = [rect(0, 0, 1440, 900, c["window"]), text(64, 40, "입력기 — Fcitx5 후보 창 · 입력 상태", "pageTitle", c["text"], size=28, weight=700),
         text(64, 80, "한글은 앱 안에서 조합(밑줄)하고, 후보 창은 한자 변환처럼 후보가 있을 때만 뜬다. themes/fcitx5 테마로 구현", "body", c["textSub"])]
    # 편집기 창 속 장면
    wsvg, (bx, by, bw, bh) = k.window(64, 128, 760, 320, "메모 — KWrite", True, "file")
    o.append(wsvg + rect(bx, by, bw, bh - 11, c["surface"]))
    tx, ty = bx + 24, by + 24
    o.append(text(tx, ty, "코카게 OS 디자인 회의 — 내일 오전 10시", "body", c["text"], size=15))
    o.append(text(tx, ty + 30, "참석: 세진, 코덱스, ", "body", c["text"], size=15))
    px = tx + tw("참석: 세진, 코덱스, ", 15)
    pre = "한"
    o.append(rect(px - 1, ty + 31, tw(pre, 15) + 2, 22, c["selection"], None, 3))
    o.append(text(px, ty + 30, pre, "body", c["text"], size=15))
    o.append(line(px, ty + 52, px + tw(pre, 15), ty + 52, c["text"], 1.5))
    cw, cww, chh = candidate_window(k, px - 10, ty + 60, ["韓", "漢", "寒", "限", "恨"])
    o.append(cw)
    o.append(text(64, 462, "① 조합 중 글자: 앱 안 밑줄 + selection 바탕 / ② 한자 키 → 가로 후보 창: 선택 후보 accent", "caption", c["textSub"]))
    # 상태 모음
    x2 = 880
    o.append(text(x2, 128, "후보 창 상태", "subtitle", c["text"]))
    o.append(candidate_window(k, x2, 160, ["韓", "漢", "寒", "限", "恨"], 1)[0] + text(x2, 206, "가로 · 두 번째 선택 · 쪽 넘김", "caption", c["textSub"]))
    o.append(candidate_window(k, x2, 236, ["韓 나라 한", "漢 한수 한", "寒 찰 한", "限 한할 한"], 0, vertical=True)[0])
    o.append(text(x2 + 196, 250, "세로 목록 (설정: 세로 후보)", "caption", c["textSub"]))
    o.append(text(x2, 440, "입력기 바꿈 표시 (1초)", "subtitle", c["text"]))
    for i, (lab, ic) in enumerate((("한국어 · 한글", "fcitx-hangul"), ("영어 · 키보드", "input-keyboard"))):
        ix, iy = x2 + i * 230, 472
        st = {n: b for ns, b, _ in bi.status_set(TOK["themes"]["azure"][mode]) for n in ns}
        o.append(rect(ix, iy, 210, 40, c["surfaceRaised"], c["border"], 8))
        o.append(f'<g transform="translate({ix + 12} {iy + 10})">{bi.svg24(st[ic], 20)}</g>')
        o.append(text(ix + 42, iy + 10, lab, "label", c["text"]))
    o.append(text(x2, 540, "위쪽 띠 표시", "subtitle", c["text"]))
    o.append(tray_strip(k, x2, 572, ["fcitx-hangul", "input-keyboard"], mode))
    o.append(text(x2 + 96, 580, "한 = 한글 입력, A = 영문. 한/영 키로 전환", "small", c["textSub"]))
    o.append(text(64, 520, "구현 값 (theme.conf)", "subtitle", c["text"]))
    rows = [("Font", "Pretendard Variable 11 (한자 → Noto Sans CJK KR 폴백)"), ("NormalColor", c["text"]), ("HighlightCandidateColor", c["onAccent"]),
            ("Highlight 바탕", f"highlight.svg — accent {c['accent']}, 반경 6"), ("Background", f"panel.svg — surfaceRaised {c['surfaceRaised']}, 1px {c['border']}, 반경 8"),
            ("EnableBlur", "False (블러 · 그림자 없음)"), ("ScaleWithDPI", "True")]
    o.append(k.properties(64, 552, 760, rows, key_w=200)[0])
    return svg_doc(1440, 900, "".join(o), None, "fcitx5 sheet")


def fcitx_theme():
    for mode in ("light", "dark"):
        c = TOK["themes"]["azure"][mode]
        name = f"Kokage-Azure-{mode.title()}"
        base = f"themes/fcitx5/{name}"
        # 9조각 늘이기 — 모서리 반경보다 큰 여백(Margin)을 둔다
        write(f"{base}/panel.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">'
                                   f'<rect x="0.5" y="0.5" width="39" height="39" rx="8" fill="{c["surfaceRaised"]}" stroke="{c["border"]}"/></svg>')
        write(f"{base}/highlight.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
                                       f'<rect width="24" height="24" rx="6" fill="{c["accent"]}"/></svg>')
        for nm, d in (("prev", "M14 6l-6 6 6 6"), ("next", "M10 6l6 6-6 6")):
            write(f"{base}/{nm}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24">'
                                      f'<path d="{d}" fill="none" stroke="{c["textSub"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        write(f"{base}/radio.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><circle cx="8" cy="8" r="3.5" fill="{c["accent"]}"/></svg>')
        write(f"{base}/arrow.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" fill="none" stroke="{c["textSub"]}" stroke-width="2.4" stroke-linecap="round"/></svg>')
        write(f"{base}/line.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="9" viewBox="0 0 16 9"><rect y="4" width="16" height="1" fill="{c["line"]}"/></svg>')
        conf = f"""# Kokage Azure {mode.title()} — Fcitx5 classicui 테마
# 원본: design/tools/build_shell.py (토큰 design/tokens/kokage-tokens.json). 직접 고치지 말 것.
# 설치: /usr/share/fcitx5/themes/{name}/ , 사용자 설정 ~/.config/fcitx5/conf/classicui.conf 에 Theme={name}
# SVG 이미지는 gdk-pixbuf SVG 로더(librsvg2-common)가 있어야 그려진다. 키 이름은 Debian 13 Fcitx5 기본 테마와 대조할 것(NOT TESTED).

[Metadata]
Name=Kokage Azure {mode.title()}
Version=1
Author=Kokage OS
Description=Kokage Azure {mode} — flat, 1px border, no blur
ScaleWithDPI=True

[InputPanel]
NormalColor={c["text"]}
HighlightCandidateColor={c["onAccent"]}
HighlightColor={c["text"]}
HighlightBackgroundColor={c["selection"]}
Spacing=4
EnableBlur=False
FullWidthHighlight=False
PageButtonAlignment=Bottom

[InputPanel/TextMargin]
Left=8
Right=8
Top=5
Bottom=5

[InputPanel/ContentMargin]
Left=6
Right=6
Top=6
Bottom=6

[InputPanel/Background]
Image=panel.svg

[InputPanel/Background/Margin]
Left=10
Right=10
Top=10
Bottom=10

[InputPanel/Highlight]
Image=highlight.svg

[InputPanel/Highlight/Margin]
Left=7
Right=7
Top=7
Bottom=7

[InputPanel/PrevPage]
Image=prev.svg

[InputPanel/NextPage]
Image=next.svg

[InputPanel/ShadowMargin]
Left=0
Right=0
Top=0
Bottom=0

[Menu]
NormalColor={c["text"]}
HighlightCandidateColor={c["onAccent"]}
Spacing=0

[Menu/Background]
Image=panel.svg

[Menu/Background/Margin]
Left=10
Right=10
Top=10
Bottom=10

[Menu/Highlight]
Image=highlight.svg

[Menu/Highlight/Margin]
Left=7
Right=7
Top=7
Bottom=7

[Menu/Separator]
Image=line.svg

[Menu/CheckBox]
Image=radio.svg

[Menu/SubMenu]
Image=arrow.svg

[Menu/ContentMargin]
Left=4
Right=4
Top=4
Bottom=4

[Menu/TextMargin]
Left=8
Right=8
Top=6
Bottom=6
"""
        write(f"{base}/theme.conf", conf)


# ======================================================================= GRUB
GRUB_BG = TOK["themes"]["azure"]["dark"]["wall"]


def grub_theme():
    c = TOK["themes"]["azure"]["dark"]
    base = "themes/grub/kokage"
    write(f"{base}/src/logo.svg", kit.svg_doc(96, 96, logo(0, 0, 96, "gradient"), None, "logo"))
    # 선택 항목 9조각 (반경 8, 1px focus 테두리) — select_{c,n,s,e,w,ne,nw,se,sw}.png 로 빌드 때 변환
    sel_bg, sel_bd = c["selection"], c["accentDeco"]
    parts = {
        "nw": f'<path d="M8 0.5A7.5 7.5 0 0 0 0.5 8V8h7.5z" fill="{sel_bg}"/><path d="M0.5 8A7.5 7.5 0 0 1 8 0.5" fill="none" stroke="{sel_bd}"/>',
        "ne": f'<path d="M0 0.5A7.5 7.5 0 0 1 7.5 8H0z" fill="{sel_bg}"/><path d="M0 0.5A7.5 7.5 0 0 1 7.5 8" fill="none" stroke="{sel_bd}"/>',
        "sw": f'<path d="M0.5 0A7.5 7.5 0 0 0 8 7.5V0z" fill="{sel_bg}"/><path d="M0.5 0A7.5 7.5 0 0 0 8 7.5" fill="none" stroke="{sel_bd}"/>',
        "se": f'<path d="M7.5 0A7.5 7.5 0 0 1 0 7.5V0z" fill="{sel_bg}"/><path d="M7.5 0A7.5 7.5 0 0 1 0 7.5" fill="none" stroke="{sel_bd}"/>',
    }
    for k_, body in parts.items():
        write(f"{base}/src/select_{k_}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" viewBox="0 0 8 8">{body}</svg>')
    edges = {"n": (8, 1, f'<rect width="8" height="1" fill="{sel_bd}"/>'), "s": (8, 1, f'<rect width="8" height="1" fill="{sel_bd}"/>'),
             "w": (1, 8, f'<rect width="1" height="8" fill="{sel_bd}"/>'), "e": (1, 8, f'<rect width="1" height="8" fill="{sel_bd}"/>'),
             "c": (8, 8, f'<rect width="8" height="8" fill="{sel_bg}"/>')}
    for k_, (w_, h_, body) in edges.items():
        write(f"{base}/src/select_{k_}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_}" height="{h_}" viewBox="0 0 {w_} {h_}">{body}</svg>')
    # 타임아웃 막대
    write(f"{base}/src/progress_bar_c.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4" fill="{c["track"]}"/></svg>')
    write(f"{base}/src/progress_highlight_c.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4" fill="{c["accentDeco"]}"/></svg>')
    theme = f"""# Kokage — GRUB 2 테마 (설치된 시스템 · ISO의 EFI 메뉴)
# 원본: design/tools/build_shell.py. src/*.svg 를 빌드 때 같은 이름의 PNG로 변환해 이 폴더에 둔다.
#   for f in src/*.svg; do rsvg-convert "$f" -o "$(basename "${{f%.svg}}").png"; done
# 글꼴(.pf2)도 빌드 때 grub-mkfont로 만든다 — design/system/README.md 'GRUB' 절의 라이선스 주의 참고.
title-text: ""
desktop-color: "{GRUB_BG}"
terminal-font: "JetBrains Mono Regular 16"
terminal-box: "terminal_box_*.png"
message-font: "JetBrains Mono Regular 14"
message-color: "{c["textSub"]}"

+ image {{
  left = 50%-48
  top = 18%
  file = "logo.png"
}}

+ boot_menu {{
  left = 50%-300
  top = 18%+128
  width = 600
  height = 40%
  item_font = "JetBrains Mono Regular 16"
  selected_item_font = "JetBrains Mono Bold 16"
  item_color = "{c["textSub"]}"
  selected_item_color = "{c["text"]}"
  item_height = 40
  item_padding = 16
  item_spacing = 6
  icon_width = 0
  icon_height = 0
  item_icon_space = 0
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}}

+ progress_bar {{
  id = "__timeout__"
  left = 50%-300
  top = 18%+128+40%+16
  width = 600
  height = 4
  show_text = false
  bar_style = "progress_bar_*.png"
  highlight_style = "progress_highlight_*.png"
}}

+ label {{
  id = "__timeout__"
  left = 50%-300
  top = 18%+128+40%+32
  width = 600
  align = "center"
  color = "{c["textSub"]}"
  font = "JetBrains Mono Regular 14"
  text = "Booting in %d s"
}}

+ label {{
  left = 0
  top = 100%-56
  width = 100%
  align = "center"
  color = "{c["textSub"]}"
  font = "JetBrains Mono Regular 14"
  text = "Up/Down select · Enter boot · e edit · c command line"
}}
"""
    write(f"{base}/theme.txt", theme)


def grub_mock(state="menu"):
    k = Kit("dark")
    c = k.c
    W, H = 1280, 800
    o = [f'<rect width="{W}" height="{H}" fill="{GRUB_BG}"/>', logo(W / 2 - 48, H * 0.18, 96, "gradient")]
    mx, my, mw = W / 2 - 300, H * 0.18 + 128, 600
    entries = ["Kokage OS", "Advanced options for Kokage OS", "Windows Boot Manager (on /dev/nvme0n1p1)", "UEFI Firmware Settings"]
    if state == "advanced":
        entries = ["Kokage OS, with Linux 6.12.120-amd64", "Kokage OS, with Linux 6.12.120-amd64 (recovery mode)",
                   "Kokage OS, with Linux 6.12.118-amd64", "Kokage OS, with Linux 6.12.118-amd64 (recovery mode)"]
    sel = 0 if state != "advanced" else 1
    for i, e in enumerate(entries):
        iy = my + i * 46
        if i == sel:
            o.append(rect(mx, iy, mw, 40, c["selection"], c["accentDeco"], 8))
        o.append(text(mx + 16, iy + 9, e, "body", c["text"] if i == sel else c["textSub"], mono=True, size=16, weight=700 if i == sel else 400))
    by = my + H * 0.4 + 16
    if state == "menu":
        o.append(rect(mx, by, mw, 4, c["track"]) + rect(mx, by, mw * 0.6, 4, c["accentDeco"]))
        o.append(text(W / 2, by + 16, "Booting in 3 s", "body", c["textSub"], anchor="middle", mono=True, size=14))
    o.append(text(W / 2, H - 56, "Up/Down select · Enter boot · e edit · c command line", "body", c["textSub"], anchor="middle", mono=True, size=14))
    return svg_doc(W, H, "".join(o), None, f"GRUB {state}")


# ======================================================================= 오류 · 복구
def recovery_sheet():
    import build_ui
    k = Kit("dark")
    c = k.c
    W = 1440
    o = [rect(0, 0, W, 1500, c["window"]), text(64, 40, "시스템 오류 · 복구 화면", "pageTitle", c["text"], size=28, weight=700),
         text(64, 80, "모두 기존 컴포넌트(대화상자 · 상태 화면 · 알림 · 인라인 알림) 조합. 원인 · 지금 할 수 있는 일 · 자세히 순서", "body", c["textSub"])]
    # 1. 응답 없음 (KWin)
    d1 = k.dialog(64, 128, "destructive", "KWrite가 응답하지 않습니다", "기다리면 다시 응답할 수 있습니다.\n강제로 끝내면 저장하지 않은 내용이 사라집니다.",
                  [("기다리기", "secondary", "focus"), ("강제로 끝내기", "danger", None)], app="KWin")
    o.append(d1[0] + text(64, 128 + d1[2] + 8, "① 앱 응답 없음 — KWin 응답 없음 대화상자에 같은 문구 · 스타일", "caption", c["textSub"]))
    # 2. 업데이트 중단 복구 (소프트웨어 앱 본문)
    x2, y2, w2 = 560, 128, 816
    o.append(rect(x2, y2, w2, 300, c["surface"], c["border"], 12))
    o.append(k.state_inline(x2 + 24, y2 + 20, w2 - 48, 64, "error", "지난 업데이트가 끝나지 않았습니다",
                            "전원이 꺼져 패키지 설정이 중단됐습니다. 복구하면 남은 단계를 다시 실행합니다.", "자세히")[0])
    o.append(k.properties(x2 + 24, y2 + 104, w2 - 48, [("중단된 패키지", "linux-image-6.12.120-amd64 · 설정 안 됨"),
                                                      ("복구 명령", "dpkg --configure -a (권한 필요)"), ("데이터", "사용자 파일은 영향 없음")], key_w=150)[0])
    o.append(k.button(x2 + w2 - 24 - 120, y2 + 236, "지금 복구", "primary", w=120)[0] + k.button(x2 + w2 - 24 - 120 - 8 - 90, y2 + 236, "나중에", "secondary", w=90)[0])
    o.append(text(x2, y2 + 308, "② 업데이트 중단 — 소프트웨어 앱 첫 화면, 다른 작업보다 먼저", "caption", c["textSub"]))
    # 3. 배터리 위험 카운트다운
    d3 = k.dialog(64, 520, "destructive", "배터리가 3% 남았습니다", "30초 뒤 최대 절전으로 들어갑니다.\n작업은 디스크에 저장되어 다시 켜면 이어집니다.",
                  [("지금 최대 절전", "secondary", None), ("AC 연결함", "primary", None)], app="전원",
                  extra=lambda x, y, w: k.progress(x, y, w, 0.5, "남은 시간", "30초")[0], extra_h=46)
    o.append(d3[0] + text(64, 520 + d3[2] + 8, "③ 배터리 위험 — 실제 남은 초를 표시, 가짜 지연 없음", "caption", c["textSub"]))
    # 4. 세션 시작 실패 (greeter)
    gx, gy = 560, 520
    gs = 816 / SW
    o.append(f'<g transform="translate({gx} {gy}) scale({f(gs)})">{build_ui.screen_login(k, "error").replace("암호가 맞지 않습니다", "세션을 시작하지 못했습니다")}</g>')
    o.append(rect(gx, gy, 816, SH * gs, "none", c["border"], 0))
    o.append(text(gx, gy + SH * gs + 8, "④ 세션 시작 실패 — LightDM infobar. 로그 위치는 진단 앱에서 안내 (~/.xsession-errors)", "caption", c["textSub"]))
    # 5. 저장 공간 · 그래픽 알림
    ny = 1100
    n1 = k.notification(64, ny, "저장장치", "drive", "시스템 저장 공간이 부족합니다", "2.1 GB 남음 (1%) · 업데이트가 실패할 수 있습니다", kind="critical", actions=[("정리하기", "secondary")])
    n2 = k.notification(448, ny, "디스플레이", "display", "기본 그래픽 모드로 시작했습니다", "그래픽 드라이버를 불러오지 못했습니다.\n진단에서 원인을 볼 수 있습니다.", actions=[("진단 열기", "secondary")])
    n3 = k.notification(832, ny, "시스템", "warning", "서비스 1개를 시작하지 못했습니다", "bluetooth.service · 블루투스를 쓸 수 없습니다", actions=[("자세히", "subtle")])
    o.append(n1[0] + n2[0] + n3[0])
    o.append(text(64, ny + max(n1[2], n2[2], n3[2]) + 8, "⑤ 알림으로 알리는 문제 — 저장 공간(critical) · 그래픽 대체 모드 · 서비스 실패", "caption", c["textSub"]))
    o.append(text(64, 1340, "부팅 단계 실패는 Plymouth '시작 실패'(plymouth.svg)와 GRUB '복구 모드' 항목(grub-advanced.svg)으로 이어진다.", "body", c["textSub"]))
    o.append(text(64, 1366, "emergency/rescue 셸은 콘솔 영어 메시지 그대로 — 디자인하지 않는다.", "body", c["textSub"]))
    return svg_doc(W, 1420, "".join(o), None, "recovery")


def build():
    wordmarks()
    for mode in ("dark", "light"):
        k = Kit(mode)
        for st in ("default", "search", "empty"):
            write(f"design/shell/launcher-{st}-{mode}.svg", screen_launcher(k, st))
        write(f"design/shell/notifications-{mode}.svg", screen_notifications(k))
        write(f"design/shell/notification-states-{mode}.svg", notification_sheet(k))
        write(f"design/shell/input-method-{mode}.svg", ime_sheet(k))
    fcitx_theme()
    grub_theme()
    write("design/system/grub-menu.svg", grub_mock("menu"))
    write("design/system/grub-advanced.svg", grub_mock("advanced"))
    write("design/system/recovery-dark.svg", recovery_sheet())


if __name__ == "__main__":
    build()
    print(len(WRITTEN), "files")
