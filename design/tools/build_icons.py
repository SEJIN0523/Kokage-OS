#!/usr/bin/env python3
"""Kokage 아이콘 세트 생성기 — 트레이 상태 아이콘, 폴더 · 파일 형식 아이콘.

결과
  themes/icons/Kokage-Azure-{Light,Dark}/16x16/status/*.svg     트레이 · 패널 (16~48 배율)
  themes/icons/Kokage-Azure-{Light,Dark}/16x16/{places,mimetypes,devices}/*.svg  목록 · 사이드바용 선 아이콘
  themes/icons/Kokage-Azure-{Light,Dark}/scalable/{places,mimetypes,devices}/*.svg  32px 이상 채움 아이콘
  design/icons/sheets/{status,files}-{light,dark}.svg              검수용 시트
  themes/icons/*/index.theme                                        디렉터리 추가

이름은 freedesktop 아이콘 이름 규격 + upower · Breeze · NetworkManager가 실제로 요청하는 이름을 함께 둔다.
'-symbolic' 접미사는 따로 만들지 않는다 — 규격의 대체 규칙(접미사를 하나씩 떼며 찾기)으로 찾힌다.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kit  # noqa: E402
from kit import TOK, ICONS, f, text, rect, svg_doc, Kit  # noqa: E402

ROOT = kit.ROOT
WRITTEN = []


def write(rel, s):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if s.endswith("\n") else s + "\n", encoding="utf-8", newline="\n")
    WRITTEN.append(rel)


def svg24(body, size=16):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{size}" height="{size}">{body}</svg>'


def stroke(d, color, w=2.0, op=1.0):
    o = f' stroke-opacity="{op}"' if op < 1 else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{o}/>'


def fill(d, color, op=1.0, extra=""):
    o = f' fill-opacity="{op}"' if op < 1 else ""
    return f'<path d="{d}" fill="{color}"{o}{extra}/>'


SLASH = "M4 4l16 16"
DIM = 0.32

# ---------------------------------------------------------------- 상태 아이콘 정의 (모드 색 c를 받아 SVG 본문을 돌려줌)
WIFI_ARCS = ["M2 9a15 15 0 0 1 20 0", "M5 12.5a10 10 0 0 1 14 0", "M8.5 16a5 5 0 0 1 7 0"]
WIFI_DOT = "M12 19.5h.01"


def wifi(level, c, slash=False, acquiring=False):
    """level 0~3: 켜진 호 개수(바깥부터 꺼짐)."""
    b = c["iconBase"]
    out = []
    for i, d in enumerate(WIFI_ARCS):  # i=0 바깥
        on = (3 - i) <= level
        out.append(stroke(d, b, 2, 1 if on else DIM))
    out.append(stroke(WIFI_DOT, b, 3))
    if acquiring:
        out = [stroke(d, b, 2, DIM) for d in WIFI_ARCS] + [stroke("M8 19.5h.01M12 19.5h.01M16 19.5h.01", c["accentDeco"], 3)]
    if slash:
        out.append(stroke(SLASH, c["bar"], 4.5) + stroke(SLASH, b, 2))
    return "".join(out)


WIRED = "M5 19h14M8 19v-5h8v5M12 14V9M8.5 5h7v4h-7z"


def battery(level, c, charging=False, missing=False):
    """level 0~100. 몸체 가로형, 채움은 비율 그대로. 20% 이하 warning, 10% 이하 danger."""
    b = c["iconBase"]
    col = c["danger"] if level <= 10 else (c["warning"] if level <= 20 else b)
    out = [stroke("M2.5 7.5h16v9h-16z", b, 1.8), stroke("M21 10.5v3", b, 2)]
    if missing:
        out.append(stroke("M8.5 10a2 2 0 1 1 2.2 2c-.4.2-.7.5-.7 1v.4M10.5 15h.01", b, 1.6))
        return "".join(out)
    w = 12 * max(level, 4 if level > 0 else 0) / 100
    if w:
        out.append(f'<rect x="4.5" y="9.5" width="{f(w)}" height="5" rx="1" fill="{col}"/>')
    if charging:
        bolt = "M12.5 5L8 12.6h3.4L10.6 19l4.6-7.6h-3.4z"
        out.append(f'<path d="{bolt}" fill="{c["accentDeco"]}" stroke="{c["bar"]}" stroke-width="1.6" stroke-linejoin="round" paint-order="stroke"/>')
    return "".join(out)


SPEAKER = "M10.5 5.5L6 9H3v6h3l4.5 3.5z"
WAVES = ["M14.5 9.5a3.5 3.5 0 0 1 0 5", "M17 7a7 7 0 0 1 0 10", "M19.5 4.5a10.5 10.5 0 0 1 0 15"]


def volume(level, c, muted=False):
    b = c["iconBase"]
    out = [stroke(SPEAKER, b, 1.8)]
    if muted:
        out.append(stroke("M15 9.5l5 5M20 9.5l-5 5", b, 2))
        return "".join(out)
    for i, d in enumerate(WAVES):
        out.append(stroke(d, b, 1.8, 1 if i < level else DIM))
    return "".join(out)


MIC = "M9.5 4a2.5 2.5 0 0 1 5 0v7a2.5 2.5 0 0 1-5 0zM6 11a6 6 0 0 0 12 0M12 17v3.5M9 20.5h6"


def mic(level, c, muted=False):
    b = c["iconBase"]
    out = [stroke("M9.5 5.5a2.5 2.5 0 0 1 5 0v6a2.5 2.5 0 0 1-5 0z", b, 1.8), stroke("M6 11.5a6 6 0 0 0 12 0M12 17.5v3M9 20.5h6", b, 1.8)]
    if muted:
        out.append(stroke(SLASH, c["bar"], 4.5) + stroke(SLASH, b, 2))
    elif level is not None:
        h = [2, 4, 6][level]
        out.append(f'<rect x="10.5" y="{f(13 - h)}" width="3" height="{h}" rx="1" fill="{c["accentDeco"]}"/>')
    return "".join(out)


BT = "M7 7.5l10 9-5 4.5V3l5 4.5-10 9"


def bluetooth(c, state="active"):
    b = c["iconBase"]
    if state == "disabled":
        return stroke(BT, b, 1.8, DIM) + stroke(SLASH, c["bar"], 4.5) + stroke(SLASH, b, 2)
    out = [stroke(BT, b, 1.8)]
    if state == "connected":
        out.append(stroke("M3.5 12h.01M20.5 12h.01", c["accentDeco"], 3))
    return "".join(out)


BELL = "M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"


def bell(c, state="normal"):
    b = c["iconBase"]
    out = [stroke(BELL, b, 1.8)]
    if state == "disabled":
        out.append(stroke(SLASH, c["bar"], 4.5) + stroke(SLASH, b, 2))
    if state == "unread":
        out.append(f'<circle cx="18" cy="6" r="3.2" fill="{c["accentDeco"]}" stroke="{c["bar"]}" stroke-width="1.5"/>')
    return "".join(out)


def glyph(name, c, accent=None):
    return stroke(ICONS[name], c["iconBase"], 1.8) + ("" if not accent else "")


def text_badge(ch, c, filled=False):
    """입력기 표시 '한' / 'A' — 둥근 사각 + 글자 윤곽선(Pretendard 600)."""
    try:
        import outline
        if not outline.available("Pretendard-600.ttf"):
            raise ImportError
        d, w = outline.text_path("Pretendard-600.ttf", ch, 13 if ch != "A" else 13.5)
        g = f'<path d="{d}" transform="translate({f(12 - w / 2)} 16.6)" fill="{c["bar"] if filled else c["iconBase"]}"/>'
    except ImportError:
        g = f'<text x="12" y="16.5" text-anchor="middle" font-family="{kit.FONT_UI}" font-size="13" font-weight="600" fill="{c["iconBase"]}">{ch}</text>'
    box = (f'<rect x="2.5" y="3.5" width="19" height="17" rx="4.5" fill="{c["iconBase"]}"/>' if filled
           else f'<rect x="2.75" y="3.75" width="18.5" height="16.5" rx="4.5" fill="none" stroke="{c["iconBase"]}" stroke-width="1.5"/>')
    return box + g


def status_set(c):
    """(이름들, 본문, 설명) 목록."""
    S = []
    add = lambda names, body, note: S.append((names, body, note))
    # 네트워크
    add(["network-wireless-signal-excellent", "network-wireless-100", "nm-signal-100", "network-wireless-connected-100", "network-wireless"], wifi(3, c), "Wi-Fi 아주 좋음")
    add(["network-wireless-signal-good", "network-wireless-75", "nm-signal-75", "network-wireless-connected-75"], wifi(2, c), "좋음")
    add(["network-wireless-signal-ok", "network-wireless-50", "nm-signal-50", "network-wireless-connected-50"], wifi(1, c), "보통")
    add(["network-wireless-signal-weak", "network-wireless-25", "nm-signal-25", "network-wireless-connected-25"], wifi(0, c), "약함")
    add(["network-wireless-signal-none", "network-wireless-0", "nm-signal-00", "network-wireless-connected-00"], wifi(-1, c), "신호 없음")
    add(["network-wireless-disconnected", "network-wireless-offline", "nm-no-connection"], wifi(-1, c, slash=True), "연결 안 됨")
    add(["network-wireless-acquiring", "nm-stage01-connecting01"], wifi(0, c, acquiring=True), "연결 중")
    add(["network-wired", "network-wired-activated", "nm-device-wired", "network-transmit-receive"], stroke(WIRED, c["iconBase"], 1.8), "유선")
    add(["network-wired-disconnected", "network-wired-offline"], stroke(WIRED, c["iconBase"], 1.8, DIM) + stroke(SLASH, c["bar"], 4.5) + stroke(SLASH, c["iconBase"], 2), "유선 끊김")
    add(["network-wired-acquiring"], stroke(WIRED, c["iconBase"], 1.8, DIM) + stroke("M8 21.5h.01M12 21.5h.01M16 21.5h.01", c["accentDeco"], 2.6), "유선 연결 중")
    add(["network-offline", "network-idle"], stroke("M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM3 12h18M12 3c3 3 3 15 0 18c-3-3-3-15 0-18z", c["iconBase"], 1.6, DIM) + stroke(SLASH, c["bar"], 4.5) + stroke(SLASH, c["iconBase"], 2), "오프라인")
    add(["network-error"], wifi(-1, c) + f'<circle cx="18" cy="17" r="4.5" fill="{c["danger"]}" stroke="{c["bar"]}" stroke-width="1.5"/>' + stroke("M18 15v2.2M18 19.2h.01", c["bar"], 1.6), "네트워크 오류")
    add(["network-vpn", "nm-vpn-active-lock"], stroke("M12 3l7 3v5c0 4.5-3 8-7 10c-4-2-7-5.5-7-10V6z", c["iconBase"], 1.8) + stroke("M9.5 12h5v4h-5zM10.5 12v-1.5a1.5 1.5 0 0 1 3 0V12", c["iconBase"], 1.5), "VPN")
    add(["airplane-mode", "network-flightmode-on"], fill("M21 15.5v-2l-8-5V3.5a1 1 0 0 0-2 0V8.5l-8 5v2l8-2.5V18l-2 1.5V21l3-1 3 1v-1.5L13 18v-5z", c["iconBase"]), "비행기 모드")
    # 소리 · 마이크
    add(["audio-volume-high", "audio-volume-high-danger"], volume(3, c), "소리 큼")
    add(["audio-volume-medium"], volume(2, c), "보통")
    add(["audio-volume-low"], volume(1, c), "작음")
    add(["audio-volume-zero", "audio-volume-off"], volume(0, c), "0")
    add(["audio-volume-muted", "audio-volume-muted-blocking"], volume(0, c, True), "음소거")
    add(["microphone-sensitivity-high", "audio-input-microphone"], mic(2, c), "마이크 큼")
    add(["microphone-sensitivity-medium"], mic(1, c), "보통")
    add(["microphone-sensitivity-low"], mic(0, c), "작음")
    add(["microphone-sensitivity-muted", "audio-input-microphone-muted"], mic(None, c, True), "마이크 끔")
    # 블루투스
    add(["bluetooth-active", "bluetooth", "blueman-active", "blueman-tray", "preferences-system-bluetooth"], bluetooth(c), "켬")
    add(["bluetooth-paired", "bluetooth-connected", "blueman-paired"], bluetooth(c, "connected"), "기기 연결됨")
    add(["bluetooth-disabled", "bluetooth-inactive", "blueman-disabled"], bluetooth(c, "disabled"), "끔")
    # 배터리 — 단계 이름(Breeze/upower) + 의미 이름
    for lv in range(0, 101, 10):
        n = f"{lv:03d}"
        add([f"battery-{n}", f"battery-level-{lv}"], battery(lv, c), f"{lv}%")
        add([f"battery-{n}-charging", f"battery-level-{lv}-charging"], battery(lv, c, True), f"{lv}% 충전 중")
    add(["battery-full", "battery-full-charged", "battery-100-charged", "battery-level-100-charged"], battery(100, c), "가득")
    add(["battery-full-charging"], battery(100, c, True), "가득 · 충전 중")
    add(["battery-good"], battery(70, c), "good")
    add(["battery-good-charging"], battery(70, c, True), "good 충전")
    add(["battery-low"], battery(20, c), "low")
    add(["battery-low-charging"], battery(20, c, True), "low 충전")
    add(["battery-caution", "battery-critical"], battery(10, c), "caution")
    add(["battery-caution-charging", "battery-critical-charging"], battery(10, c, True), "caution 충전")
    add(["battery-empty"], battery(0, c), "empty")
    add(["battery-empty-charging"], battery(0, c, True), "empty 충전")
    add(["battery-missing", "battery-missing-charging"], battery(0, c, missing=True), "배터리 없음")
    add(["ac-adapter", "battery-ac-adapter"], stroke("M9 3v5M15 3v5M6.5 8h11v4a5.5 5.5 0 0 1-11 0zM12 17.5V21", c["iconBase"], 1.8), "AC 전원")
    # 전원 모드 · 밝기
    add(["power-profile-power-saver", "power-saver"], stroke(ICONS["leaf"], c["iconBase"], 1.8), "절전")
    add(["power-profile-balanced"], stroke("M4 16a8 8 0 1 1 16 0M4 19h16", c["iconBase"], 1.8) + stroke("M12 16V9.5", c["accentDeco"], 2), "균형")
    add(["power-profile-performance"], stroke("M4 16a8 8 0 1 1 16 0M4 19h16", c["iconBase"], 1.8) + stroke("M12 16l4.5-4.5", c["accentDeco"], 2), "성능")
    add(["display-brightness", "brightness-display"], stroke(ICONS["sun"], c["iconBase"], 1.8), "밝기")
    # 알림
    add(["notifications", "preferences-desktop-notification", "preferences-desktop-notification-bell", "notification-active"], bell(c), "알림")
    add(["notifications-new", "notification-new", "notification-unread"], bell(c, "unread"), "새 알림")
    add(["notifications-disabled", "notification-disabled", "notifications-dnd"], bell(c, "disabled"), "방해 금지")
    # 업데이트
    add(["software-update-available", "update-low", "update-medium", "system-software-update"], stroke("M20 12a8 8 0 1 1-2.3-5.6M20 4v4h-4", c["iconBase"], 1.8) + stroke("M12 8.5v4l2.5 1.5", c["accentDeco"], 1.8), "업데이트 있음")
    add(["software-update-urgent", "update-high"], stroke("M20 12a8 8 0 1 1-2.3-5.6M20 4v4h-4", c["iconBase"], 1.8) + f'<circle cx="12" cy="12" r="3.5" fill="{c["danger"]}"/>', "보안 업데이트")
    # 입력기
    add(["fcitx-hangul", "fcitx-hangul-hangul", "fcitx5-hangul"], text_badge("한", c, filled=True), "한글 입력")
    add(["input-keyboard", "fcitx-keyboard", "fcitx-keyboard-us", "fcitx_keyboard"], text_badge("A", c), "영문(키보드)")
    add(["fcitx", "fcitx5", "org.fcitx.Fcitx5"], text_badge("A", c), "입력기")
    # 시스템 동작 (런처 · 로그아웃 창)
    add(["system-shutdown", "system-shutdown-panel"], stroke(ICONS["power"], c["iconBase"], 1.8), "전원 끄기")
    add(["system-reboot", "view-refresh"], stroke("M20 12a8 8 0 1 1-2.3-5.6M20 4v4h-4", c["iconBase"], 1.8), "다시 시작")
    add(["system-suspend", "system-suspend-hibernate"], stroke(ICONS["moon"], c["iconBase"], 1.8), "절전 모드")
    add(["system-lock-screen"], stroke(ICONS["lock"], c["iconBase"], 1.8), "잠금")
    add(["system-log-out", "application-exit"], stroke("M14 4h5v16h-5M10 8l-4 4 4 4M6 12h10", c["iconBase"], 1.8), "로그아웃")
    return S


# ---------------------------------------------------------------- 폴더 · 파일 (64 격자 채움 아이콘)
FOLDER_BACK = "#2F6DB8"
FOLDER_FRONT = "#5195E1"
FOLDER_EMBLEM = "#E4F3FD"
PAPER = "#FBFCFE"
PAPER_EDGE = "#B9C8DC"
FOLD = "#DCE5F1"
TYPE = {"blue": "#2F7AD3", "orange": "#E2762C", "aqua": "#11A386", "violet": "#7B5FD9", "slate": "#5B6F8F"}


def folder_svg(emblem=None, open_=False):
    out = [f'<path d="M6 14a4 4 0 0 1 4-4h14l5 5h25a4 4 0 0 1 4 4v29a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4z" fill="{FOLDER_BACK}"/>']
    if open_:
        out.append(f'<path d="M14 24h44a2 2 0 0 1 2 2.4l-4 22.2a4 4 0 0 1-4 3.4H10a4 4 0 0 1-4-4.6l4-20a4 4 0 0 1 4-3.4z" fill="{FOLDER_FRONT}"/>')
    else:
        out.append(f'<rect x="6" y="20" width="52" height="32" rx="4" fill="{FOLDER_FRONT}"/>')
        out.append(f'<rect x="6" y="20" width="52" height="2" fill="#FFFFFF" fill-opacity="0.18"/>')
    if emblem:
        out.append(f'<g transform="translate(22 26) scale(0.8333)" fill="none" stroke="{FOLDER_EMBLEM}" stroke-width="2.2" '
                   f'stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[emblem] if emblem in ICONS else emblem}"/></g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">{"".join(out)}</svg>'


def page_svg(color=None, emblem=None, band=True):
    out = [f'<path d="M14 6h25l13 13v37a2 2 0 0 1-2 2H14a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.5"/>',
           f'<path d="M39 6v11a2 2 0 0 0 2 2h11" fill="{FOLD}" stroke="{PAPER_EDGE}" stroke-width="1.5" stroke-linejoin="round"/>']
    if color and band:
        out.append(f'<rect x="12" y="44" width="28" height="9" rx="0" fill="{TYPE[color]}"/>')
    if emblem:
        col = TYPE[color] if color else TYPE["slate"]
        out.append(f'<g transform="translate(20 20) scale(1)" fill="none" stroke="{col}" stroke-width="2.2" stroke-linecap="round" '
                   f'stroke-linejoin="round"><path d="{ICONS[emblem] if emblem in ICONS else emblem}"/></g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">{"".join(out)}</svg>'


def device_svg(kind):
    if kind == "drive":
        body = (f'<rect x="8" y="34" width="48" height="18" rx="4" fill="{FOLDER_BACK}"/>'
                f'<path d="M14 34l5-22h26l5 22z" fill="{FOLDER_FRONT}"/><circle cx="47" cy="43" r="2.5" fill="{FOLDER_EMBLEM}"/>'
                f'<rect x="14" y="41.5" width="20" height="3" rx="1.5" fill="{FOLDER_EMBLEM}" fill-opacity="0.6"/>')
    elif kind == "usb":
        body = (f'<rect x="22" y="6" width="20" height="16" rx="2" fill="{PAPER_EDGE}"/><rect x="27" y="11" width="4" height="4" fill="{FOLDER_BACK}"/>'
                f'<rect x="33" y="11" width="4" height="4" fill="{FOLDER_BACK}"/><rect x="16" y="20" width="32" height="38" rx="7" fill="{FOLDER_FRONT}"/>'
                f'<circle cx="32" cy="40" r="5" fill="none" stroke="{FOLDER_EMBLEM}" stroke-width="2.4"/>')
    elif kind == "optical":
        body = (f'<circle cx="32" cy="32" r="26" fill="{FOLDER_FRONT}"/><circle cx="32" cy="32" r="8" fill="{PAPER}"/>'
                f'<circle cx="32" cy="32" r="3" fill="{FOLDER_BACK}"/><path d="M32 10a22 22 0 0 1 19 11" stroke="{FOLDER_EMBLEM}" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-opacity="0.7"/>')
    else:  # computer (노트북)
        body = (f'<rect x="12" y="12" width="40" height="28" rx="3" fill="{FOLDER_BACK}"/><rect x="15" y="15" width="34" height="22" rx="1.5" fill="#0C1222"/>'
                f'<path d="M26 22.5a6 6 0 1 0 0.01 0" fill="none"/>'
                + kit.logo(26, 20, 12, "gradient") +
                f'<path d="M6 44h52l-3 6H9z" fill="{FOLDER_FRONT}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">{body}</svg>'


CODE = "M9 9l-4 3 4 3M15 9l4 3-4 3M13 7l-2 10"
TEXT_LINES = "M6 7h12M6 11h12M6 15h8"
PDF = "M6 6h12v4H6zM6 13.5h12M6 17.5h8"
ARCHIVE = "M10 4h4M10 7h4M10 10h4M9 13h6v5H9z"
SHEET = "M5 5h14v14H5zM5 10h14M5 14.5h14M10 5v14"
SLIDE = "M5 6h14v10H5zM12 16v3M9 19h6M8 12l3-3 2 2 3-3"
FONT = "M6 18L11 6h2l5 12M8.2 13.5h7.6"
EXEC = "M5 6h14v12H5zM8 10l3 2-3 2M13 15h3"
DISC = "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 10a2 2 0 1 0 0 4a2 2 0 1 0 0-4z"
UNKNOWN = "M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.7M12 17h.01"

PLACES = [  # (이름들, 엠블럼, 작은 선 아이콘)
    (["folder", "inode-directory", "folder-blue", "folder-documents-symbolic"], None, "folder"),
    (["folder-open", "folder-drag-accept"], "open", "folder"),
    (["folder-documents"], TEXT_LINES, "file"),
    (["folder-download", "folder-downloads"], ICONS["download"], "download"),
    (["folder-music"], ICONS["music"], "music"),
    (["folder-pictures", "folder-images"], "M4 16l5-5 4 4 3-3 4 4M15 8a1.5 1.5 0 1 0 0.01 0", "image"),
    (["folder-videos"], ICONS["video"], "video"),
    (["folder-templates"], "M6 5h12v14H6zM9 9h6M9 13h6", "file"),
    (["folder-publicshare", "folder-public"], ICONS["globe"], "globe"),
    (["folder-remote", "network-workgroup", "folder-network"], ICONS["wifi"], "wifi"),
    (["user-desktop", "folder-desktop"], ICONS["desktop"], "desktop"),
    (["user-home", "folder-home", "go-home"], ICONS["home"], "home"),
]
MIMES = [  # (이름들, 색, 엠블럼, 작은 선 아이콘)
    (["text-x-generic", "text-plain", "text-x-readme", "application-x-zerosize"], "blue", TEXT_LINES, "file"),
    (["text-x-script", "application-x-shellscript", "text-x-python", "text-x-csrc", "text-x-c++src", "text-x-chdr", "application-json", "application-xml", "text-markdown", "text-x-makefile"], "violet", CODE, "terminal"),
    (["text-html", "application-xhtml+xml"], "violet", "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM3 12h18M12 3c3 3 3 15 0 18c-3-3-3-15 0-18z", "globe"),
    (["application-pdf", "application-x-pdf"], "orange", PDF, "file"),
    (["x-office-document", "application-vnd.oasis.opendocument.text", "application-vnd.openxmlformats-officedocument.wordprocessingml.document", "application-msword"], "blue", "M6 6h12M6 10h12M6 14h12M6 18h7", "file"),
    (["x-office-spreadsheet", "text-csv", "text-x-csv", "application-vnd.oasis.opendocument.spreadsheet", "application-vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application-vnd.ms-excel"], "aqua", SHEET, "grid"),
    (["x-office-presentation", "application-vnd.oasis.opendocument.presentation", "application-vnd.openxmlformats-officedocument.presentationml.presentation", "application-vnd.ms-powerpoint"], "orange", SLIDE, "display"),
    (["image-x-generic", "image-png", "image-jpeg", "image-gif", "image-webp", "image-bmp", "image-svg+xml", "image-tiff"], "aqua", "M4 16l5-5 4 4 3-3 4 4M15 8a1.5 1.5 0 1 0 0.01 0M4 5h16v14H4z", "image"),
    (["audio-x-generic", "audio-mpeg", "audio-flac", "audio-x-wav", "audio-ogg", "audio-x-vorbis+ogg"], "violet", ICONS["music"], "music"),
    (["video-x-generic", "video-mp4", "video-x-matroska", "video-webm"], "violet", "M4 6h12v12H4zM16 10l4-2.5v9L16 14", "video"),
    (["package-x-generic", "application-x-archive", "application-zip", "application-x-compressed-tar", "application-x-tar", "application-x-7z-compressed", "application-x-rar", "application-x-xz", "application-gzip", "application-x-bzip"], "slate", ARCHIVE, "package"),
    (["application-x-deb", "application-vnd.debian.binary-package", "application-x-rpm"], "slate", ICONS["package"], "package"),
    (["application-x-executable", "application-x-sharedlib", "application-x-appimage"], "slate", EXEC, "terminal"),
    (["font-x-generic", "font-ttf", "font-otf", "application-x-font-ttf"], "blue", FONT, "file"),
    (["application-x-cd-image", "application-x-iso9660-image", "application-x-raw-disk-image"], "slate", DISC, "drive"),
    (["unknown", "application-octet-stream", "application-x-generic"], None, UNKNOWN, "file"),
]
DEVICES = [(["drive-harddisk", "drive-harddisk-solidstate", "drive-harddisk-system"], "drive", "drive"),
           (["drive-removable-media", "drive-removable-media-usb", "media-flash"], "usb", "usb"),
           (["media-optical", "drive-optical"], "optical", "drive"),
           (["computer", "computer-laptop", "laptop"], "computer", "desktop")]
TRASH = [(["user-trash", "trash-empty"], False), (["user-trash-full", "trash-full"], True)]


def trash_svg(full):
    body = (f'<path d="M14 18h36l-3 36a4 4 0 0 1-4 4H21a4 4 0 0 1-4-4z" fill="{FOLDER_FRONT}"/>'
            f'<rect x="10" y="12" width="44" height="7" rx="3" fill="{FOLDER_BACK}"/><rect x="26" y="7" width="12" height="6" rx="2" fill="{FOLDER_BACK}"/>'
            f'<path d="M26 28v20M32 28v20M38 28v20" stroke="{FOLDER_EMBLEM}" stroke-width="2.4" stroke-linecap="round" stroke-opacity="0.7"/>')
    if full:
        body = (f'<path d="M18 16l6-8 8 5 7-6 7 9z" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.5" stroke-linejoin="round"/>') + body
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">{body}</svg>'


def small(icon_name, c, accent=False):
    return svg24(stroke(ICONS[icon_name], c["iconAccent"] if accent else c["iconBase"], 1.8), 16)


def build():
    for mode in ("light", "dark"):
        theme = f"Kokage-Azure-{mode.title()}"
        base = f"themes/icons/{theme}"
        c = TOK["themes"]["azure"][mode]
        # 상태
        for names, body, _ in status_set(c):
            for n in names:
                write(f"{base}/16x16/status/{n}.svg", svg24(body))
        # 장소
        for names, emblem, sm in PLACES:
            big = folder_svg(None if emblem == "open" else emblem, open_=emblem == "open")
            for n in names:
                write(f"{base}/scalable/places/{n}.svg", big)
                write(f"{base}/16x16/places/{n}.svg", small(sm, c, accent=sm == "folder"))
        for names, full in TRASH:
            for n in names:
                write(f"{base}/scalable/places/{n}.svg", trash_svg(full))
                write(f"{base}/16x16/places/{n}.svg", small("trash", c))
        for names, color, emblem, sm in MIMES:
            big = page_svg(color, emblem)
            for n in names:
                write(f"{base}/scalable/mimetypes/{n}.svg", big)
                write(f"{base}/16x16/mimetypes/{n}.svg", small(sm, c))
        for names, kind, sm in DEVICES:
            for n in names:
                write(f"{base}/scalable/devices/{n}.svg", device_svg(kind))
                write(f"{base}/16x16/devices/{n}.svg", small(sm, c))
        # index.theme — 기존 apps 디렉터리 + 새 디렉터리
        inherit = "breeze" if mode == "light" else "breeze-dark"
        dirs = ["24x24/apps", "scalable/apps", "16x16/status", "16x16/places", "16x16/mimetypes", "16x16/devices",
                "scalable/places", "scalable/mimetypes", "scalable/devices"]
        sec = {"24x24/apps": ("24", "16", "31", "Applications"), "scalable/apps": ("96", "32", "512", "Applications"),
               "16x16/status": ("16", "16", "48", "Status"), "16x16/places": ("16", "16", "31", "Places"),
               "16x16/mimetypes": ("16", "16", "31", "MimeTypes"), "16x16/devices": ("16", "16", "31", "Devices"),
               "scalable/places": ("64", "32", "512", "Places"), "scalable/mimetypes": ("64", "32", "512", "MimeTypes"),
               "scalable/devices": ("64", "32", "512", "Devices")}
        lines = ["[Icon Theme]", f"Name={theme}", f"Comment=Kokage Azure {mode.title()} icons — apps, status (tray), places, mimetypes, devices",
                 f"Inherits={inherit},hicolor", "Directories=" + ",".join(dirs), ""]
        for d in dirs:
            s, mn, mx, ctx = sec[d]
            lines += [f"[{d}]", f"Size={s}", f"MinSize={mn}", f"MaxSize={mx}", f"Context={ctx}", "Type=Scalable", ""]
        write(f"{base}/index.theme", "\n".join(lines))
        build_sheets(mode, c)


def build_sheets(mode, c):
    k = Kit(mode)
    cc = k.c
    W = 1440
    # 상태 시트
    S = status_set(c)
    out = [text(64, 40, "트레이 · 상태 아이콘", "pageTitle", cc["text"], size=28, weight=700),
           text(64, 80, "16px 기준(24 격자 · 선 1.8~2), 위쪽 띠 색 바탕. 흐린 부분은 32% 불투명도 — 단계는 모양으로도 구분", "body", cc["textSub"])]
    y = 128
    cols = 8
    cw = (W - 128) / cols
    for i, (names, body, note) in enumerate(S):
        x = 64 + (i % cols) * cw
        yy = y + (i // cols) * 112
        out.append(rect(x, yy, cw - 16, 96, cc["bar"], cc["border"], 10))
        out.append(f'<g transform="translate({f(x + 14)} {yy + 14}) scale(1)">{svg24(body, 16)}</g>')
        out.append(f'<g transform="translate({f(x + 44)} {yy + 10}) scale(1)">{svg24(body, 24)}</g>')
        out.append(f'<g transform="translate({f(x + 80)} {yy + 6}) scale(1)">{svg24(body, 32)}</g>')
        out.append(text(x + 12, yy + 48, note, "small", cc["text"], weight=500))
        out.append(text(x + 12, yy + 68, names[0], "caption", cc["textSub"], size=10))
    h = y + ((len(S) + cols - 1) // cols) * 112 + 40
    write(f"design/icons/sheets/status-{mode}.svg", svg_doc(W, h, "".join(out), cc["window"], f"status icons {mode}"))
    # 파일 시트
    out = [text(64, 40, "폴더 · 파일 형식 · 장치 아이콘", "pageTitle", cc["text"], size=28, weight=700),
           text(64, 80, "32px 이상은 채움 아이콘(종류는 엠블럼 + 색 띠), 16px 목록 · 사이드바는 선 아이콘. 두 모드 같은 그림", "body", cc["textSub"])]
    items = [(n[0], folder_svg(None if e == "open" else e, e == "open"), sm) for n, e, sm in PLACES]
    items += [(n[0], trash_svg(fl), "trash") for n, fl in TRASH]
    items += [(n[0], page_svg(col, e), sm) for n, col, e, sm in MIMES]
    items += [(n[0], device_svg(kd), sm) for n, kd, sm in DEVICES]
    y = 128
    cols = 8
    for i, (name, big, sm) in enumerate(items):
        x = 64 + (i % cols) * cw
        yy = y + (i // cols) * 150
        out.append(rect(x, yy, cw - 16, 134, cc["surface"], cc["border"], 12))
        out.append(f'<g transform="translate({f(x + 14)} {yy + 14})">{big.replace("width=\"64\" height=\"64\"", "width=\"64\" height=\"64\"")}</g>')
        out.append(f'<g transform="translate({f(x + 92)} {yy + 14})">{big.replace("width=\"64\" height=\"64\"", "width=\"32\" height=\"32\"")}</g>')
        out.append(f'<g transform="translate({f(x + 92)} {yy + 56})">{small(sm, cc, sm == "folder")}</g>')
        out.append(text(x + 14, yy + 92, name, "caption", cc["textSub"], size=10))
    h = y + ((len(items) + cols - 1) // cols) * 150 + 40
    write(f"design/icons/sheets/files-{mode}.svg", svg_doc(W, h, "".join(out), cc["window"], f"file icons {mode}"))


if __name__ == "__main__":
    build()
    print(len(WRITTEN), "files")
