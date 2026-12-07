#!/usr/bin/env python3
"""Control Center 나머지 페이지 · 세션 끝내기 · 화면 캡처 · 도크 겹침 검토 (디자인 v4).

  design/screens/control-center/<페이지>-<모드>.svg
  design/screens/control-center/states-<모드>.svg     지원 안 됨 · 권한 · 실패 · 복구 상태 모음
  design/system/leave-<모드>.svg                      로그아웃 · 재시작 · 종료 · 절전 선택
  design/screens/screenshot-<모드>.svg, screenshot-area-<모드>.svg
  design/review/dock-overlap-light-2x.svg             PR #10 Light 2× 도크 겹침 재구성과 제안

build_ui.py의 desktop · app_shell · SETTINGS_NAV와 kit.py 컴포넌트만 쓴다.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kit  # noqa: E402
import build_ui as U  # noqa: E402
from kit import Kit, TOK, text, rect, line, icon, logo, tw, svg_doc, f  # noqa: E402

ROOT = kit.ROOT
WRITTEN = []
SW, SH = U.SW, U.SH


def write(rel, s):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if s.endswith("\n") else s + "\n", encoding="utf-8", newline="\n")
    WRITTEN.append(rel)


def page(k, sel, title, sub, content, actions=None, tabs=None):
    return U.desktop(k, U.app_shell(k, "설정", "gear", U.SETTINGS_NAV, sel, (title, sub, actions), content, tabs=tabs), "설정")


# 설정 줄 오른쪽 컨트롤 — setting_row(control=...)에 넘기는 함수들
def SW_(k, on, st="default"):
    return lambda rx, cy: k.switch(rx - 36, cy - 10, on, st)


def DD(k, w, val, st="default"):
    return lambda rx, cy: k.dropdown(rx - w, cy - 16, w, val, st)


def BT(k, lab, var="secondary", st="default", ic=None):
    def fn(rx, cy):
        _, bw, _ = k.button(0, 0, lab, var, st, ic=ic)
        return k.button(rx - bw, cy - 16, lab, var, st, ic=ic)
    return fn


def TAG(k, lab, kind="neutral"):
    return lambda rx, cy: k.tag(rx, cy - 10, lab, kind, align="end")


def SL(k, w, v, val_text):
    def fn(rx, cy):
        s, _, _ = k.slider(rx - w - 56, cy - 14, w, v)
        return s + text(rx, cy - 10, val_text, "small", k.c["text"], anchor="end", weight=500), w, 28
    return fn


def rows(k, x, y, w, items):
    """items: (제목, 보조, 컨트롤) 목록 → 설정 줄 묶음. 마지막 줄은 구분선 없음."""
    o, cy = [], y
    for i, (t, s, ctl) in enumerate(items):
        svg, _, h = k.setting_row(x, cy, w, t, s, ctl, divider=i < len(items) - 1)
        o.append(svg)
        cy += h
    return "".join(o), cy - y


def gate(k, x, y, w, text_="설정을 바꾸려면 관리자 권한이 필요합니다", btn="잠금 해제"):
    """권한 잠금 영역(permissionGate) — 잠긴 동안 아래 컨트롤은 disabled."""
    c = k.c
    o = [rect(x, y, w, 44, c["surfaceSunken"], None, 8), icon("lock", x + 14, y + 14, 16, c["textSub"], 2),
         text(x + 40, y + 12, text_, "body", c["text"])]
    _, bw, _ = k.button(0, 0, btn, "secondary", size="sm", ic="lock")
    o.append(k.button(x + w - bw - 10, y + 8, btn, "secondary", size="sm", ic="lock")[0])
    return "".join(o)


# ======================================================================= 페이지
def p_display(k):
    c = k.c

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        # 화면 배치
        o.append(k.card(x0, y, cw, 196, "화면", "내장 화면 1개 · 외부 화면 없음")[0])
        o.append(rect(x0 + 16, y + 56, 260, 124, c["surfaceSunken"], None, 8))
        o.append(rect(x0 + 76, y + 76, 140, 88, c["selection"], c["accent"], 6, 1.5))
        o.append(text(x0 + 146, y + 100, "1", "title", c["text"], anchor="middle"))
        o.append(text(x0 + 146, y + 126, "내장 15.3″", "small", c["textSub"], anchor="middle"))
        r, _ = rows(k, x0 + 292, y + 52, cw - 308, [("해상도", None, DD(k, 220, "1920 × 1200 (권장)")),
                                                    ("새로 고침 빈도", None, DD(k, 220, "60 Hz")),
                                                    ("방향", None, DD(k, 220, "가로"))])
        o.append(r)
        # 배율
        y2 = y + 212
        o.append(k.card(x0, y2, cw, 176, "화면 배율", "모든 화면에 같은 배율 (X11) · 다시 로그인하면 적용")[0])
        o.append(k.segmented(x0 + 16, y2 + 56, ["100%", "125%", "150%", "175%", "200%"], 2, w_item=86)[0])
        o.append(k.tag(x0 + 16 + 2 + 86 * 2 + 43 - 18, y2 + 94, "권장", "accent")[0])
        o.append(k.properties(x0 + 470, y2 + 56, cw - 486, [("작업 공간", "1280 × 800"), ("글자 크기 기준", "13px → 19.5 기기 px")], key_w=120)[0])
        o.append(k.message(x0 + 16, y2 + 124, cw - 32, "info", "200%에서는 작업 공간이 960 × 600으로 좁아집니다 — 일부 창 아래쪽이 도크에 가까워질 수 있습니다")[0])
        # 밝기
        y3 = y2 + 192
        o.append(k.card(x0, y3, cw, 140, "밝기")[0])
        r, _ = rows(k, x0 + 16, y3 + 36, cw - 32, [("화면 밝기", None, SL(k, 220, 0.64, "64%")),
                                                  ("유휴 시 화면 어둡게", "2분 동안 입력이 없으면 30%로", SW_(k, True))])
        o.append(r)
        return "".join(o)
    return page(k, "디스플레이", "디스플레이 · 배율", "해상도 · 배율 · 밝기", content,
                lambda rx, ty: k.button(rx - k.button(0, 0, "화면 배치 도구", "secondary", ic="external")[1], ty, "화면 배치 도구", "secondary", ic="external")[0])


def p_network(k):
    c = k.c

    def sig(n):
        import build_icons as bi
        st = {nm: b for ns, b, _ in bi.status_set(TOK["themes"]["azure"][k.mode]) for nm in ns}
        return lambda rx, cy: f'<g transform="translate({rx - 20} {cy - 10})">{bi.svg24(st[n], 20)}</g>'

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 340)[0])
        r, _ = rows(k, x0 + 16, y + 4, cw - 32, [("Wi-Fi", "kokage-5G에 연결됨 · 192.168.0.12", SW_(k, True))])
        o.append(r)
        nets = [("wifi", "kokage-5G", "연결됨 · 보안 WPA2", BT(k, "세부 정보", "subtle"), None),
                ("wifi", "Home-2.4G", "보안 WPA2 · 저장됨", sig("network-wireless-signal-good"), None),
                ("wifi", "Cafe_Guest", "개방 네트워크 — 암호 없음", sig("network-wireless-signal-ok"), None),
                ("wifi", "iptime", "보안 WPA3", sig("network-wireless-signal-weak"), None)]
        o.append(k.list_rows(x0 + 8, y + 64, cw - 16, nets, selected=0, hover=2)[0])
        o.append(k.button(x0 + 16, y + 292, "숨겨진 네트워크 연결", "subtle", ic="plus")[0])
        y2 = y + 356
        o.append(k.card(x0, y2, cw, 244)[0])
        r, _ = rows(k, x0 + 16, y2 + 4, cw - 32, [("Bluetooth", "이 컴퓨터 이름: kokage-laptop", SW_(k, True))])
        o.append(r)
        devs = [("sound", "WH-1000XM5", "헤드폰 · 연결됨 · 배터리 70%", BT(k, "연결 끊기", "subtle"), None),
                ("keyboard", "MX Keys Mini", "키보드 · 페어링됨", BT(k, "연결", "subtle"), None)]
        o.append(k.list_rows(x0 + 8, y2 + 64, cw - 16, devs)[0])
        o.append(k.button(x0 + 16, y2 + 196, "기기 추가", "secondary", ic="plus")[0])
        return "".join(o)
    return page(k, "네트워크", "네트워크 · Bluetooth", "Wi-Fi · 유선 · VPN · Bluetooth", content,
                lambda rx, ty: k.button(rx - k.button(0, 0, "연결 편집기", "secondary", ic="external")[1], ty, "연결 편집기", "secondary", ic="external")[0])


def p_sound(k):
    c = k.c

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 300, "출력")[0])
        cards = [("sound", "내장 스피커", "기본", "selected"), ("display", "HDMI 출력", "연결 안 됨", "default"), ("bluetooth", "WH-1000XM5", "Bluetooth", "default")]
        bw_ = (cw - 32 - 24) / 3
        for i, (ic, t, s, st) in enumerate(cards):
            bx = x0 + 16 + i * (bw_ + 12)
            dis = s == "연결 안 됨"
            b = (k.radio(bx + 14, y + 66, "", st == "selected", "disabled" if dis else "default")[0] + icon(ic, bx + 42, y + 66, 18, c["disabled"] if dis else c["iconBase"]) +
                 text(bx + 68, y + 64, t, "bodyStrong", c["disabled"] if dis else c["text"]) + text(bx + 68, y + 84, s, "small", c["textSub"]))
            o.append(k.card(bx, y + 50, bw_, 64, state=st, body=b, check=False)[0])
        r, _ = rows(k, x0 + 16, y + 128, cw - 32, [("음량", None, SL(k, 300, 0.6, "60%")), ("음소거", None, SW_(k, False)),
                                                   ("소리 테스트", "왼쪽 · 오른쪽 스피커를 차례로 재생", BT(k, "재생", "secondary", ic="sound"))])
        o.append(r)
        y2 = y + 316
        o.append(k.card(x0, y2, cw, 204, "입력")[0])
        r, _ = rows(k, x0 + 16, y2 + 36, cw - 32, [("마이크", None, DD(k, 260, "내장 마이크 (디지털)")), ("입력 음량", None, SL(k, 300, 0.72, "72%"))])
        o.append(r)
        o.append(text(x0 + 16, y2 + 152, "입력 레벨", "body", c["text"]))
        o.append(k.progress(x0 + cw - 16 - 356, y2 + 160, 356, 0.38, thin=True)[0])
        o.append(text(x0 + 16, y2 + 172, "말하면 막대가 움직입니다 · 녹음하지 않음", "small", c["textSub"]))
        return "".join(o)
    return page(k, "소리", "소리", "출력 · 입력 장치 · 음량", content,
                lambda rx, ty: k.button(rx - k.button(0, 0, "고급 믹서", "secondary", ic="external")[1], ty, "고급 믹서", "secondary", ic="external")[0])


def p_input(k):
    c = k.c

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 252, "키보드")[0])
        r, _ = rows(k, x0 + 16, y + 36, cw - 32, [("키보드 배열", "한국어 (101/104 호환)", DD(k, 220, "한국어")),
                                                  ("한/영 전환", "Fcitx5 입력기 전환 키", DD(k, 220, "오른쪽 Alt (한/영)")),
                                                  ("반복 입력 지연", None, SL(k, 220, 0.4, "400ms")),
                                                  ("입력기 고급 설정", "후보 창 · 한자 키 · 단축키", BT(k, "Fcitx5 설정", "subtle", ic="external"))])
        o.append(r)
        y2 = y + 268
        o.append(k.card(x0, y2, (cw - 16) / 2, 186, "마우스")[0])
        r, _ = rows(k, x0 + 16, y2 + 36, (cw - 16) / 2 - 32, [("포인터 속도", None, SL(k, 120, 0.5, "보통")), ("자연스러운 스크롤", None, SW_(k, False)),
                                                              ("왼손잡이", None, SW_(k, False))])
        o.append(r)
        tx = x0 + (cw - 16) / 2 + 16
        tw_ = (cw - 16) / 2
        o.append(k.card(tx, y2, tw_, 186, "터치패드")[0])
        r, _ = rows(k, tx + 16, y2 + 36, tw_ - 32, [("탭하여 클릭", None, SW_(k, True)), ("두 손가락 스크롤", None, SW_(k, True)),
                                                    ("입력 중 끄기", None, SW_(k, True))])
        o.append(r)
        return "".join(o)
    return page(k, "입력 장치", "키보드 · 마우스 · 터치패드", "배열 · 입력기 · 포인터", content)


def p_accounts(k):
    c = k.c

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 132)[0])
        o.append(f'<circle cx="{x0 + 60}" cy="{y + 66}" r="40" fill="#1C2747"/>' + logo(x0 + 36, y + 42, 48, "gradient"))
        o.append(text(x0 + 120, y + 30, "정세진", "title", c["text"]))
        o.append(text(x0 + 120, y + 56, "sejin · 관리자 · 이 계정으로 로그인 중", "small", c["textSub"]))
        o.append(k.tag(x0 + 120, y + 84, "관리자", "accent")[0])
        o.append(k.button(x0 + cw - 16 - 108, y + 30, "사진 바꾸기", "secondary", w=108)[0])
        o.append(k.button(x0 + cw - 16 - 108, y + 70, "암호 바꾸기", "secondary", w=108)[0])
        y2 = y + 148
        o.append(k.card(x0, y2, cw, 162, "로그인")[0])
        o.append(gate(k, x0 + 16, y2 + 44, cw - 32))
        r, _ = rows(k, x0 + 16, y2 + 96, cw - 32, [("자동 로그인", "켜면 암호 없이 바탕화면이 열립니다 — 잠금은 유지", lambda rx, cy: k.switch(rx - 36, cy - 10, False, "disabled"))])
        o.append(r)
        y3 = y2 + 178
        o.append(k.card(x0, y3, cw, 196, "다른 사용자")[0])
        users = [("person", "가족", "일반 사용자 · 마지막 로그인 12월 3일", BT(k, "관리", "subtle", "disabled"), None),
                 ("person", "손님", "일반 사용자 · 로그인한 적 없음", BT(k, "관리", "subtle", "disabled"), None)]
        o.append(k.list_rows(x0 + 8, y3 + 44, cw - 16, users)[0])
        o.append(k.button(x0 + 16, y3 + 152, "사용자 추가", "secondary", "disabled", ic="plus")[0])
        return "".join(o)
    return page(k, "계정", "사용자 계정", "로그인 · 사용자 · 암호", content)


def p_power_sleep(k):
    c = k.c

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 236, "절전")[0])
        o.append(text(x0 + cw - 16 - 160 - 16 - 160, y + 18, "배터리", "small", c["textSub"], weight=600))
        o.append(text(x0 + cw - 16 - 160, y + 18, "AC 전원", "small", c["textSub"], weight=600))

        def two(a, b):
            return lambda rx, cy: (k.dropdown(rx - 336, cy - 16, 160, a)[0] + k.dropdown(rx - 160, cy - 16, 160, b)[0], 336, 32)
        r, _ = rows(k, x0 + 16, y + 40, cw - 32, [("화면 끄기", None, two("5분", "15분")), ("절전 모드", None, two("15분", "사용 안 함")),
                                                  ("덮개를 닫으면", None, two("절전", "절전")), ("전원 단추", None, two("선택 창 표시", "선택 창 표시"))])
        o.append(r)
        y2 = y + 252
        o.append(k.card(x0, y2, cw, 154, "잠금")[0])
        r, _ = rows(k, x0 + 16, y2 + 36, cw - 32, [("자동 잠금", "화면이 꺼질 때 잠금", SW_(k, True)),
                                                   ("절전에서 깨어날 때 암호", None, SW_(k, True, "disabled"))])
        o.append(r)
        o.append(text(x0 + 16, y2 + 130, "보안을 위해 끌 수 없습니다 — 자동 잠금이 켜져 있으면 함께 적용", "small", c["textSub"]))
        y3 = y2 + 170
        o.append(k.card(x0, y3, cw, 96, "최대 절전")[0])
        o.append(k.state_inline(x0 + 16, y3 + 36, cw - 32, 56, "unsupported", "최대 절전을 쓸 수 없습니다", "디스크 스왑이 없고 zram만 사용 중입니다 · 화면에서 메뉴를 숨깁니다")[0])
        return "".join(o)
    return page(k, "배터리 · 전원", "배터리 · 전원", "Lenovo IdeaPad Slim 3 · 내장 배터리 1개", content, tabs=(["배터리", "절전 · 잠금"], 1))


def p_updates(k):
    c = k.c

    def content(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 128)[0])
        o.append(k.state_inline(x0 + 16, y + 16, cw - 32, 56, "empty", "업데이트 3개 — 보안 1개", "마지막 확인 10분 전 · 총 182 MB · 커널 포함(다시 시작 필요)").replace(
            icon("folder", x0 + 26, y + 32, 24, c["iconBase"], 1.8), icon("refresh", x0 + 26, y + 32, 24, c["iconAccent"], 1.8)) if False else "")
        o.append(rect(x0 + 16, y + 22, 44, 44, c["selection"], None, 22) + icon("refresh", x0 + 26, y + 32, 24, c["accent"], 1.8))
        o.append(text(x0 + 76, y + 20, "업데이트 3개 — 보안 1개", "bodyStrong", c["text"]))
        o.append(text(x0 + 76, y + 42, "마지막 확인 10분 전 · 총 182 MB · 커널 포함(다시 시작 필요)", "small", c["textSub"]))
        o.append(k.button(x0 + cw - 16 - 150, y + 26, "소프트웨어 열기", "primary", ic="package", w=150)[0])
        o.append(k.properties(x0 + 76, y + 76, cw - 92, [("저장소", ("Debian 13 trixie · trixie-security", "서명 확인", "success"))], key_w=80)[0])
        y2 = y + 144
        o.append(k.card(x0, y2, cw, 180, "업데이트 설정")[0])
        r, _ = rows(k, x0 + 16, y2 + 36, cw - 32, [("자동으로 확인", "하루 한 번, AC 전원과 Wi-Fi에서만", SW_(k, True)),
                                                   ("보안 업데이트", None, DD(k, 220, "알림만 (권장)")),
                                                   ("업데이트 후 다시 시작", None, DD(k, 220, "직접 고르기"))])
        o.append(r)
        y3 = y2 + 196
        o.append(k.card(x0, y3, cw, 196, "복구")[0])
        o.append(k.properties(x0 + 16, y3 + 44, cw - 32, [("마지막 업데이트", ("오늘 09:12 · 정상 완료", "정상", "success")),
                                                          ("복구 모드", "부팅 메뉴 › Advanced options › recovery mode"),
                                                          ("설정 복원", "시스템 모드 변경 전 설정 1개 보관 중")], key_w=140)[0])
        o.append(k.button(x0 + 16, y3 + 144, "복구 안내 보기", "secondary")[0] + k.button(x0 + 16 + 132, y3 + 144, "중단된 작업 확인", "subtle")[0])
        return "".join(o)
    return page(k, "업데이트", "업데이트 · 소프트웨어", "Debian 13 공식 저장소", content)


def p_system(k, tab=0):
    c = k.c

    def info(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.card(x0, y, cw, 112)[0])
        o.append(rect(x0 + 16, y + 20, 72, 72, "#1C2747", None, 20) + logo(x0 + 28, y + 32, 48, "gradient"))
        o.append(text(x0 + 104, y + 22, "Kokage OS", "title", c["text"]))
        o.append(text(x0 + 104, y + 48, "Preview · Debian 13 (trixie) 기반 · LXQt 2.1 + KWin 6.3 (X11)", "small", c["textSub"]))
        o.append(text(x0 + 104, y + 68, "Lenovo IdeaPad Slim 3 15AHP10", "small", c["textSub"]))
        o.append(k.button(x0 + cw - 16 - 120, y + 40, "정보 복사", "secondary", ic="copy", w=120)[0])
        t4 = (cw - 48) / 4
        st = [("배터리", "78", "%", "방전 중 · 6.1 W"), ("저장 공간", "219", "GB 남음", "475 GB 중"), ("메모리", "15.2", "GB", "사용 5.4 GB"), ("업데이트", "3", "개", "보안 1개")]
        for i, (a, b, u, s) in enumerate(st):
            o.append(k.stat(x0 + i * (t4 + 16), y + 128, t4, a, b, u, s, "warning" if a == "업데이트" else None)[0])
        y3 = y + 248
        o.append(k.card(x0, y3, cw, 246, "하드웨어")[0])
        o.append(k.properties(x0 + 16, y3 + 44, cw - 32, [("프로세서", "AMD Ryzen 5 8640HS · 6코어 12스레드"), ("그래픽", "AMD Radeon 760M (amdgpu)"),
                                                          ("메모리", "16 GB LPDDR5X (사용 가능 15.2 GB)"), ("화면", "15.3″ OLED 1920 × 1200 · 150%"),
                                                          ("저장장치", "NVMe 512 GB"), ("커널", "6.12.118-amd64")], key_w=120)[0])
        return "".join(o)

    def diag(x, y, w, h):
        o, x0, cw = [], x + 24, min(w - 48, 880)
        o.append(k.message(x0, y, cw, "warning", "확인이 필요한 항목 1개 · 지원 안 됨 3개", "정상 6개 · 마지막 검사 1분 전 · 검사는 읽기 전용입니다", "다시 검사")[0])
        cols = [("항목", 200, "l"), ("상태", 110, "l"), ("내용", None, "l")]
        rws = [["CPU 주파수 조절", ("tag", "정상", "success"), "amd-pstate-epp · EPP 지원"],
               ["그래픽 가속", ("tag", "정상", "success"), "amdgpu · VA-API 지원"],
               ["Wi-Fi", ("tag", "정상", "success"), "mt7922 · 펌웨어 로드됨"],
               ["절전(S3/s2idle)", ("tag", "확인 필요", "warning"), "s2idle만 지원 — 실기기 전력 미측정"],
               ["배터리 정보", ("tag", "정상", "success"), "upower · 충방전 횟수 제공 안 됨"],
               ["충전 한도", ("tag", "지원 안 됨", "neutral"), "conservation mode 없음"],
               ["지문 인식", ("tag", "지원 안 됨", "neutral"), "장치 없음"],
               ["펌웨어 업데이트", ("tag", "지원 안 됨", "neutral"), "fwupd 미설치"],
               ["소리 · 마이크", ("tag", "정상", "success"), "PipeWire · 출력 3 · 입력 1"]]
        o.append(k.card(x0, y + 80, cw, 32 + len(rws) * 36 + 16)[0])
        o.append(k.table(x0 + 8, y + 88, cw - 16, cols, rws, selected=(3,), focus_view=False)[0])
        o.append(k.button(x0, y + 80 + 32 + len(rws) * 36 + 32, "상세 진단 보고서", "secondary", ic="terminal")[0])
        o.append(k.button(x0 + 160, y + 80 + 32 + len(rws) * 36 + 32, "보고서 복사", "subtle", ic="copy")[0])
        return "".join(o)
    return page(k, "시스템 정보", "시스템 정보 · 진단", None, info if tab == 0 else diag,
                lambda rx, ty: k.icon_button(rx - 32, ty, "refresh")[0], tabs=(["정보", "진단"], tab))


# ======================================================================= 상태 모음 (지원 안 됨 · 권한 · 실패 · 복구)
def states_sheet(k):
    c = k.c
    W = 1440
    o = [rect(0, 0, W, 1220, c["window"]), text(64, 40, "Control Center 상태 — 지원 안 됨 · 권한 · 실패 · 복구", "pageTitle", c["text"], size=28, weight=700),
         text(64, 80, "모든 페이지가 같은 네 가지 상태 패턴을 쓴다. 꺼진 컨트롤로 위장하지 않고, 이유와 다음 행동을 같은 자리에서 보여 준다.", "body", c["textSub"])]
    cw = 640
    col = [64, 736]

    def panel(x, y, h, title, cap):
        o.append(text(x, y, title, "subtitle", c["text"]))
        o.append(k.card(x, y + 28, cw, h)[0])
        o.append(text(x, y + 28 + h + 8, cap, "caption", c["textSub"]))
        return y + 28
    # 1 지원 안 됨 — 장치 없음
    y = panel(col[0], 128, 120, "① 지원 안 됨 — 장치가 없음", "터치패드 없는 기기: 카드는 남기고 상태만 바꿈. 장치가 연결되면 자동으로 다시 읽음")
    o.append(text(col[0] + 16, y + 14, "터치패드", "subtitle", c["text"]))
    o.append(k.state_inline(col[0] + 16, y + 48, cw - 32, 60, "unsupported", "터치패드를 찾지 못했습니다", "외장 마우스만 연결되어 있습니다 · 드라이버 문제라면 진단에서 확인")[0])
    # 2 하드웨어 스위치
    y = panel(col[1], 128, 120, "② 지원 안 됨 — 하드웨어가 막음", "rfkill hard block: 소프트웨어로 켤 수 없으니 스위치를 숨기고 방법을 안내")
    o.append(text(col[1] + 16, y + 14, "Wi-Fi", "subtitle", c["text"]))
    o.append(k.state_inline(col[1] + 16, y + 48, cw - 32, 60, "unsupported", "무선 스위치로 꺼져 있습니다", "기기의 무선 키(Fn + F8 등)를 눌러 켜세요 · 켜지면 바로 목록을 보여 줍니다")[0])
    # 3 권한 — 잠긴 영역
    y = panel(col[0], 330, 156, "③ 권한 필요 — 잠긴 설정", "시스템 전체 설정은 잠긴 상태로 보여 주고, [잠금 해제] → polkit 인증 후에만 활성")
    o.append(gate(k, col[0] + 16, y + 16, cw - 32))
    r, _ = rows(k, col[0] + 16, y + 68, cw - 32, [("자동 로그인", None, lambda rx, cy: k.switch(rx - 36, cy - 10, False, "disabled")),
                                                  ("사용자 추가", None, BT(k, "추가", "secondary", "disabled"))])
    o.append(r)
    # 4 권한 거부 후
    y = panel(col[1], 330, 156, "④ 권한 거부됨", "인증 창에서 취소/실패: 바꾼 것 없음을 분명히, 다시 요청 가능")
    o.append(k.message(col[1] + 16, y + 16, cw - 32, "danger", "권한이 거부되어 설정을 바꾸지 않았습니다", "인증 창에서 취소했거나 암호가 맞지 않았습니다", "다시 요청")[0])
    r, _ = rows(k, col[1] + 16, y + 92, cw - 32, [("자동 로그인", "원래 값(꺼짐)으로 돌아감", lambda rx, cy: k.switch(rx - 36, cy - 10, False))])
    o.append(r)
    # 5 작업 실패 — 재시도 + 자세히
    y = panel(col[0], 568, 196, "⑤ 작업 실패 — 다시 시도 · 자세히", "실패 원인은 사용자 말로, 원본 오류는 접힌 '자세히'에 (고정폭)")
    o.append(k.message(col[0] + 16, y + 16, cw - 32, "danger", "kokage-5G에 연결하지 못했습니다", "암호가 맞지 않거나 공유기가 응답하지 않습니다", "다시 시도")[0])
    o.append(k.card(col[0] + 16, y + 92, cw - 32, 88, inset=True, body=
                    text(col[0] + 28, y + 100, "자세히 ▾", "small", c["textSub"], weight=600) +
                    text(col[0] + 28, y + 124, "Error: Connection activation failed:", "small", c["text"], mono=True, size=12) +
                    text(col[0] + 28, y + 144, "  Secrets were required, but not provided", "small", c["text"], mono=True, size=12))[0])
    # 6 수집 중 / 취소
    y = panel(col[1], 568, 196, "⑥ 정보 수집 중 — 취소 가능", "300ms 넘게 걸리면 표시. 머리의 새로 고침 단추가 '취소'로 바뀜(현재 '새로 고침 / 수집 취소' 단추 대체)")
    o.append(text(col[1] + 16, y + 14, "하드웨어", "subtitle", c["text"]))
    o.append(k.button(col[1] + cw - 16 - 72, y + 8, "취소", "secondary", "busy", size="sm", w=72)[0])
    o.append(k.skeleton_rows(col[1] + 8, y + 48, cw - 16, 2)[0])
    o.append(k.progress(col[1] + 16, y + 164, cw - 32, None, thin=True)[0])
    # 7 되돌리기 카운트다운 (디스플레이)
    d = k.dialog(col[0], 868, "confirm", "이 화면 설정을 유지할까요?", "15초 안에 고르지 않으면 이전 해상도로 돌아갑니다.",
                 [("되돌리기", "secondary", "focus"), ("유지", "primary", None)], app="설정",
                 extra=lambda x, yy, w: k.progress(x, yy, w, 0.6, "남은 시간", "9초")[0], extra_h=46)
    o.append(text(col[0], 840, "⑦ 복구 — 되돌리기 카운트다운", "subtitle", c["text"]) + d[0] +
             text(col[0], 868 + d[2] + 8, "해상도 · 배율처럼 화면을 못 보게 될 수 있는 변경. 기본 포커스는 '되돌리기'", "caption", c["textSub"]))
    # 8 배터리 없음
    y = panel(col[1], 840, 150, "⑧ 이 기기에 없음 — 배터리 없는 데스크톱", "페이지는 '전원'으로 이름을 바꾸고 배터리 카드 대신 안내 1줄")
    o.append(k.state_inline(col[1] + 16, y + 20, cw - 32, 56, "unsupported", "배터리가 없는 기기입니다", "AC 전원 설정과 절전 · 잠금만 표시합니다")[0])
    r, _ = rows(k, col[1] + 16, y + 88, cw - 32, [("화면 끄기", None, DD(k, 160, "15분"))])
    o.append(r)
    # 9 복원 완료
    y = panel(col[1], 1056, 90, "⑨ 복구 완료 — 이전 설정으로 돌아감", "시스템 모드 · 화면 효과 복원 후 같은 자리에 결과")
    o.append(k.message(col[1] + 16, y + 16, cw - 32, "success", "변경 전 설정으로 돌아갔습니다", "다른 앱에서 바꾼 설정은 덮어쓰지 않았습니다", closable=True)[0])
    return svg_doc(W, 1220, "".join(o), None, "control center states")


# ======================================================================= 세션 끝내기 (lxqt-leave)
LEAVE = [("lock", "잠금", None), ("logout", "로그아웃", None), ("person", "사용자 전환", None),
         ("moon", "절전", None), ("drive", "최대 절전", "지원 안 됨"), ("refresh", "다시 시작", None), ("power", "전원 끄기", None)]


def leave(k, state="default"):
    c = k.c
    o = [U.wallpaper(k, uid="lv"), k.panel(0, 0, SW, active="")[0]]
    w, h = 560, 360 if state == "default" else 420
    x, y = (SW - w) / 2, (SH - h) / 2 + 10
    o.append(rect(x, y, w, h, c["surfaceRaised"], c["border"], 16))
    o.append(text(x + 24, y + 22, "세션 끝내기", "title", c["text"]))
    o.append(text(x + 24, y + 48, "정세진 · 열린 창 4개", "small", c["textSub"]))
    o.append(icon("close", x + w - 36, y + 24, 14, c["textSub"], 2.2))
    cy = y + 84
    if state == "inhibit":
        o.append(k.message(x + 24, cy, w - 48, "warning", "업데이트를 설치하는 중입니다", "끝나기 전에 끄면 시스템이 손상될 수 있습니다 · 약 2분")[0])
        cy += 76
    items = LEAVE
    tw4 = (w - 48 - 24) / 4
    for i, (ic, lab, note) in enumerate(items):
        col_, row = i % 4, i // 4
        bx, by = x + 24 + col_ * (tw4 + 8), cy + row * 104
        dis = note is not None or (state == "inhibit" and ic in ("refresh", "power"))
        sel = (ic == "power" and state == "default")
        bg = c["selection"] if sel else c["surface"]
        o.append(rect(bx, by, tw4, 96, bg, c["accent"] if sel else c["border"], 12, 1.5 if sel else 1))
        if sel:
            o.append(kit.focus_ring(bx, by, tw4, 96, 12, c["focus"]))
        o.append(icon(ic, bx + tw4 / 2 - 12, by + 18, 24, c["disabled"] if dis else (c["danger"] if ic == "power" and False else c["iconBase"]), 1.8))
        o.append(text(bx + tw4 / 2, by + 52, lab, "label", c["disabled"] if dis else c["text"], anchor="middle"))
        if note:
            o.append(k.tag(bx + tw4 / 2 - (tw(note, 11, 600) + 16) / 2, by + 70, note, "neutral")[0])
        elif state == "inhibit" and ic in ("refresh", "power"):
            o.append(k.tag(bx + tw4 / 2 - (tw("업데이트 후", 11, 600) + 16) / 2, by + 70, "업데이트 후", "warning")[0])
    o.append(text(x + 24, y + h - 40, "← → 이동 · Enter 실행 · Esc 취소", "small", c["textSub"]))
    o.append(k.button(x + w - 24 - 72, y + h - 50, "취소", "secondary")[0])
    return svg_doc(SW, SH, "".join(o), None, f"leave {state}")


# ======================================================================= 화면 캡처 (ScreenGrab)
def screenshot(k):
    c = k.c
    o = [U.wallpaper(k, uid="sg"), k.panel(0, 0, SW, active="화면 캡처", apps=("파일", "화면 캡처"))[0]]
    wsvg, (bx, by, bw, bh) = k.window(48, 90, 840, 620, "화면 캡처", True, "image")
    o.append(wsvg)
    # 도구 모음
    o.append(rect(bx, by, bw, 56, c["surface"]) + line(bx, by + 55, bx + bw, by + 55, c["line"]))
    o.append(k.button(bx + 12, by + 12, "새 캡처", "primary", ic="plus")[0])
    o.append(k.segmented(bx + 128, by + 12, ["전체 화면", "창", "영역"], 2)[0])
    o.append(text(bx + 452, by + 18, "지연", "small", c["textSub"]))
    o.append(k.dropdown(bx + 484, by + 12, 110, "없음")[0])
    o.append(k.checkbox(bx + 610, by + 18, "포인터 포함", False)[0])
    # 미리보기
    o.append(rect(bx, by + 56, bw, bh - 56 - 64 - 11, c["surfaceSunken"]))
    px, py, pw, ph = bx + 40, by + 80, bw - 80, bh - 56 - 64 - 11 - 48
    o.append(rect(px, py, pw, ph, c["surface"], c["border"], 8))
    o.append(f'<g transform="translate({px + 1} {py + 1}) scale({f((pw - 2) / SW)})">{U.screen_files(k)}</g>'.replace("<svg", "<g").replace("</svg>", "</g>") if False else "")
    inner = U.screen_files(Kit(k.mode))
    o.append(f'<svg x="{px + 1}" y="{py + 1}" width="{pw - 2}" height="{ph - 2}" viewBox="0 0 {SW} {SH}" preserveAspectRatio="xMidYMid meet">{inner}</svg>')
    o.append(k.tag(px + 12, py + ph - 32, "1280 × 800 · 영역", "neutral")[0])
    # 아래 동작
    fy = by + bh - 64 - 11
    o.append(rect(bx, fy, bw, 64, c["surface"]) + line(bx, fy, bx + bw, fy, c["line"]))
    o.append(text(bx + 16, fy + 22, "저장 위치: 사진 › 스크린샷", "small", c["textSub"]))
    rx = bx + bw - 16
    for lab, var, ic in (("저장", "primary", "download"), ("복사", "secondary", "copy"), ("편집기로 열기", "subtle", "external")):
        _, w_, _ = k.button(0, 0, lab, var, ic=ic)
        rx -= w_
        o.append(k.button(rx, fy + 16, lab, var, ic=ic)[0])
        rx -= 8
    # 저장 알림
    o.append(k.notification(SW - 376, 42, "화면 캡처", "image", "스크린샷을 저장했습니다", "사진 › 스크린샷 › 2026-12-07 11-04.png", actions=[("폴더 열기", "subtle"), ("열기", "secondary")])[0])
    return svg_doc(SW, SH, "".join(o), None, "screenshot")


def screenshot_area(k):
    """영역 선택 오버레이 — 캡처 중에만 쓰는 유일한 어둡게 덮기(기능상 예외)."""
    c = k.c
    base = U.screen_files(Kit(k.mode))
    sx, sy, sw_, sh_ = 300, 180, 560, 360
    o = [base.split(">", 1)[1].rsplit("</svg>", 1)[0]]
    o.append(f'<path d="M0 0H{SW}V{SH}H0zM{sx} {sy}v{sh_}h{sw_}v{-sh_}z" fill="#000000" fill-opacity="0.45" fill-rule="evenodd"/>')
    o.append(rect(sx - 1, sy - 1, sw_ + 2, sh_ + 2, "none", "#5195E1", 0, 2))
    for hx, hy in ((sx, sy), (sx + sw_, sy), (sx, sy + sh_), (sx + sw_, sy + sh_), (sx + sw_ / 2, sy), (sx + sw_ / 2, sy + sh_), (sx, sy + sh_ / 2), (sx + sw_, sy + sh_ / 2)):
        o.append(f'<rect x="{hx - 5}" y="{hy - 5}" width="10" height="10" rx="2" fill="#FFFFFF" stroke="#5195E1" stroke-width="2"/>')
    lab = f"{sw_} × {sh_}"
    o.append(rect(sx, sy - 34, tw(lab, 12) + 20, 26, "#1C2747", None, 7) + text(sx + 10, sy - 31, lab, "small", "#FFFFFF"))
    hint = "끌어서 영역 선택 · Enter 캡처 · Esc 취소 · 화살표로 1px 이동"
    hw = tw(hint, 13) + 32
    o.append(rect((SW - hw) / 2, SH - 72, hw, 36, "#1C2747", None, 18) + text(SW / 2, SH - 64, hint, "body", "#FFFFFF", anchor="middle"))
    return svg_doc(SW, SH, "".join(o), None, "screenshot area")


# ======================================================================= 도크 겹침 검토 (PR #10 Light 2×)
def dock_review():
    k = Kit("light")
    c = k.c
    W, H = 1440, 1020
    o = [rect(0, 0, W, H, c["window"]), text(64, 40, "검토 — Light 2×에서 하단 도크가 설정 창을 가림", "pageTitle", c["text"], size=28, weight=700),
         text(64, 80, "PR #10 d5df18a 설정값으로 재구성(실제 캡처 아님): 1920×1200 · QT_SCALE_FACTOR=2 → 논리 960 × 600", "body", c["textSub"])]
    # 공통: 960x600 논리 화면을 0.62배로
    sc = 0.62

    def screen(x, y, title, variant):
        o.append(text(x, y, title, "subtitle", c["text"]))
        y += 30
        Wl, Hl = 960, 600
        g = [rect(0, 0, Wl, Hl, TOK["themes"]["azure"]["light"]["wall"])]
        top = 34
        dock = 52 if variant != "compact" else 0
        g.append(rect(0, 0, Wl, top, c["bar"]) + line(0, top - 1, Wl, top - 1, c["border"]))
        g.append(text(Wl - 12, 7, "오전 11:04", "small", c["text"], anchor="end"))
        if variant == "compact":
            g.append(rect(10, 4, 92, 26, c["chip"], None, 7) + logo(18, 9, 16, c["logoSmall"]) + text(40, 7, "코카게", "label", c["text"], weight=600))
            g.append(text(120, 7, "설정", "label", c["text"]) + rect(116, 30, 40, 2, c["accentDeco"], None, 1))
        # 창
        if variant == "now":
            wx, wy, ww, wh = 24, 48, 912, 552 - 0  # available-48 계산이 도크를 빼지 못한 경우
        elif variant == "reserve":
            wx, wy, ww, wh = 16, top + 8, 928, Hl - top - dock - 16
        else:
            wx, wy, ww, wh = 0, top, Wl, Hl - top
        g.append(rect(wx, wy, ww, wh, c["window"], c["border"], 12))
        g.append(rect(wx + 1, wy + 1, ww - 2, 31, c["surface"], None, 11) + text(wx + 14, wy + 6, "Kokage 설정", "subtitle", c["text"], size=13, weight=600))
        g.append(rect(wx + 1, wy + 33, 180, wh - 34, c["window"]) + line(wx + 181, wy + 33, wx + 181, wy + wh - 1, c["line"]))
        for i, lab in enumerate(["시스템 정보", "시스템 모드", "배터리 · 전원", "네트워크", "디스플레이", "소리", "입력 장치", "내 컴퓨터", "개인화", "기본 앱", "계정", "업데이트"]):
            iy = wy + 44 + i * 36
            if iy + 30 > wy + wh:
                break
            g.append(text(wx + 20, iy + 4, lab, "label", c["text"] if i == 6 else c["textSub"]))
        g.append(text(wx + 200, wy + 48, "입력 장치", "pageTitle", c["text"]))
        for i in range(6):
            ry = wy + 96 + i * 72
            if ry + 60 > wy + wh:
                break
            g.append(rect(wx + 200, ry, ww - 220, 60, c["surface"], c["border"], 10))
        if variant == "now":
            g.append(rect(wx + ww - 24 - 120, wy + wh - 44, 120, 32, c["accent"], None, 8) + text(wx + ww - 84, wy + wh - 38, "적용", "label", c["onAccent"], anchor="middle"))
        if dock:
            dw = 300
            g.append(rect((Wl - dw) / 2, Hl - dock, dw, dock, "#FFFFFF", c["border"], 14))
            for i in range(6):
                g.append(k.app_tile((Wl - dw) / 2 + 18 + i * 46, Hl - dock + 10, 32, ["folder", "globe", "terminal", "file", "gear", "package"][i])[0])
        if variant == "now":
            g.append(rect(0, Hl - dock, Wl, dock, "none", c["danger"], 0, 3))
        o.append(f'<g transform="translate({x} {y}) scale({sc})">{"".join(g)}</g>')
        o.append(rect(x, y, Wl * sc, Hl * sc, "none", c["strokeStrong"], 0))
        return y + Hl * sc
    yb = screen(64, 128, "지금 (재구성) — 창 아래 52px가 도크 밑으로", "now")
    screen(64 + 600 + 64, 128, "제안 A — 도크 자리 예약 + 창을 작업 공간 안에", "reserve")
    o.append(text(64, yb + 16, "빨간 테두리 = 겹치는 띠. 아래쪽 카드 · 적용 단추가 도크 뒤에 놓여 클릭할 수 없음", "caption", c["danger"]))
    yb2 = screen(64, yb + 64, "제안 B (권장) — 작업 공간이 640 미만이면 '한 줄 띠' 배치", "compact")
    # 분석 표
    tx = 64 + 600 + 64
    ty = yb + 64
    o.append(text(tx, ty, "원인 후보 (Codex 확인)", "subtitle", c["text"]))
    o.append(k.properties(tx, ty + 34, 600, [
        ("화면 높이", "600 = 위 띠 34 + 도크 52 + 작업 공간 514"),
        ("창 크기 계산", "available − 48 → 최대 710, 최소 440"),
        ("① 작업 공간", "_NET_WORKAREA가 도크(52×2=104 기기 px)를 빼는지"),
        ("② 배율 경로", "CI는 QT_SCALE_FACTOR=2 — 패널 strut 계산 확인"),
        ("③ 배치", "KWin이 작업 공간 밖으로 창을 두는지"),
        ("④ 최소 크기", "제목줄 32 + 440 = 472 ≤ 514 — 들어가야 정상"),
    ], key_w=120)[0])
    o.append(text(tx, ty + 34 + 6 * 30 + 24, "디자인 결정", "subtitle", c["text"]))
    rules = ["1. 도크는 늘 자리를 예약한다(reserve-space). 창은 도크 아래로 가지 않는다.",
             "2. 작업 공간 높이 < 640이면 도크를 숨기고 위쪽 한 줄 띠(런처 · 작업 표시줄 · 상태)로.",
             "3. 앱 창 크기 = min(기본, 작업 공간 − 16×2), 위치도 작업 공간 안. 최소 크기는 작업 공간보다 크게 두지 않는다.",
             "4. 페이지 아래쪽 여백 24 + 주 동작은 머리(오른쪽 위)나 고정 바닥줄에 — 맨 아래에만 두지 않는다.",
             "5. 1920×1200 15.3″의 기본 배율은 150%(논리 1280×800). 200%는 960×600이라 '좁은 화면'으로 취급."]
    for i, r in enumerate(rules):
        o.append(text(tx, ty + 34 + 6 * 30 + 56 + i * 24, r, "small", c["text"]))
    return svg_doc(W, max(H, yb2 + 40), "".join(o), None, "dock overlap review")


def build():
    for mode in ("light", "dark"):
        k = Kit(mode)
        pages = {"display": p_display, "network": p_network, "sound": p_sound, "input": p_input, "accounts": p_accounts,
                 "power-sleep": p_power_sleep, "updates": p_updates, "system-info": lambda kk: p_system(kk, 0),
                 "system-diagnostics": lambda kk: p_system(kk, 1)}
        for name, fn in pages.items():
            write(f"design/screens/control-center/{name}-{mode}.svg", svg_doc(SW, SH, fn(k), None, f"control center {name} ({mode})"))
        write(f"design/screens/control-center/states-{mode}.svg", states_sheet(k))
        write(f"design/system/leave-{mode}.svg", leave(k))
        write(f"design/screens/screenshot-{mode}.svg", screenshot(k))
        write(f"design/screens/screenshot-area-{mode}.svg", screenshot_area(k))
    write("design/system/leave-inhibit-dark.svg", leave(Kit("dark"), "inhibit"))
    write("design/review/dock-overlap-light-2x.svg", dock_review())


if __name__ == "__main__":
    build()
    print(len(WRITTEN), "files")
