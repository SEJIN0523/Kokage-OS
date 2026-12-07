#!/usr/bin/env python3
"""Kokage UI Kit 시각 자료 생성기.

kit.py의 같은 컴포넌트 함수만으로 다음을 그린다.
  design/components/sheets/<그룹>-<모드>.svg   컴포넌트 상태별 예시
  design/screens/<화면>-<모드>.svg             대표 적용 화면 5종
  design/system/<화면>.svg                     로그인 · 잠금 · 부팅 · 설치
  design/components/README.md                  components.json에서 만든 규격 문서
  design/tokens/kokage-ui-tokens.json          모드별로 풀어 쓴 토큰(코드 생성용)

사용법: python3 design/tools/build_ui.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import kit  # noqa: E402
from kit import Kit, text, rect, line, icon, logo, tw, svg_doc, TOK, SPEC  # noqa: E402

ROOT = kit.ROOT
WRITTEN = []


def write(rel, s):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s if s.endswith("\n") else s + "\n", encoding="utf-8", newline="\n")
    WRITTEN.append(rel)


# ======================================================================= 시트
W = 1440


class Sheet:
    def __init__(self, k, title, sub):
        self.k, self.out, self.y = k, [], 0
        c = k.c
        self.out.append(text(64, 40, title, "pageTitle", c["text"], size=28, weight=700))
        self.out.append(text(64, 80, sub, "body", c["textSub"]))
        mode = "라이트" if k.mode == "light" else "다크"
        self.out.append(k.tag(W - 64, 48, f"Kokage Azure · {mode}", "accent", align="end")[0])
        self.y = 128

    def section(self, title, note=None):
        c = self.k.c
        self.out.append(line(64, self.y, W - 64, self.y, c["line"]))
        self.out.append(text(64, self.y + 16, title, "title", c["text"]))
        if note:
            self.out.append(text(64 + tw(title, 16, 600) + 14, self.y + 18, note, "small", c["textSub"]))
        self.y += 60

    def row(self, items, gap=40, cap_gap=12, x0=64, height=None):
        """items: [(svg, w, h, 캡션)] 한 줄로 배치하고 아래에 캡션."""
        c = self.k.c
        x = x0
        maxh = max(h for _, _, h, _ in items) if items else 0
        for svg, w, h, cap in items:
            self.out.append(f'<g transform="translate({x} {self.y})">{svg}</g>')
            if cap:
                self.out.append(text(x, self.y + maxh + cap_gap, cap, "caption", c["textSub"]))
            x += max(w, tw(cap or "", 11)) + gap
        self.y += (height or maxh) + cap_gap + 20 + 24

    def raw(self, svg, h):
        self.out.append(svg)
        self.y += h

    def doc(self, title):
        return svg_doc(W, self.y + 40, "".join(self.out), self.k.c["window"], title)


def S(fn, *a, **kw):
    """컴포넌트를 원점에 그려 (svg, w, h) 반환."""
    return fn(0, 0, *a, **kw)


def cap(t, res):
    return (*res, t)


def sheet_actions(k):
    sh = Sheet(k, "단추 · 입력창 · 검색창", "components.json — button, iconButton, segmented, textField, searchField")
    for var, ko in (("primary", "주 동작"), ("secondary", "기본"), ("subtle", "가벼운"), ("danger", "위험")):
        sh.section(f"단추 — {ko} ({var})")
        sh.row([cap(f"{s}", S(k.button, lab, var, s)) for s, lab in
                (("default", "설치"), ("hover", "설치"), ("pressed", "설치"), ("focus", "설치"), ("disabled", "설치"), ("busy", "설치 중"))])
    sh.section("크기 · 아이콘", "sm 28 · md 32 · lg 40, 아이콘 16, 간격 6")
    sh.row([cap("sm", S(k.button, "적용", "secondary", size="sm")), cap("md", S(k.button, "적용", "secondary")),
            cap("lg", S(k.button, "설치 시작", "primary", size="lg")), cap("아이콘 + 글자", S(k.button, "새로 고침", "secondary", ic="refresh")),
            cap("아이콘 단추 default", S(k.icon_button, "grid")), cap("hover", S(k.icon_button, "grid", "hover")),
            cap("checked", S(k.icon_button, "list", "checked")), cap("focus", S(k.icon_button, "more", "focus")),
            cap("disabled", S(k.icon_button, "trash", "disabled"))], gap=28)
    sh.section("세그먼트", "즉시 반영되는 2~5개 선택")
    sh.row([cap("선택: 균형", S(k.segmented, ["절전", "균형", "성능"], 1)),
            cap("아이콘 포함", S(k.segmented, ["목록", "아이콘"], 0, icons=["list", "grid"])),
            cap("focus (항목 단위)", S(k.segmented, ["1분", "10분", "1시간"], 0, ("focus", 1)))])
    sh.section("입력창", "라벨 위, 도움말·오류 아래. 경계 strokeStrong ≥ 3:1")
    sh.row([cap("default", S(k.field, 260, "", "예: kokage-laptop", label="컴퓨터 이름", help="네트워크에 보이는 이름")),
            cap("focus", S(k.field, 260, "kokage-lap", label="컴퓨터 이름", state="focus", help="네트워크에 보이는 이름")),
            cap("error", S(k.field, 260, "my pc!", label="컴퓨터 이름", state="error", help="영문·숫자·-만 쓸 수 있습니다"))], gap=48)
    sh.row([cap("hover", S(k.field, 260, "sejin", label="사용자 이름", state="hover")),
            cap("disabled", S(k.field, 260, "root", label="관리자 계정", state="disabled")),
            cap("readOnly", S(k.field, 260, "Debian 13 · 6.12.118", label="커널", state="readonly")),
            cap("암호 + 보기", S(k.field, 260, "abcdefgh", label="암호", trail="eye", password=True))], gap=48)
    sh.section("검색창", "pill 모양으로 입력창과 구분, Ctrl+F · Esc")
    sh.row([cap("default", S(k.search, 280, placeholder="이 폴더에서 검색")), cap("hover", S(k.search, 280, state="hover", placeholder="이 폴더에서 검색")),
            cap("focus · 입력 중", S(k.search, 280, "배터리", "focus", count="3개")),
            cap("결과 없음", S(k.search, 280, "zzz", "default", count="결과 없음"))], gap=40)
    return sh


def sheet_selection(k):
    sh = Sheet(k, "체크박스 · 라디오 · 스위치 · 드롭다운 · 슬라이더", "components.json — checkbox, radio, switch, dropdown, slider")
    sh.section("체크박스", "상자 18, 반경 5, 줄 전체가 클릭 영역")
    sh.row([cap("off", S(k.checkbox, "자동 업데이트")), cap("hover", S(k.checkbox, "자동 업데이트", False, "hover")),
            cap("on", S(k.checkbox, "자동 업데이트", True)), cap("mixed", S(k.checkbox, "모두 선택", "mixed")),
            cap("focus", S(k.checkbox, "자동 업데이트", True, "focus")), cap("disabled", S(k.checkbox, "자동 업데이트", True, "disabled")),
            cap("보조 문구", S(k.checkbox, "보안 업데이트만", True, sub="권장 · 재시작 없음"))], gap=36)
    sh.section("라디오 단추")
    sh.row([cap("off", S(k.radio, "라이트")), cap("hover", S(k.radio, "라이트", False, "hover")), cap("on", S(k.radio, "다크", True)),
            cap("focus", S(k.radio, "다크", True, "focus")), cap("disabled", S(k.radio, "자동", False, "disabled"))], gap=48)
    sh.section("스위치", "트랙 36×20, 손잡이 16. 즉시 반영되는 설정에만")
    sh.row([cap("off", S(k.switch, False)), cap("on", S(k.switch, True)), cap("hover off", S(k.switch, False, "hover")),
            cap("hover on", S(k.switch, True, "hover")), cap("focus", S(k.switch, True, "focus")),
            cap("disabled", S(k.switch, False, "disabled")), cap("busy (켜는 중)", S(k.switch, True, "busy"))], gap=56)
    sw = lambda on, st="default": (lambda rx, cy: k.switch(rx - 36, cy - 10, on, st))
    rows = [k.setting_row(0, 0, 560, "배터리일 때 다크 테마", "AC 연결 시 원래 테마로 돌아갑니다", sw(True))[0],
            f'<g transform="translate(0 56)">{k.setting_row(0, 0, 560, "애니메이션 줄이기", None, sw(False))[0]}</g>',
            f'<g transform="translate(0 100)">{k.setting_row(0, 0, 560, "충전 한도 80%", "이 기기에서 지원 여부를 확인하지 못했습니다", lambda rx, cy: k.tag(rx, cy - 10, "지원 안 됨", "neutral", align="end"), divider=False)[0]}</g>']
    sh.row([("".join(rows), 560, 156, "설정 줄 — 라벨 왼쪽, 컨트롤 오른쪽 끝. 미지원은 꺼진 스위치로 위장하지 않음")])
    sh.section("드롭다운", "6개 이상 선택지. 팝업은 surfaceRaised + 1px 테두리")
    opts = ["100%", "125%", "150%", "175%", "200%"]
    sh.row([cap("default", S(k.dropdown, 200, "150%")), cap("hover", S(k.dropdown, 200, "150%", "hover")),
            cap("focus", S(k.dropdown, 200, "150%", "focus")), cap("disabled", S(k.dropdown, 200, "100%", "disabled")),
            cap("open — 항목 hover · 선택 ✓", S(k.dropdown, 200, "150%", "open", opts, 2, 3))], gap=36)
    sh.section("슬라이더", "트랙 4, 손잡이 16, 값은 오른쪽 tnum")
    sh.row([cap("default", S(k.slider, 240, 0.5, label="밝기", value_text="50%")),
            cap("hover", S(k.slider, 240, 0.5, "hover", label="밝기", value_text="50%")),
            cap("dragging — 값 툴팁", S(k.slider, 240, 0.72, "dragging", label="밝기", value_text="72%")),
            cap("focus", S(k.slider, 240, 0.5, "focus", label="밝기", value_text="50%")),
            cap("disabled · 눈금", S(k.slider, 240, 0.25, "disabled", label="글자 크기", value_text="작게", ticks=5))], gap=36)
    return sh


def sheet_navigation(k):
    sh = Sheet(k, "사이드바 · 탭 · 메뉴 · 도구 모음", "components.json — sidebar, tabs, menu, toolbar")
    c = k.c
    secs = [("즐겨찾기", [("home", "홈"), ("desktop", "바탕화면"), ("file", "문서"), ("download", "다운로드", "3")]),
            ("저장장치", [("drive", "시스템", ("meter", 0.56)), ("usb", "USB 메모리", ("eject",))])]
    s1 = S(k.sidebar, 224, 420, secs, selected="문서", hover="다운로드")
    s2 = S(k.sidebar, 224, 420, secs, selected="홈", focus="바탕화면")
    s3 = S(k.sidebar, 56, 420, [(None, [("home", ""), ("desktop", ""), ("file", ""), ("download", "")])], selected="")
    sh.section("사이드바", "항목 36, 선택 = selection + 왼쪽 3px 막대. 섹션 머리 caption 11/600")
    sh.row([cap("선택 · hover · 배지 · 용량 · 꺼내기", s1), cap("키보드 포커스", s2),
            cap("접힘 56 (창 < 720)", (k.sidebar(0, 0, 56, 420, [(None, [("home", "홈"), ("desktop", "바탕"), ("file", "문서"), ("download", "받기")])], selected="홈")[0]
                                    .replace(">홈<", "><").replace(">바탕<", "><").replace(">문서<", "><").replace(">받기<", "><"), 56, 420))], gap=56)
    sh.section("탭", "높이 36, 선택 밑줄 2px. page형 / document형")
    sh.row([cap("선택 · hover · 개수 배지", S(k.tabs, ["개요", "프로세스", "자원", "기록"], 0, hover=2, counts={1: "128"})),
            cap("focus · disabled", S(k.tabs, ["업데이트", "설치됨", "찾아보기"], 1, focus=0, disabled=(2,)))], gap=64)
    sh.section("메뉴", "항목 32, 반경 6, 단축키 오른쪽, 위험 동작은 맨 아래")
    m1 = S(k.menu, [("열기", "external", "Enter"), ("새 탭에서 열기", "plus", "Ctrl+T"), "-", ("복사", "copy", "Ctrl+C"),
                    ("이름 바꾸기", "file", "F2"), ("압축", "package", None, "sub"), "-", ("숨김 파일 보기", None, "Ctrl+H", "check"),
                    ("붙여넣기", None, "Ctrl+V", "disabled"), "-", ("휴지통으로", "trash", "Del", "danger")], 240, hover=4)
    m2 = S(k.menu, [("설정", "gear"), ("업데이트 확인", "refresh"), "-", ("정보", "info")], 200)
    m3 = S(k.menu, [("휴지통 비우기", "trash", None, "danger")], 200, hover=0)
    sh.row([cap("오른쪽 클릭 메뉴 — hover · 하위 · 체크 · 비활성 · 위험", m1), cap("⋯ 앱 메뉴", m2), cap("위험 항목 hover", m3)], gap=56)
    sh.section("도구 모음", "높이 48, 아이콘 단추 + 경로 + 검색, 좁아지면 ⋯로 넘김")
    tb = []
    tb.append(rect(0, 0, 900, 48, c["surface"]) + line(0, 47, 900, 47, c["line"]))
    x = 12
    for ic, st in (("chevron-left", "default"), ("chevron-right", "disabled"), ("arrow-up", "hover")):
        tb.append(k.icon_button(x, 8, ic, st)[0])
        x += 36
    tb.append(f'<g transform="translate({x + 8} 8)">{k.breadcrumb(0, 0, ["홈", "문서", "메모"])[0]}</g>')
    tb.append(k.search(900 - 12 - 32 * 3 - 16 - 260, 8, 260, placeholder="이 폴더에서 검색")[0])
    tb.append(k.icon_button(900 - 12 - 96, 8, "list", "checked")[0])
    tb.append(k.icon_button(900 - 12 - 64, 8, "grid")[0])
    tb.append(k.icon_button(900 - 12 - 32, 8, "more")[0])
    sh.row([("".join(tb), 900, 48, "파일 탐색기 도구 모음")])
    return sh


def sheet_containers(k):
    sh = Sheet(k, "카드 · 정보 표시 영역 · 태그", "components.json — card, infoArea, tag")
    c = k.c
    sh.section("카드", "surface + 1px border, 반경 12, 그림자 없음, 안쪽 16")
    body = k.properties(16, 60, 300, [("제조사", "Lenovo"), ("모델", "IdeaPad Slim 3 15AHP10"), ("프로세서", "AMD Ryzen 5 8640HS")])[0]
    cards = [cap("default — 제목 · 보조 · 동작", k.card(0, 0, 420, 160, "이 컴퓨터", "하드웨어 요약",
                                                    action=k.button(420 - 16 - 72, 12, "자세히", "subtle", size="sm")[0], body=body))]
    def choice(st, lab, sub, ic):
        b = icon(ic, 16, 16, 24, c["iconAccent"] if st == "selected" else c["iconBase"]) + text(16, 52, lab, "bodyStrong", c["text"]) + text(16, 72, sub, "small", c["textSub"])
        return k.card(0, 0, 180, 104, state=st, body=b)
    cards += [cap("선택 카드 default", choice("default", "라이트", "밝은 곳", "sun")),
              cap("hover", choice("hover", "다크", "OLED 절전", "moon")),
              cap("selected", choice("selected", "다크", "OLED 절전", "moon")),
              cap("focus", choice("focus", "자동", "배터리일 때 다크", "battery"))]
    sh.row(cards, gap=24)
    sh.section("지표 타일 (stat)", "값 metric 28/600 tnum, 단위 분리")
    sh.row([cap("기본", k.stat(0, 0, 220, "CPU", "7", "%", "평균 지난 1분", spark=[3, 5, 4, 9, 6, 7, 12, 7, 5, 7])),
            cap("단위 · 보조", k.stat(0, 0, 220, "메모리", "1.9", "GB", "15.2 GB 중 12%")),
            cap("경고 보조", k.stat(0, 0, 220, "저장장치", "219", "GB 남음", "92% 사용 — 정리를 권장", "warning")),
            cap("측정값", k.stat(0, 0, 220, "지금 소모 전력", "6.1", "W", "측정 · 1초 전"))], gap=24)
    sh.section("인라인 알림", "상태 아이콘 + 제목으로 의미 전달, 색만 쓰지 않음")
    sh.row([cap("info", k.message(0, 0, 560, "info", "업데이트 3개를 설치할 수 있습니다", "보안 업데이트 1개 포함 · 약 48 MB", "보기")),
            cap("success", k.message(0, 0, 560, "success", "모든 업데이트를 설치했습니다", "다시 시작할 필요 없음", closable=True))], gap=24)
    sh.row([cap("warning", k.message(0, 0, 560, "warning", "저장 공간이 부족합니다", "시스템 드라이브 8% 남음", "정리")),
            cap("danger", k.message(0, 0, 560, "danger", "권한이 거부되었습니다", "설정을 바꾸지 않았습니다", "다시 요청"))], gap=24)
    sh.section("속성 목록 · 태그", "이름 열 150 고정, 값은 선택 가능. 측정/추정 구분 태그")
    props = k.properties(0, 0, 560, [("설계 용량", "57.0 Wh"), ("현재 최대 용량", ("51.9 Wh", "측정", "accent")), ("배터리 건강도", "91%"),
                                     ("충방전 횟수", ("제공 안 됨", "지원 안 됨", "neutral")), ("남은 시간", ("약 5시간 12분", "추정", "neutral"))])
    tags, tx = "", 0
    for t, kd in [("중립", "neutral"), ("강조", "accent"), ("보안", "success"), ("재시작 필요", "warning"), ("오류", "danger")]:
        svg, tw_, _ = k.tag(tx, 0, t, kd)
        tags += svg
        tx += tw_ + 8
    sh.row([(props[0], 560, props[2], "속성 목록"), (tags, 400, 20, "태그 — neutral · accent · success · warning · danger")], gap=64)
    return sh


def sheet_data(k):
    sh = Sheet(k, "표 · 리스트 · 트리 · 그래프 · 진행률", "components.json — table, list, tree, chart, progress")
    c = k.c
    sh.section("표", "머리 32, 행 36, 가로선만, 숫자 열 오른쪽 정렬, 선택 = selection + 3px 막대")
    cols = [("이름", None, "l"), ("크기", 90, "r"), ("종류", 120, "l"), ("수정한 날", 150, "l")]
    rows = [[("icon", "folder", "프로젝트", True), "—", "폴더", "어제 오후 9:40"],
            [("icon", "file", "배터리 측정 기록.txt", False), "6 KB", "텍스트", "어제 오후 9:40"],
            [("icon", "file", "Tenbin 결과 비교.csv", False), "18 KB", "CSV", "12월 5일"],
            [("icon", "image", "바탕화면.png", False), "2.1 MB", "PNG 이미지", "12월 4일"]]
    t1 = S(k.table, 640, cols, rows, selected=(1,), hover=3, sort=(0, "asc"))
    t2 = S(k.table, 520, [("프로세스", None, "l"), ("CPU", 70, "r"), ("메모리", 150, "r")],
           [["firefox-esr", "4.2%", ("meter", 0.42, "612 MB")], ["kwin_x11", "1.1%", ("meter", 0.12, "142 MB")], ["lxqt-panel", "0.1%", ("meter", 0.04, "38 MB")]],
           selected=(0,), sort=(1, "desc"), focus_view=False)
    sh.row([cap("정렬(이름 ▲) · 선택(포커스) · hover", t1), cap("선택(뷰 비활성 — 막대 없음) · 막대 셀", t2)], gap=56)
    sh.section("리스트 · 트리", "리스트 두 줄 52 / 한 줄 36, 트리 들여쓰기 20")
    upd = lambda rx, cy: k.tag(rx, cy - 10, "보안", "success", align="end")[0]
    l1 = S(k.list_rows, 460, [("package", "linux-image-amd64", "6.12.118-1 → 6.12.120-1 · 98 MB", upd, True),
                              ("package", "firefox-esr", "128.5 → 128.6 · 71 MB", "71 MB", True),
                              ("package", "fonts-pretendard", "1.3.9-2 → 1.3.9-3 · 13 MB", "13 MB", False)], selected=1)
    t3 = S(k.tree, 300, [(0, "drive", "시스템", "open"), (1, "folder", "home", "open"), (2, "folder", "sejin", "closed"),
                         (1, "folder", "usr", "loading"), (1, "folder", "var", "closed"), (0, "usb", "USB 메모리", "closed")], selected=2, hover=4)
    sh.row([cap("리스트 — 체크 · 선택 · 뒤 정보", l1), cap("트리 — 펼침 · 불러오는 중 · 선택 · hover", t3)], gap=56)
    sh.section("그래프", "y축 하나, 선 2px, 격자 chartGrid, 마지막 값 직접 표시, 가리키면 세로선 + 툴팁")
    cpu = [6, 8, 7, 12, 9, 7, 6, 18, 24, 15, 9, 8, 7, 7, 10, 8, 6, 7, 9, 7]
    g1 = S(k.line_chart, 560, 200, [cpu], 100, (0, 50, 100), "%", ["60초 전", "30초", "지금"], hover=(8, "24% · 36초 전"))
    net = ([2, 3, 2, 5, 8, 6, 4, 3, 2, 4, 6, 9, 7, 5, 3, 2], [1, 1, 2, 2, 3, 2, 2, 1, 1, 2, 3, 4, 3, 2, 1, 1])
    g2 = S(k.line_chart, 420, 200, list(net), 10, (0, 5, 10), "", ["10분 전", "5분", "지금"], fill=False, legend=["받기 MB/s", "보내기 MB/s"])
    sb = S(k.stacked_bar, 400, [("앱", 5.4, "5.4 GB"), ("캐시", 3.1, "3.1 GB"), ("버퍼", 0.8, "0.8 GB")], 15.2)
    sh.row([cap("선 그래프 — 단일 계열 + 채움 12%, hover", g1), cap("두 계열 — 범례 + 직접 라벨", g2)], gap=56, height=200)
    sh.row([cap("누적 막대 (메모리) — 2px 틈, 범례", sb)], height=60)
    sh.section("진행률", "트랙 6, pill. 실제 비율이 있을 때만 확정형, 가짜 비율 금지")
    sh.row([cap("확정", S(k.progress, 236, 0.62, "내려받는 중", "62% · 약 1분")), cap("불확정", S(k.progress, 236, None, "준비하는 중")),
            cap("meter 경고", S(k.progress, 236, 0.92, "시스템", "8% 남음", "warning")), cap("완료", S(k.progress, 236, 1.0, "설치", "완료", "done")),
            cap("오류", S(k.progress, 236, 0.4, "설치", "실패", "error"))], gap=24)
    return sh


def sheet_feedback(k):
    sh = Sheet(k, "스크롤바 · 툴팁 · 대화상자", "components.json — scrollbar, tooltip, confirmDialog, errorDialog, permissionDialog")
    c = k.c
    sh.section("스크롤바 · 툴팁", "늘 보이는 손잡이(6 → hover 10), 내용과 겹치지 않는 12 홈")
    sh.row([cap("idle", S(k.scrollbar, 200)), cap("hover", S(k.scrollbar, 200, 0.2, 0.35, "hover")), cap("pressed", S(k.scrollbar, 200, 0.45, 0.35, "pressed")),
            cap("툴팁", S(k.tooltip, "목록으로 보기")), cap("툴팁 + 단축키", S(k.tooltip, "검색", shortcut="Ctrl+F"))], gap=48, height=200)
    sh.section("대화상자", "KWin 창 + 1px 테두리, 스크림·그림자 없음. 단추 오른쪽 정렬, 주 동작이 오른쪽 끝")
    d1 = S(k.dialog, "confirm", "업데이트를 설치할까요?", "3개 패키지, 약 182 MB를 내려받습니다.\n설치 중에도 컴퓨터를 계속 쓸 수 있습니다.",
           [("취소", "secondary", None), ("설치", "primary", None)], app="소프트웨어")
    d2 = S(k.dialog, "destructive", "휴지통을 비울까요?", "파일 128개를 영구히 지웁니다.\n이 작업은 되돌릴 수 없습니다.",
           [("취소", "secondary", "focus"), ("128개 지우기", "danger", None)], app="파일")
    sh.row([cap("확인창 — 되돌릴 수 있음", d1), cap("위험 확인 — 기본 포커스는 '취소'", d2)], gap=48)

    def details(x, y, w):
        return (k.card(x, y, w, 76, inset=True)[0] +
                text(x + 12, y + 10, "E: 패키지 파일을 받지 못했습니다:", "small", c["text"], mono=True, size=12) +
                text(x + 12, y + 30, "  deb.debian.org (Temporary failure", "small", c["text"], mono=True, size=12) +
                text(x + 12, y + 50, "  resolving)", "small", c["text"], mono=True, size=12))
    d3 = S(k.dialog, "error", "업데이트를 받지 못했습니다", "인터넷 연결을 확인한 뒤 다시 시도하세요.\n이미 받은 파일은 지우지 않았습니다.",
           [("자세히 복사", "subtle", None), ("닫기", "secondary", None), ("다시 시도", "primary", None)], w=480, extra=details, extra_h=92, app="소프트웨어")

    def auth(x, y, w):
        return (text(x, y, "요청한 프로그램: 소프트웨어 (kokage-software)", "small", c["textSub"]) +
                k.field(x, y + 30, w, "abcdefgh", label="sejin의 암호", password=True, trail="eye", state="focus",
                        help="Caps Lock이 켜져 있습니다", help_kind="warning")[0])
    d4 = S(k.dialog, "permission", "관리자 권한이 필요합니다", "업데이트 3개를 설치하려면 인증이 필요합니다.",
           [("취소", "secondary", None), ("인증", "primary", None)], extra=auth, extra_h=112, app="인증")
    sh.row([cap("오류창 — 자세히 펼침", d3), cap("권한 요청창 (lxqt-policykit 스타일 규격)", d4)], gap=48)
    return sh


def sheet_states(k):
    sh = Sheet(k, "로딩 · 빈 화면 · 미지원 · 오류", "components.json — stateView. 영역 단위로 표시하고 앱 전체를 막지 않음")
    c = k.c

    def framed(svg_fn, w=400, h=300):
        return (k.card(0, 0, w, h)[0] + svg_fn(0, 0, w, h), w, h)
    sh.section("상태 화면")
    sh.row([cap("loading — 300ms 지나면 표시", framed(lambda x, y, w, h: k.state_view(x, y, w, h, "loading", "불러오는 중", "패키지 목록을 읽고 있습니다")[0])),
            cap("loading — 목록 자리 표시(정지)", framed(lambda x, y, w, h: k.skeleton_rows(x + 8, y + 24, w - 16, 5)[0])),
            cap("empty", framed(lambda x, y, w, h: k.state_view(x, y, w, h, "empty", "폴더가 비어 있습니다", "파일을 끌어 놓거나 새로 만드세요", [("새 폴더", "secondary")])[0]))], gap=24)
    sh.row([cap("unsupported", framed(lambda x, y, w, h: k.state_view(x, y, w, h, "unsupported", "충전 한도를 지원하지 않습니다", "이 기기의 펌웨어가 설정을 제공하지 않습니다.\n지원 여부는 진단에서 확인할 수 있습니다.", [("진단 열기", "secondary")])[0])),
            cap("error", framed(lambda x, y, w, h: k.state_view(x, y, w, h, "error", "목록을 불러오지 못했습니다", "네트워크에 연결되어 있지 않습니다", [("다시 시도", "primary")])[0])),
            cap("noPermission", framed(lambda x, y, w, h: k.state_view(x, y, w, h, "noPermission", "권한이 필요합니다", "다른 사용자의 폴더입니다", [("권한 요청", "secondary")])[0]))], gap=24)
    sh.section("작게 — 카드 안", "아이콘 32, 제목 14")
    sh.row([cap("그래프 카드의 빈 상태", framed(lambda x, y, w, h: text(x + 16, y + 14, "배터리 기록", "subtitle", c["text"]) +
                                         k.state_view(x, y + 30, w, h - 30, "empty", "아직 기록이 없습니다", "배터리로 10분 이상 쓰면 표시됩니다", compact=True)[0], 400, 220)),
            cap("카드 안 미지원", framed(lambda x, y, w, h: text(x + 16, y + 14, "NPU", "subtitle", c["text"]) +
                                     k.state_view(x, y + 30, w, h - 30, "unsupported", "사용할 수 없음", "드라이버가 설치되어 있지 않습니다", compact=True)[0], 400, 220))], gap=24)
    return sh


SHEETS = [("actions", sheet_actions), ("selection", sheet_selection), ("navigation", sheet_navigation),
          ("containers", sheet_containers), ("data", sheet_data), ("feedback", sheet_feedback), ("states", sheet_states)]


def build_sheets():
    for mode in ("light", "dark"):
        k = Kit(mode)
        for name, fn in SHEETS:
            sh = fn(k)
            write(f"design/components/sheets/{name}-{mode}.svg", sh.doc(f"Kokage UI Kit — {name} ({mode})"))



# ======================================================================= 대표 화면
SW, SH = 1280, 800


def desktop(k, body, panel_active="설정", apps=("설정", "파일", "시스템 모니터", "소프트웨어")):
    """바탕화면 + 위쪽 띠 위에 창 하나. 모든 화면이 공유."""
    c = k.c
    wall = TOK["themes"]["azure"][k.mode]["wall"]
    dapple = ("#5195E1", 0.10) if k.mode == "dark" else ("#FFFFFF", 0.85)
    bg = (f'<rect width="{SW}" height="{SH}" fill="{wall}"/>'
          f'<defs><radialGradient id="dp"><stop offset="0" stop-color="{dapple[0]}" stop-opacity="{dapple[1]}"/>'
          f'<stop offset="0.7" stop-color="{dapple[0]}" stop-opacity="0"/></radialGradient></defs>'
          f'<ellipse cx="256" cy="660" rx="520" ry="300" fill="url(#dp)"/>')
    panel = k.panel(0, 0, SW, active=panel_active, apps=apps)[0]
    return bg + panel + body


def app_shell(k, title, app_icon, sidebar=None, selected=None, header=None, content=None, x=24, y=50, w=1232, h=726,
              tabs=None, status=None):
    """Kk::AppShell — 창 틀 + (사이드바) + 페이지 머리 + 본문 + (상태 표시줄)."""
    c = k.c
    out = []
    wsvg, (bx, by, bw, bh) = k.window(x, y, w, h, title, True, app_icon)
    out.append(wsvg)
    cx, cw = bx, bw
    if sidebar:
        out.append(k.sidebar(bx, by, 224, bh - 11, sidebar, selected=selected)[0])
        cx, cw = bx + 224, bw - 224
    top = by
    if header:
        ttl, sub, actions = header
        out.append(text(cx + 24, top + 20, ttl, "pageTitle", c["text"]))
        if sub:
            out.append(text(cx + 24 + tw(ttl, 20, 600) + 12, top + 26, sub, "small", c["textSub"]))
        if actions:
            out.append(actions(cx + cw - 24, top + 18))
        top += 68
    if tabs:
        out.append(k.tabs(cx + 24, top, *tabs[:2], w=cw - 48, counts=tabs[2] if len(tabs) > 2 else None)[0])
        top += 52
    bottom = by + bh - (28 if status else 0)
    if content:
        out.append(content(cx, top, cw, bottom - top))
    if status:
        out.append(line(cx, bottom, cx + cw, bottom, c["line"]))
        out.append(text(cx + 16, bottom + 4, status, "small", c["textSub"]))
    return "".join(out)


# Control Center 정보 구조 v4 — 페이지 12개 (PR #10의 id 11개 기준: system+hardware를 '시스템 정보'의 탭으로 합치고,
# audio에서 '입력 장치'(input)를 분리, '계정'(accounts)을 새로 둔다. 대응표는 design/screens/control-center/README.md)
SETTINGS_NAV = [("시스템", [("info", "시스템 정보"), ("gauge", "시스템 모드"), ("battery", "배터리 · 전원")]),
                ("연결 · 장치", [("wifi", "네트워크"), ("display", "디스플레이"), ("sound", "소리"), ("keyboard", "입력 장치"), ("drive", "내 컴퓨터")]),
                ("개인 설정", [("palette", "개인화"), ("grid", "기본 앱"), ("person", "계정")]),
                ("관리", [("refresh", "업데이트", ("badge", "3"))])]


def screen_control(k):
    c = k.c

    def content(x, y, w, h):
        o = []
        cw = min(w - 48, 880)
        x0 = x + 24
        # 테마 카드 — 선택 카드 3개 + 설정 줄
        o.append(k.card(x0, y, cw, 216, "테마", "지금: 다크 · 배터리일 때 자동 전환 켬")[0])
        cards = [("라이트", "밝은 곳", "sun", "default", "light"), ("다크", "OLED에 유리할 수 있음", "moon", "selected", "dark"),
                 ("자동", "배터리일 때 다크", "battery", "default", "dark")]
        bw_ = (cw - 32 - 24) / 3
        for i, (lab, sub, ic, st, pm) in enumerate(cards):
            bx_, by_ = x0 + 16 + i * (bw_ + 12), y + 58
            pt = TOK["themes"]["azure"][pm]
            prev = (rect(bx_ + 12, by_ + 12, bw_ - 56, 36, pt["window"], pt["border"], 6) +
                    rect(bx_ + 20, by_ + 20, 36, 5, pt["accentDeco"], None, 2.5) + rect(bx_ + 20, by_ + 31, 64, 5, pt["border"], None, 2.5))
            o.append(k.card(bx_, by_, bw_, 98, state=st, body=prev + icon(ic, bx_ + 12, by_ + 58, 16, c["iconAccent"] if st == "selected" else c["iconBase"]) +
                            text(bx_ + 34, by_ + 56, lab, "bodyStrong", c["text"]) + text(bx_ + 12, by_ + 76, sub, "small", c["textSub"]))[0])
        o.append(k.setting_row(x0 + 16, y + 162, cw - 32, "배터리일 때 다크 테마", "AC 연결 시 고른 테마로 돌아갑니다",
                               lambda rx, cy: k.switch(rx - 36, cy - 10, True), divider=False)[0])
        # 글꼴 · 배율 · 움직임
        y2 = y + 232
        o.append(k.card(x0, y2, cw, 268, "글꼴 · 배율 · 움직임")[0])
        o.append(k.setting_row(x0 + 16, y2 + 44, cw - 32, "화면 배율", "Qt · GTK · KWin에 함께 적용, 다시 로그인하면 반영",
                               lambda rx, cy: k.dropdown(rx - 160, cy - 16, 160, "150%"))[0])
        o.append(k.setting_row(x0 + 16, y2 + 100, cw - 32, "UI 글꼴", None,
                               lambda rx, cy: k.dropdown(rx - 220, cy - 16, 220, "Pretendard Variable"))[0])
        o.append(k.setting_row(x0 + 16, y2 + 144, cw - 32, "글자 크기", "기본 13px (9.75pt)",
                               lambda rx, cy: k.slider(rx - 290, cy - 14, 230, 0.5, ticks=5)[0] and
                               (k.slider(rx - 290, cy - 14, 230, 0.5, ticks=5)[0] + text(rx, cy - 10, "보통", "small", c["text"], anchor="end", weight=500), 0, 0))[0])
        o.append(k.setting_row(x0 + 16, y2 + 200, cw - 32, "애니메이션 줄이기", "창 · 메뉴 전환을 끄고 진행 표시를 멈춘 줄무늬로 바꿉니다",
                               lambda rx, cy: k.switch(rx - 36, cy - 10, False), divider=False)[0])
        o.append(k.message(x0, y2 + 284, cw, "info", "다크 테마의 절전 효과는 화면 내용과 기기에 따라 다릅니다", "배터리 화면의 측정값으로 확인하세요")[0])
        return "".join(o)
    hdr = ("개인화", "테마 · 글꼴 · 배율 · 움직임", lambda rx, ty: k.search(rx - 220, ty, 220, placeholder="설정 검색")[0])
    return desktop(k, app_shell(k, "설정", "gear", SETTINGS_NAV, "개인화", hdr, content), "설정")


def screen_battery(k):
    c = k.c

    def content(x, y, w, h):
        o = []
        x0, cw = x + 24, w - 48
        lw = 420
        # 상태 카드
        b = [text(x0 + 16, y + 14, "배터리", "subtitle", c["text"]),
             k.tag(x0 + lw - 16, y + 14, "방전 중", "neutral", align="end")[0],
             text(x0 + 16, y + 48, "78", "display", c["text"], size=48, weight=600),
             text(x0 + 16 + tw("78", 48, 600) + 4, y + 70, "%", "title", c["textSub"]),
             k.progress(x0 + 16, y + 118, lw - 32, 0.78, kind="default")[0],
             k.properties(x0 + 16, y + 140, lw - 32, [("지금 소모 전력", ("6.1 W", "측정", "accent")), ("남은 시간", ("약 5시간 12분", "추정", "neutral")),
                                                     ("전원", "배터리 (AC 분리됨)")], key_w=130)[0]]
        o.append(k.card(x0, y, lw, 244, body="".join(b))[0])
        # 그래프 카드
        gx = x0 + lw + 16
        gw = cw - lw - 16
        seg = k.segmented(gx + gw - 16 - 160, y + 10, ["6시간", "24시간"], 1)[0]
        lvl = [100, 96, 91, 88, 80, 78, 100, 100, 97, 92, 85, 81, 78]
        g = k.line_chart(gx + 8, y + 64, gw - 24, 164, [lvl], 100, (0, 50, 100), "%", ["어제 11시", "오후 11시", "지금"])[0]
        o.append(k.card(gx, y, gw, 244, "배터리 잔량", "충전 구간은 100%에 머무름", action=seg, body=g)[0])
        # 전원 모드
        y2 = y + 260
        o.append(k.card(x0, y2, lw, 214, "전원 프로필", "화면 효과 · 서비스 절약은 '시스템 모드'에서")[0])
        o.append(k.segmented(x0 + 16, y2 + 60, ["절전", "균형", "성능"], 1, w_item=(lw - 36) / 3)[0])
        o.append(text(x0 + 16, y2 + 102, "균형: 일반 작업에 맞춘 기본값.", "body", c["text"]))
        o.append(text(x0 + 16, y2 + 122, "지원되는 경우 platform_profile과 EPP를 함께 바꿉니다.", "small", c["textSub"]))
        o.append(k.setting_row(x0 + 16, y2 + 148, lw - 32, "배터리 20% 이하에서 절전", None,
                               lambda rx, cy: k.switch(rx - 36, cy - 10, True), divider=False)[0])
        # 배터리 보호 + 상태
        o.append(k.card(gx, y2, gw, 214, "배터리 상태", "upower 보고값 · 펌웨어가 제공하는 항목만")[0])
        o.append(k.properties(gx + 16, y2 + 52, gw - 32, [("설계 용량", "57.0 Wh"), ("현재 최대 용량", ("51.9 Wh", "측정", "accent")),
                                                          ("건강도", "91%"), ("충방전 횟수", ("제공 안 됨", "지원 안 됨", "neutral")),
                                                          ("충전 한도", ("바꿀 수 없음", "지원 안 됨", "neutral"))], key_w=140)[0])
        return "".join(o)
    hdr = ("배터리 · 전원", "Lenovo IdeaPad Slim 3 · 내장 배터리 1개", None)
    return desktop(k, app_shell(k, "설정", "gear", SETTINGS_NAV, "배터리 · 전원", hdr, content, tabs=(["배터리", "절전 · 잠금"], 0)), "설정")


def screen_files(k):
    c = k.c
    nav = [("즐겨찾기", [("home", "홈"), ("desktop", "바탕화면"), ("file", "문서"), ("download", "다운로드"), ("image", "사진")]),
           ("저장장치", [("drive", "시스템", ("meter", 0.56)), ("drive", "자료", ("meter", 0.21)), ("usb", "USB 메모리", ("eject",))]),
           (None, [("trash", "휴지통")])]

    def content(x, y, w, h):
        o = [rect(x, y, w, h, c["surface"])]
        # 도구 모음
        o.append(line(x, y + 47, x + w, y + 47, c["line"]))
        bx_ = x + 12
        for ic, st in (("chevron-left", "default"), ("chevron-right", "disabled"), ("arrow-up", "default")):
            o.append(k.icon_button(bx_, y + 8, ic, st)[0])
            bx_ += 36
        o.append(k.breadcrumb(bx_ + 8, y + 8, ["홈", "문서", "메모"])[0])
        o.append(k.search(x + w - 12 - 96 - 16 - 260, y + 8, 260, placeholder="이 폴더에서 검색")[0])
        o.append(k.icon_button(x + w - 12 - 96, y + 8, "list", "checked")[0])
        o.append(k.icon_button(x + w - 12 - 64, y + 8, "grid")[0])
        o.append(k.icon_button(x + w - 12 - 32, y + 8, "more")[0])
        cols = [("이름", None, "l"), ("크기", 100, "r"), ("종류", 130, "l"), ("수정한 날", 170, "l")]
        rows = [[("icon", "folder", "Kokage 디자인", True), ("sub", "—"), "폴더", "오늘 오전 10:12"],
                [("icon", "file", "오늘 할 일.txt", False), "1 KB", "텍스트", "오늘 오전 11:02"],
                [("icon", "file", "배터리 측정 기록.txt", False), "6 KB", "텍스트", "어제 오후 9:40"],
                [("icon", "file", "코카게 테마 메모.txt", False), "3 KB", "텍스트", "어제 오후 4:15"],
                [("icon", "file", "Tenbin 결과 비교.csv", False), "18 KB", "CSV 표", "12월 5일"],
                [("icon", "image", "바탕화면 시안.png", False), "2.1 MB", "PNG 이미지", "12월 4일"],
                [("icon", "file", "장보기.txt", False), "1 KB", "텍스트", "12월 4일"],
                [("icon", "file", "읽을 책.txt", False), "2 KB", "텍스트", "12월 1일"],
                [("icon", "file", "아이디어.txt", False), "4 KB", "텍스트", "11월 28일"]]
        o.append(k.table(x + 8, y + 56, w - 28, cols, rows, selected=(2,), hover=4, sort=(3, "desc"))[0])
        o.append(k.scrollbar(x + w - 14, y + 56, h - 64, 0.0, 0.7)[0])
        # 오른쪽 클릭 메뉴
        o.append(k.menu(x + 300, y + 56 + 32 + 2 * 36 + 24, [("열기", "external", "Enter"), ("다른 앱으로 열기", None, None, "sub"), "-",
                                                             ("복사", "copy", "Ctrl+C"), ("이름 바꾸기", "file", "F2"), ("속성", "info", "Alt+Enter"), "-",
                                                             ("휴지통으로", "trash", "Del", "danger")], 236, hover=4)[0])
        return "".join(o)
    return desktop(k, app_shell(k, "파일", "folder", nav, "문서", None, content, status="9개 항목 · 1개 선택 (6 KB) · 시스템 219 GB 남음"), "파일")


def screen_monitor(k):
    c = k.c

    def content(x, y, w, h):
        o = []
        x0, cw = x + 24, w - 48
        tw4 = (cw - 3 * 16) / 4
        stats = [("CPU", "7", "%", "Ryzen 5 8640HS · 12 스레드", None, [3, 5, 4, 9, 6, 7, 12, 7, 5, 7]),
                 ("메모리", "5.4", "GB", "15.2 GB 중 36%", None, None),
                 ("저장장치", "219", "GB 남음", "시스템 · 44% 사용", None, None),
                 ("네트워크", "2.4", "MB/s", "Wi-Fi · 받기", None, [2, 3, 2, 5, 8, 6, 4, 3, 2, 4])]
        for i, (lab, v, u, sub, kind, sp) in enumerate(stats):
            o.append(k.stat(x0 + i * (tw4 + 16), y, tw4, lab, v, u, sub, kind, spark=sp)[0])
        y2 = y + 120
        gw = cw * 0.6
        seg = k.segmented(x0 + gw - 16 - 170, y2 + 10, ["1분", "10분", "1시간"], 0)[0]
        cpu = [6, 8, 7, 12, 9, 7, 6, 18, 24, 15, 9, 8, 7, 7, 10, 8, 6, 7, 9, 7]
        g = k.line_chart(x0 + 8, y2 + 60, gw - 24, 150, [cpu], 100, (0, 50, 100), "%", ["60초 전", "30초", "지금"], hover=(8, "24% · 36초 전"))[0]
        o.append(k.card(x0, y2, gw, 226, "CPU 사용률", "1초마다 · 창이 가려지면 멈춤", action=seg, body=g)[0])
        mx = x0 + gw + 16
        mw = cw - gw - 16
        mem = k.stacked_bar(mx + 16, y2 + 70, mw - 32, [("앱", 5.4, "5.4 GB"), ("캐시", 3.1, "3.1 GB"), ("버퍼", 0.8, "0.8 GB")], 15.2)[0]
        mem += k.properties(mx + 16, y2 + 130, mw - 32, [("사용 가능", "9.8 GB"), ("zram 스왑", ("1.2 / 7.6 GB", "측정", "accent"))], key_w=110)[0]
        o.append(k.card(mx, y2, mw, 226, "메모리", "available 기준", body=mem)[0])
        y3 = y2 + 242
        tb = k.search(x0 + cw - 16 - 220 - 8 - 90, y3 + 12, 220, "fire", "focus", count="1개")[0]
        tb += k.button(x0 + cw - 16 - 90, y3 + 12, "끝내기", "secondary", ic="close", w=90)[0]
        tbl = k.table(x0 + 1, y3 + 52, cw - 2, [("프로세스", None, "l"), ("사용자", 110, "l"), ("CPU", 80, "r"), ("메모리", 220, "r"), ("PID", 80, "r")],
                      [["firefox-esr", "sejin", "4.2%", ("meter", 0.42, "612 MB"), "2114"], ["kwin_x11", "sejin", "1.1%", ("meter", 0.12, "142 MB"), "1402"],
                       ["lxqt-panel", "sejin", "0.1%", ("meter", 0.04, "38 MB"), "1460"]], selected=(0,), sort=(2, "desc"), row_h=32)[0]
        o.append(k.card(x0, y3, cw, h - (y3 - y) - 16, "프로세스", "128개", action=tb, body=tbl)[0])
        return "".join(o)
    return desktop(k, app_shell(k, "시스템 모니터", "gauge", None, None, ("시스템 모니터", "Kokage 기본 · 측정값은 /proc · upower", None), content,
                                tabs=(["개요", "프로세스", "자원 기록", "저장장치"], 0, {1: "128"})), "시스템 모니터")


def screen_software(k):
    c = k.c

    def content(x, y, w, h):
        o = []
        x0, cw = x + 24, w - 48
        o.append(k.message(x0, y, cw, "info", "업데이트 3개를 설치할 수 있습니다", "보안 업데이트 1개 포함 · 총 182 MB · 마지막 확인 10분 전", "다시 확인")[0])
        lst = [("package", "linux-image-amd64", "커널 · 6.12.118-1 → 6.12.120-1 · 98 MB · 다시 시작 필요",
                lambda rx, cy: k.tag(rx, cy - 10, "보안", "success", align="end")[0], True),
               ("globe", "firefox-esr", "웹 브라우저 · 128.5 → 128.6 · 71 MB", "71 MB", True),
               ("package", "fonts-pretendard", "글꼴 · 1.3.9-2 → 1.3.9-3 · 13 MB", "13 MB", True)]
        body = k.list_rows(x0 + 8, y + 80 + 52, cw - 16, lst, selected=None, hover=1)[0]
        body += k.checkbox(x0 + 20, y + 80 + 14, "모두 선택", True)[0]
        body += k.button(x0 + cw - 16 - 150, y + 80 + 10, "선택한 3개 설치", "primary", "busy", w=150)[0]
        body += line(x0, y + 80 + 51, x0 + cw, y + 80 + 51, c["line"])
        o.append(k.card(x0, y + 80, cw, 52 + 3 * 52 + 12, body=body)[0])
        y2 = y + 80 + 52 + 3 * 52 + 12 + 16
        o.append(k.card(x0, y2, cw, 110, "진행 상황")[0])
        o.append(k.progress(x0 + 16, y2 + 46, cw - 32, None, "인증을 기다리는 중", "취소하면 아무것도 바뀌지 않습니다")[0])
        return "".join(o)
    hdr = ("소프트웨어", "Debian 13 공식 저장소 · 서명 확인", lambda rx, ty: k.search(rx - 240, ty, 240, placeholder="앱 · 패키지 검색")[0])
    shell = app_shell(k, "소프트웨어", "package", None, None, hdr, content, tabs=(["업데이트", "설치됨", "찾아보기"], 0, {0: "3"}))

    def auth(x, y, w):
        return (text(x, y, "요청한 프로그램: 소프트웨어 (kokage-software)", "small", c["textSub"]) +
                k.field(x, y + 30, w, "abcdefgh", label="sejin의 암호", password=True, trail="eye", state="focus")[0])
    dlg = k.dialog(SW / 2 - 220 + 120, 250, "permission", "관리자 권한이 필요합니다", "업데이트 3개를 설치하려면 인증이 필요합니다.",
                   [("취소", "secondary", None), ("인증", "primary", None)], extra=auth, extra_h=84, app="인증")[0]
    return desktop(k, shell + dlg, "소프트웨어")


SCREENS = [("control-center", screen_control), ("battery", screen_battery), ("files", screen_files),
           ("system-monitor", screen_monitor), ("software", screen_software)]


def build_screens():
    for mode in ("light", "dark"):
        k = Kit(mode)
        for name, fn in SCREENS:
            write(f"design/screens/{name}-{mode}.svg", svg_doc(SW, SH, fn(k), None, f"Kokage — {name} ({mode})"))



# ======================================================================= 로그인 · 잠금 · 부팅 · 설치
def wallpaper(k, w=SW, h=SH, uid="w"):
    wall = TOK["themes"]["azure"][k.mode]["wall"]
    if k.mode == "dark":
        dp = [(0.20, 0.74, 520, 300, "#5195E1", 0.14), (0.80, 0.22, 360, 220, "#A8D8F6", 0.09), (0.62, 0.88, 240, 150, "#5195E1", 0.08)]
    else:
        dp = [(0.20, 0.74, 520, 300, "#FFFFFF", 0.90), (0.80, 0.22, 380, 240, "#A8D8F6", 0.45), (0.60, 0.88, 260, 160, "#5195E1", 0.12)]
    sx, sy = w / 1440, h / 900
    out = [f'<rect width="{w}" height="{h}" fill="{wall}"/>']
    for i, (px, py, rx, ry, col, op) in enumerate(dp):
        out.append(f'<defs><radialGradient id="{uid}{i}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
                   f'<stop offset="0.7" stop-color="{col}" stop-opacity="0"/></radialGradient></defs>'
                   f'<ellipse cx="{px * w}" cy="{py * h}" rx="{rx * sx}" ry="{ry * sy}" fill="url(#{uid}{i})"/>')
    return "".join(out)


def greeter_bar(k, w):
    c = k.c
    o = [rect(0, 0, w, 34, c["bar"]), line(0, 33, w, 33, c["border"])]
    o.append(logo(14, 9, 16, c["logoSmall"]))
    o.append(text(38, 7, "kokage-laptop", "label", c["text"]))
    o.append(text(w / 2, 7, "12월 7일 (월) 오전 11:04", "small", c["text"], anchor="middle", size=13))
    rx = w - 14
    for ic in ("power", "person", "eye"):
        o.append(icon(ic, rx - 16, 9, 16, c["textSub"], 2))
        rx -= 30
    o.append(rect(rx - 30, 6, 30, 22, "none", c["border"], 6))
    o.append(text(rx - 15, 7, "한", "small", c["text"], anchor="middle", weight=600))
    return "".join(o)


def screen_login(k, state="default"):
    c = k.c
    o = [wallpaper(k, uid="lg"), greeter_bar(k, SW)]
    cw, chh = 360, 340 if state == "default" else 396
    x, y = (SW - cw) / 2, (SH - chh) / 2 + 10
    o.append(rect(x, y, cw, chh, c["surface"], c["border"], 16))
    # 기본 사용자 그림 = 남색 앱 타일 로고
    ax = SW / 2 - 44
    o.append(f'<defs><clipPath id="av"><circle cx="{SW / 2}" cy="{y + 76}" r="44"/></clipPath></defs>')
    o.append(f'<g clip-path="url(#av)"><rect x="{ax}" y="{y + 32}" width="88" height="88" fill="#1C2747"/></g>')
    o.append(logo(ax + 20, y + 52, 48, "gradient"))
    o.append(k.dropdown(x + 32, y + 140, cw - 64, "정세진 (sejin)")[0])
    fy = y + 188
    if state == "error":
        o.append(k.message(x + 32, fy, cw - 64, "danger", "암호가 맞지 않습니다")[0])
        fy += 56
    o.append(k.field(x + 32, fy, cw - 64, "abcdefg" if state != "default" else "", "암호", "focus", size="lg", password=True, trail="eye")[0])
    o.append(k.button(x + 32, fy + 56, "로그인", "primary", "busy" if state == "busy" else "default", "lg", w=cw - 64)[0])
    o.append(text(SW / 2, fy + 112, "세션: LXQt (KWin)", "small", c["textSub"], anchor="middle"))
    o.append(text(SW / 2, SH - 40, "Kokage OS", "small", c["textSub"], anchor="middle", weight=500))
    return "".join(o)


def lock_ring(k, cx, cy, state):
    c = k.c
    r = 32
    ring = {"idle": c["border"], "typing": c["border"], "verifying": c["accentDeco"], "wrong": c["danger"], "caps": c["border"]}[state]
    inside = {"verifying": c["selection"]}.get(state, c["surface"])
    o = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{inside}" stroke="{ring}" stroke-width="2"/>']
    if state in ("typing", "caps"):
        o.append(f'<path d="M{cx + r * 0.0} {cy - r}A{r} {r} 0 0 1 {cx + r * 0.866} {cy - r * 0.5}" fill="none" stroke="{c["accentDeco"]}" stroke-width="4" stroke-linecap="round"/>')
    o.append(icon("lock", cx - 10, cy - 10, 20, c["textSub"] if state != "wrong" else c["danger"], 1.8))
    label = {"idle": "암호를 입력하여 잠금 해제", "typing": "암호를 입력하여 잠금 해제", "verifying": "확인하는 중",
             "wrong": "암호가 맞지 않습니다", "caps": "Caps Lock이 켜져 있습니다"}[state]
    col = {"wrong": c["danger"], "caps": c["warning"]}.get(state, c["textSub"])
    o.append(text(cx, cy + r + 24, label, "body", col, anchor="middle", size=14))
    return "".join(o)


def screen_lock(k, state="typing"):
    c = k.c
    o = [wallpaper(k, uid="lk")]
    o.append(text(SW / 2, SH / 2 - 150, "11:04", "clock", c["text"], anchor="middle"))
    o.append(text(SW / 2, SH / 2 - 88, "12월 7일 월요일", "body", c["textSub"], anchor="middle", size=14))
    o.append(lock_ring(k, SW / 2, SH / 2 + 20, state))
    o.append(text(SW / 2 - 60, SH - 48, "78% · 배터리", "small", c["textSub"], anchor="middle"))
    o.append(text(SW / 2 + 60, SH - 48, "한/영: 한", "small", c["textSub"], anchor="middle"))
    return "".join(o)


def lock_states(k):
    c = k.c
    o = [rect(0, 0, SW, 300, c["window"])]
    o.append(text(48, 28, "잠금 화면 상태 — i3lock-color 표시기", "title", c["text"]))
    for i, st in enumerate(("idle", "typing", "verifying", "wrong", "caps")):
        cx = 48 + 120 + i * 236
        o.append(lock_ring(k, cx, 150, st))
        o.append(text(cx, 250, st, "caption", c["textSub"], anchor="middle"))
    return "".join(o)


PLY_BG = TOK["themes"]["azure"]["dark"]["wall"]


def plymouth_frame(kind, w=SW, h=SH):
    k = Kit("dark")
    c = k.c
    o = [f'<rect width="{w}" height="{h}" fill="{PLY_BG}"/>']
    cx, cy = w / 2, h / 2
    o.append(logo(cx - 48, cy - 48 - 24, 96, "gradient"))
    msg = {"boot": "", "boot-status": "시스템을 준비하는 중 · Esc: 자세히", "shutdown": "안전하게 종료하는 중", "reboot": "다시 시작하는 중",
           "fsck": "저장장치를 확인하는 중", "password": "", "error": ""}[kind]
    if msg:
        o.append(text(cx, cy + 48, msg, "body", c["textSub"], anchor="middle", size=14))
    if kind == "fsck":
        o.append(k.progress(cx - 120, cy + 84, 240, 0.42, thin=True)[0])
        o.append(text(cx, cy + 96, "42% · fsck가 보낸 실제 진행률일 때만", "caption", c["textSub"], anchor="middle"))
    if kind == "password":
        o.append(text(cx, cy + 44, "디스크 암호화 해제 — nvme0n1p3", "body", c["text"], anchor="middle", size=14))
        o.append(rect(cx - 140, cy + 76, 280, 40, c["surface"], c["focus"], 8))
        for i in range(6):
            o.append(f'<circle cx="{cx - 116 + i * 16}" cy="{cy + 96}" r="4" fill="{c["text"]}"/>')
        o.append(text(cx, cy + 128, "Enter로 확인", "caption", c["textSub"], anchor="middle"))
    if kind == "error":
        o.append(text(cx, cy + 44, "시스템을 시작하지 못했습니다", "subtitle", c["text"], anchor="middle", size=15))
        o.append(text(cx, cy + 70, "Esc를 누르면 자세한 기록이 보입니다 · 복구 모드는 GRUB 메뉴에서", "body", c["textSub"], anchor="middle"))
    return "".join(o)


def plymouth_sheet():
    k = Kit("dark")
    c = k.c
    fw, fh = 560, 350
    kinds = [("boot", "부팅 — 기본(문구 없음)"), ("boot-status", "부팅 — 상태 문구(실제 이벤트만)"), ("password", "디스크 암호 입력"),
             ("fsck", "저장장치 검사 — 실제 진행률"), ("shutdown", "종료"), ("error", "시작 실패")]
    W2 = 64 + 2 * (fw + 32) + 32
    H2 = 120 + 3 * (fh + 56)
    o = [rect(0, 0, W2, H2, c["window"]), text(64, 40, "Plymouth — 부팅 · 종료", "pageTitle", c["text"], size=28, weight=700),
         text(64, 80, "가짜 진행률 · 강제 지연 · 시계 애니메이션 없음. 로고와 실제 상태 문구만.", "body", c["textSub"])]
    for i, (kd, lab) in enumerate(kinds):
        x = 64 + (i % 2) * (fw + 32)
        y = 120 + (i // 2) * (fh + 56)
        o.append(f'<g transform="translate({x} {y}) scale({fw / SW})">{plymouth_frame(kd)}</g>')
        o.append(rect(x, y, fw, fh, "none", c["border"], 0))
        o.append(text(x, y + fh + 10, lab, "small", c["textSub"]))
    return svg_doc(W2, H2, "".join(o), None, "Kokage Plymouth")


# ---------------------------------------------------------------- 설치 화면 (Qt 설치 프로그램 — Calamares 브랜딩 또는 자체)
STEPS = ["시작", "언어 · 키보드", "디스크", "계정", "확인", "설치", "완료"]


def installer_shell(k, step, body):
    c = k.c
    o = [wallpaper(k, uid="in")]
    wsvg, (bx, by, bw, bh) = k.window(80, 50, SW - 160, SH - 100, "Kokage OS 설치", True, None)
    o.append(wsvg)
    # 단계 사이드바 — Kk::Sidebar의 단계 변형(번호 + 상태)
    o.append(rect(bx, by, 240, bh - 11, c["window"]) + line(bx + 239, by, bx + 239, by + bh - 11, c["line"]))
    o.append(logo(bx + 24, by + 24, 32, "gradient" if k.mode == "dark" else "#5195E1"))
    o.append(text(bx + 66, by + 30, "Kokage OS", "subtitle", c["text"]))
    for i, st in enumerate(STEPS):
        sy = by + 88 + i * 44
        done, cur = i < step, i == step
        if cur:
            o.append(rect(bx + 12, sy, 216, 36, c["selection"], None, 8) + rect(bx + 12, sy + 8, 3, 20, c["accentDeco"], None, 1.5))
        col = c["accent"] if (done or cur) else c["strokeStrong"]
        o.append(f'<circle cx="{bx + 40}" cy="{sy + 18}" r="11" fill="{col if done else "none"}" stroke="{col}" stroke-width="1.5"/>')
        if done:
            o.append(f'<path d="M{bx + 35} {sy + 18}l3.5 3.5 6-6.5" fill="none" stroke="{c["onAccent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            o.append(text(bx + 40, sy + 8, str(i + 1), "caption", c["text"] if cur else c["textSub"], anchor="middle", weight=600))
        o.append(text(bx + 62, sy + 8, st, "label", c["text"] if (cur or done) else c["textSub"], weight=600 if cur else 500))
    o.append(body(bx + 240, by, bw - 240, bh - 11))
    return "".join(o)


def footer(k, x, y, w, back=True, nxt="다음", nxt_var="primary", extra=None, busy=False):
    c = k.c
    o = [line(x, y, x + w, y, c["line"])]
    rx = x + w - 24
    st = "busy" if busy else "default"
    _, bw, _ = k.button(0, 0, nxt, nxt_var, st)
    rx -= bw
    o.append(k.button(rx, y + 16, nxt, nxt_var, st)[0])
    if back:
        o.append(k.button(rx - 8 - 72, y + 16, "이전", "secondary")[0])
    if extra:
        o.append(k.button(x + 24, y + 16, extra, "subtle")[0])
    return "".join(o)


def installer_welcome(k):
    c = k.c

    def body(x, y, w, h):
        o = []
        cx = x + w / 2
        o.append(logo(cx - 48, y + 90, 96, "gradient" if k.mode == "dark" else "#5195E1"))
        o.append(text(cx, y + 210, "코카게에 오신 것을 환영합니다", "display", c["text"], anchor="middle", size=28, weight=700))
        o.append(text(cx, y + 252, "배터리를 아끼는 가벼운 Debian 데스크톱입니다. 지금 설치하거나, 설치 없이 먼저 써 볼 수 있습니다.", "body", c["textSub"], anchor="middle"))
        o.append(text(cx - 150, y + 304, "언어", "small", c["textSub"], weight=500))
        o.append(k.dropdown(cx - 150, y + 328, 300, "한국어")[0])
        bw1 = k.button(0, 0, "설치 없이 써 보기", "secondary", size="lg")[1]
        bw2 = k.button(0, 0, "설치 시작", "primary", size="lg")[1]
        bx = cx - (bw1 + bw2 + 12) / 2
        o.append(k.button(bx, y + 396, "설치 없이 써 보기", "secondary", size="lg")[0])
        o.append(k.button(bx + bw1 + 12, y + 396, "설치 시작", "primary", size="lg")[0])
        o.append(k.message(x + 48, y + h - 92, w - 96, "info", "AC 전원에 연결하세요", "설치 중 배터리가 꺼지면 시스템이 손상될 수 있습니다 · 지금 78%")[0])
        return "".join(o)
    return installer_shell(k, 0, body)


def installer_disk(k):
    c = k.c

    def body(x, y, w, h):
        o = [text(x + 32, y + 28, "어디에 설치할까요?", "pageTitle", c["text"]),
             text(x + 32, y + 60, "디스크를 고르고 설치 방법을 정하세요. 다음 단계에서 한 번 더 확인합니다.", "body", c["textSub"])]
        o.append(text(x + 32, y + 100, "디스크", "small", c["textSub"], weight=500))
        o.append(k.dropdown(x + 32, y + 124, 420, "Samsung NVMe 512 GB (nvme0n1)")[0])
        o.append(text(x + 32, y + 172, "지금 디스크 구성", "small", c["textSub"], weight=500))
        o.append(k.stacked_bar(x + 32, y + 196, w - 64, [("EFI", 0.3, "300 MB"), ("Windows", 210, "210 GB"), ("복구", 1, "1 GB")], 476.9, h=14)[0])
        cards = [("지우고 설치", "디스크 전체를 Kokage OS로 씁니다. 모든 데이터가 지워집니다.", "selected", "danger", "지움"),
                 ("Windows 옆에 설치", "빈 공간 265 GB에 설치하고 부팅 때 고릅니다.", "default", "accent", "권장"),
                 ("직접 나누기", "파티션을 직접 만들고 마운트 위치를 정합니다.", "default", "neutral", "고급")]
        cw_ = (w - 64 - 24) / 3
        for i, (t1, t2, st, tk, tl) in enumerate(cards):
            bx = x + 32 + i * (cw_ + 12)
            by = y + 256
            words = t2.split(" ")
            l1, l2 = [], []
            for wd in words:
                (l1 if tw(" ".join(l1 + [wd]), 12) < cw_ - 32 and not l2 else l2).append(wd)
            b = (k.radio(bx + 16, by + 16, "", st == "selected")[0] + text(bx + 42, by + 16, t1, "bodyStrong", c["text"]) +
                 k.tag(bx + 16, by + 48, tl, tk)[0] + text(bx + 16, by + 76, " ".join(l1), "small", c["textSub"]) +
                 text(bx + 16, by + 94, " ".join(l2), "small", c["textSub"]))
            o.append(k.card(bx, by, cw_, 128, state="selected" if st == "selected" else "default", body=b, check=False)[0])
        o.append(k.message(x + 32, y + 400, w - 64, "danger", "nvme0n1의 Windows · 복구 파티션이 모두 지워집니다", "되돌릴 수 없습니다 · 다음 단계의 확인 창에서 디스크 이름을 다시 확인합니다")[0])
        o.append(footer(k, x, y + h - 64, w, nxt="다음", extra="디스크 다시 읽기"))
        return "".join(o)
    return installer_shell(k, 2, body)


def installer_confirm(k):
    """확인 단계 위에 위험 확인창(confirmDialog destructive) — 같은 컴포넌트."""
    c = k.c

    def body(x, y, w, h):
        o = [text(x + 32, y + 28, "설치 전에 확인하세요", "pageTitle", c["text"])]
        o.append(k.properties(x + 32, y + 80, w - 64, [("디스크", "Samsung NVMe 512 GB (nvme0n1)"), ("방법", ("지우고 설치", "지움", "danger")),
                                                      ("파티션", "EFI 512 MB · 루트 ext4 475 GB · 스왑 없음(zram)"), ("언어 · 키보드", "한국어 · 한국어(101/104 호환)"),
                                                      ("계정", "정세진 (sejin) · 관리자"), ("시간대", "Asia/Seoul")], key_w=150)[0])
        o.append(footer(k, x, y + h - 64, w, nxt="설치", nxt_var="danger"))
        return "".join(o)
    base = installer_shell(k, 4, body)
    dlg = k.dialog(SW / 2 - 220 + 120, 210, "destructive", "nvme0n1을 지우고 설치할까요?",
                   "Windows와 복구 파티션을 포함해 512 GB 전체가 지워집니다.\n설치를 시작하면 되돌릴 수 없습니다.",
                   [("취소", "secondary", "focus"), ("지우고 설치", "danger", None)], app="Kokage OS 설치")[0]
    return base + dlg


def installer_progress(k):
    c = k.c

    def body(x, y, w, h):
        o = [text(x + 32, y + 28, "설치하는 중", "pageTitle", c["text"]),
             text(x + 32, y + 60, "다 끝날 때까지 전원을 끄지 마세요. 그동안 이 화면을 닫지 않아도 됩니다.", "body", c["textSub"])]
        o.append(k.progress(x + 32, y + 104, w - 64, 0.46, "패키지 설치 (412 / 896)", "약 6분 남음")[0])
        steps = [("파티션 만들기", "done"), ("파일 복사", "done"), ("패키지 설치", "now"), ("부트로더 설치", "wait"), ("사용자 설정", "wait"), ("정리", "wait")]
        for i, (t, st) in enumerate(steps):
            sy = y + 164 + i * 40
            if st == "done":
                o.append(icon("success", x + 32, sy + 2, 18, c["success"], 1.8))
            elif st == "now":
                o.append(k._spinner(x + 33, sy + 3, 16, c["accentDeco"]))
            else:
                o.append(f'<circle cx="{x + 41}" cy="{sy + 11}" r="7.5" fill="none" stroke="{c["strokeStrong"]}" stroke-width="1.5"/>')
            o.append(text(x + 62, sy + 1, t, "body", c["text"] if st != "wait" else c["textSub"], weight=600 if st == "now" else 400))
            o.append(text(x + w - 32, sy + 1, {"done": "완료", "now": "진행 중", "wait": "대기"}[st], "small", c["textSub"], anchor="end"))
        o.append(k.card(x + 32, y + 420, w - 64, 100, body=
                        text(x + 48, y + 432, "자세한 기록", "small", c["textSub"], weight=500) +
                        text(x + 48, y + 456, "Unpacking firefox-esr (128.6.0esr-1~deb13u1) ...", "small", c["text"], mono=True, size=12) +
                        text(x + 48, y + 476, "Setting up fonts-pretendard (1.3.9-2) ...", "small", c["text"], mono=True, size=12))[0])
        o.append(footer(k, x, y + h - 64, w, back=False, nxt="설치 중", nxt_var="primary", busy=True))
        return "".join(o)
    return installer_shell(k, 5, body)


def installer_done(k):
    c = k.c

    def body(x, y, w, h):
        cx = x + w / 2
        o = [f'<circle cx="{cx}" cy="{y + 150}" r="40" fill="{c["successBg"]}"/>', icon("success", cx - 24, y + 126, 48, c["success"], 1.6),
             text(cx, y + 220, "설치를 마쳤습니다", "display", c["text"], anchor="middle", size=28, weight=700),
             text(cx, y + 262, "설치 USB를 뺀 뒤 다시 시작하세요. 처음 로그인하면 업데이트를 확인합니다.", "body", c["textSub"], anchor="middle")]
        bw1 = k.button(0, 0, "계속 써 보기", "secondary", size="lg")[1]
        bw2 = k.button(0, 0, "지금 다시 시작", "primary", size="lg")[1]
        bx = cx - (bw1 + bw2 + 12) / 2
        o.append(k.button(bx, y + 312, "계속 써 보기", "secondary", size="lg")[0])
        o.append(k.button(bx + bw1 + 12, y + 312, "지금 다시 시작", "primary", size="lg")[0])
        o.append(k.properties(cx - 180, y + 400, 360, [("설치 시간", "8분 41초"), ("설치 크기", "6.2 GB"), ("로그", "/var/log/installer")], key_w=120)[0])
        return "".join(o)
    return installer_shell(k, 6, body)


def di_banner():
    """Debian 설치 프로그램(그래픽 d-i) 배너 800×75 — 현재 ISO의 설치 경로용."""
    k = Kit("dark")
    c = k.c
    o = [f'<rect width="800" height="75" fill="{c["window"]}"/>', line(0, 74, 800, 74, c["border"]),
         logo(24, 17, 40, "gradient"), text(76, 16, "Kokage OS", "title", c["text"], size=18, weight=700),
         text(76, 40, "설치 · Debian 13 기반", "small", c["textSub"])]
    return svg_doc(800, 75, "".join(o), None, "Kokage d-i banner")


def build_system():
    for mode in ("dark", "light"):
        k = Kit(mode)
        write(f"design/system/login-{mode}.svg", svg_doc(SW, SH, screen_login(k), None, f"LightDM 로그인 ({mode})"))
        write(f"design/system/lock-{mode}.svg", svg_doc(SW, SH, screen_lock(k), None, f"잠금 화면 ({mode})"))
        write(f"design/system/lock-states-{mode}.svg", svg_doc(SW, 300, lock_states(k), None, f"잠금 상태 ({mode})"))
    k = Kit("dark")
    write("design/system/login-error-dark.svg", svg_doc(SW, SH, screen_login(k, "error"), None, "LightDM 로그인 오류"))
    write("design/system/plymouth.svg", plymouth_sheet())
    write("design/system/plymouth-boot-1280x800.svg", svg_doc(SW, SH, plymouth_frame("boot"), None, "Plymouth boot"))
    for name, fn in (("welcome", installer_welcome), ("disk", installer_disk), ("confirm", installer_confirm),
                     ("progress", installer_progress), ("done", installer_done)):
        write(f"design/system/installer-{name}-dark.svg", svg_doc(SW, SH, fn(k), None, f"설치 — {name}"))
    write("design/system/installer-welcome-light.svg", svg_doc(SW, SH, installer_welcome(Kit("light")), None, "설치 — welcome (light)"))
    write("design/system/d-i-banner.svg", di_banner())



# ======================================================================= 재사용 추적 · 문서 · 토큰 내보내기
METHOD_TO_COMPONENT = {
    "button": "button", "icon_button": "iconButton", "segmented": "segmented", "field": "textField", "search": "searchField",
    "checkbox": "checkbox", "radio": "radio", "switch": "switch", "dropdown": "dropdown", "slider": "slider",
    "sidebar": "sidebar", "tabs": "tabs", "menu": "menu", "breadcrumb": "toolbar", "card": "card", "stat": "card",
    "message": "infoArea", "properties": "infoArea", "tag": "tag", "table": "table", "list_rows": "list", "tree": "tree",
    "line_chart": "chart", "sparkline": "chart", "stacked_bar": "chart", "progress": "progress", "scrollbar": "scrollbar",
    "tooltip": "tooltip", "state_view": "stateView", "state_inline": "stateView", "skeleton_rows": "stateView",
    "window": "windowFrame", "setting_row": "settingRow(패턴)",
}


class TrackingKit(Kit):
    """어떤 컴포넌트가 쓰였는지 기록한다 — 화면이 공통 컴포넌트만 쓰는지 확인용."""

    def __init__(self, mode):
        super().__init__(mode)
        self.used = set()

    def __getattribute__(self, name):
        attr = object.__getattribute__(self, name)
        if name in METHOD_TO_COMPONENT and callable(attr):
            object.__getattribute__(self, "used").add(METHOD_TO_COMPONENT[name])
        if name == "dialog":
            def wrap(x, y, kind, *a, **kw):
                object.__getattribute__(self, "used").add({"confirm": "confirmDialog", "destructive": "confirmDialog",
                                                           "error": "errorDialog", "permission": "permissionDialog"}[kind])
                return attr(x, y, kind, *a, **kw)
            return wrap
        return attr


def reuse_matrix():
    rows = []
    screens = [(n, f) for n, f in SCREENS] + [("installer-disk", installer_disk), ("installer-confirm", installer_confirm),
                                               ("installer-progress", installer_progress), ("login", screen_login)]
    for name, fn in screens:
        k = TrackingKit("dark")
        fn(k)
        if name in dict(SCREENS):
            k.used.add("appShell")
        rows.append((name, sorted(k.used)))
    return rows


def md_escape(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def components_readme():
    o = ["# Kokage UI Kit — 컴포넌트 규격", "",
         "> `design/tools/build_ui.py`가 `components.json`에서 자동 생성한다. 이 파일을 직접 고치지 않는다.", "",
         "Qt 6 Widgets 기반 공통 UI Kit(Codex 구현)의 시각 · 동작 규격이다. 값은 `design/tokens/kokage-tokens.json`의 토큰 이름으로 적고,",
         "모드별로 풀어 쓴 값은 `design/tokens/kokage-ui-tokens.json`에 있다. 구현 방식(스타일 훅 · 공통 위젯)은 [`../UI_KIT.md`](../UI_KIT.md).", "",
         "## 상태별 예시", "", "| 묶음 | 라이트 | 다크 |", "|---|---|---|"]
    for name, _ in SHEETS:
        o.append(f"| {name} | [보기](sheets/{name}-light.svg) | [보기](sheets/{name}-dark.svg) |")
    o += ["", "## 대표 화면의 컴포넌트 재사용", "",
          "아래 표는 화면을 그릴 때 실제로 호출된 컴포넌트를 자동 집계한 것이다. 화면 전용 컴포넌트는 없다.", "",
          "| 화면 | 쓰인 컴포넌트 |", "|---|---|"]
    for name, used in reuse_matrix():
        o.append(f"| {name} | {', '.join(used)} |")
    groups = {}
    for c in SPEC["components"]:
        groups.setdefault(c["group"], []).append(c)
    gname = {"actions": "동작", "inputs": "입력", "selection": "선택", "navigation": "내비게이션", "containers": "그릇 · 정보",
             "data": "데이터", "feedback": "피드백", "dialogs": "대화상자", "states": "상태 화면", "shell": "창 · 셸"}
    o += ["", "## 목록", ""]
    for g, items in groups.items():
        o.append(f"- **{gname.get(g, g)}**: " + ", ".join(f"[{c['ko']}](#{c['id'].lower()})" for c in items))
    for g, items in groups.items():
        o += ["", f"## {gname.get(g, g)}"]
        for c in items:
            q = c["qt"]
            o += ["", f'<a id="{c["id"].lower()}"></a>', f"### {c['ko']} · `{c['id']}`", ""]
            o.append(f"- **Qt**: `{q['class']}` — 구현: {'스타일(KokageStyle)' if q['impl'].startswith('style') else ('공통 위젯' if q['impl'] == 'widget' else q['impl'])}"
                     + (f" · 위젯 `{q['widget']}`" if q.get("widget") else "")
                     + (f" · 훅 {', '.join('`' + h + '`' for h in q['hooks'])}" if q.get("hooks") else ""))
            if q.get("properties"):
                o.append("- **속성**: " + ", ".join(f"`{k}`={v}" for k, v in q["properties"].items()))
            if q.get("why"):
                o.append(f"- **이유**: {q['why']}")
            o.append("- **구성**: " + " / ".join(c["anatomy"]))
            o.append("- **치수**: " + " · ".join(f"{k} {v}" for k, v in c["metrics"].items()))
            if c.get("variants"):
                o += ["", "| 변형 | 설명 |", "|---|---|"] + [f"| `{k}` | {md_escape(v)} |" for k, v in c["variants"].items()]
            st = c["states"]
            o += ["", "| 상태 | 값 |", "|---|---|"]
            for k, v in st.items():
                if isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()):
                    for k2, v2 in v.items():
                        o.append(f"| `{k}.{k2}` | " + md_escape(", ".join(f"{a}: {b}" for a, b in v2.items())) + " |")
                elif isinstance(v, dict):
                    o.append(f"| `{k}` | " + md_escape(", ".join(f"{a}: {b}" for a, b in v.items()) or "기본") + " |")
                else:
                    o.append(f"| `{k}` | {md_escape(v)} |")
            if c["behavior"]:
                o += ["", "동작"] + [f"- {b}" for b in c["behavior"]]
            if c["a11y"]:
                o += ["", "접근성"] + [f"- {b}" for b in c["a11y"]]
            dd = [f"- 할 것: {d}" for d in c["do"]] + [f"- 하지 않을 것: {d}" for d in c["dont"]]
            if dd:
                o += [""] + dd
    return "\n".join(o)


def flat_tokens():
    out = {"$note": "build_ui.py 생성. 모드별로 풀어 쓴 값 — Codex의 코드 생성(예: kokage_tokens.h) 입력용. 원본은 kokage-tokens.json.",
           "version": TOK["version"], "type": TOK["type"], "radius": TOK["radius"], "line": TOK["line"], "size": TOK["size"],
           "space": TOK["space"], "motion": TOK["motion"], "qtPalette": TOK["qtPalette"], "modes": {}}
    for mode in ("light", "dark"):
        c = dict(TOK["themes"]["azure"][mode])
        pal = {role: c[tok] for role, tok in TOK["qtPalette"]["map"].items()}
        dis = {role: c[tok] for role, tok in TOK["qtPalette"]["disabled"].items()}
        out["modes"][mode] = {"color": c, "qpalette": {"active": pal, "disabled": dis}}
    return json.dumps(out, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    build_sheets()
    build_screens()
    build_system()
    write("design/components/README.md", components_readme())
    write("design/tokens/kokage-ui-tokens.json", flat_tokens())
    print(len(WRITTEN), "files")
