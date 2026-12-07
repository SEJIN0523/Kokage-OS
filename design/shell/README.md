# 셸 — 트레이 · 런처 · 알림 · 입력기

LXQt + KWin X11 셸 구성 요소. 모두 기존 토큰 · 컴포넌트(`../components/components.json`)를 재사용하며,
LXQt 기본 구성 요소를 **설정 · 테마 · 아이콘으로** 바꾸는 범위다(새 상주 프로세스 없음). 구현 · 검증은 Codex.

| 시안 | 라이트 | 다크 |
|---|---|---|
| 런처 — 기본(즐겨찾기) | [보기](launcher-default-light.svg) | [보기](launcher-default-dark.svg) |
| 런처 — 검색 결과 | [보기](launcher-search-light.svg) | [보기](launcher-search-dark.svg) |
| 런처 — 결과 없음 | [보기](launcher-empty-light.svg) | [보기](launcher-empty-dark.svg) |
| 알림 — 바탕화면 위 | [보기](notifications-light.svg) | [보기](notifications-dark.svg) |
| 알림 상태 · 미확인 목록 · 방해 금지 | [보기](notification-states-light.svg) | [보기](notification-states-dark.svg) |
| 입력기 후보 창 · 입력 상태 | [보기](input-method-light.svg) | [보기](input-method-dark.svg) |
| 트레이 상태 아이콘 전체 | [보기](../icons/sheets/status-light.svg) | [보기](../icons/sheets/status-dark.svg) |

## 1. 트레이 상태 아이콘 — `themes/icons/Kokage-Azure-*/16x16/status/`

- 24 격자, 선 1.8~2, 둥근 끝, 한 색(iconBase). 16px이 기준이며 디렉터리 범위 16~48(Scalable)로 배율에 대응.
- **단계는 흐림(32% 불투명도)과 모양으로 함께 표시** — 색만으로 구분하지 않음. 배터리 20% 이하 warning, 10% 이하 danger 채움.
- 충전 중 번개는 accentDeco + 위쪽 띠 색 테두리(겹침 분리). 위쪽 띠 색이 모드마다 다르므로 라이트/다크 테마에 각각 들어 있다.
- 묶음: Wi-Fi 5단계 + 끊김 · 연결 중, 유선 3상태, 오프라인 · 오류 · VPN · 비행기 모드, 소리 4단계 + 음소거, 마이크 4상태, 블루투스 3상태,
  배터리 0~100%(10% 단위) × 충전 여부 + full/good/low/caution/empty/missing, AC, 전원 모드 3종, 밝기, 알림 3상태, 업데이트 2종,
  입력기(한/A), 시스템 동작 5종 — 약 120개 이름(별칭 포함).
- 이름: freedesktop 규격 + upower(`battery-good-charging-symbolic` 등) + Breeze 단계(`battery-070-charging`) + NetworkManager 계열(`nm-signal-75`) + blueman 이름을 별칭으로 함께 둔다.
  `-symbolic` 접미사는 규격의 대체 규칙(접미사를 떼며 찾기)으로 찾히므로 따로 만들지 않았다.

Codex 확인: nm-tray · lxqt-powermanagement · lxqt-panel 볼륨 · blueman · fcitx5가 **실제로 요청하는 이름**을 Debian 13에서 확인하고
(`QT_LOGGING_RULES="qt.gui.icon.loader=true"` 또는 아이콘 테마 디렉터리 접근 추적), 빠진 이름은 알려 주면 별칭을 추가한다.
lxqt-powermanagement의 "내장 아이콘(퍼센트가 그려진 원/배터리)"과 "테마 아이콘" 중 **테마 아이콘** 사용을 권장(모양 통일).

## 2. 앱 런처 — lxqt-panel **fancymenu**

fancymenu의 기본 구조(위 검색, 왼쪽 앱 목록, 오른쪽 범주, 즐겨찾기 범주)를 그대로 쓰고 모양만 맞춘다.

| 요소 | 규격 |
|---|---|
| 팝업 | 640 × 520, surfaceRaised, 1px border, 반경 12, 위쪽 띠 '코카게' 칩 아래 4px |
| 검색창 | searchField 규격, 열리면 바로 포커스 |
| 앱 행 | 44: 앱 타일 28 + 이름 bodyStrong + 설명 small. 선택 = selection |
| 범주 | 36: 선택 = selection + 3px 막대 (sidebar 규격) |
| 아래 줄 | 사용자 + 잠금 · 로그아웃 · 절전 · 전원 (iconButton) |
| 검색 결과 | 앱 + 설정 페이지(Control Center 항목은 .desktop로 노출), 결과 없음 = stateView.empty compact |

Codex 확인: fancymenu 버전(Debian 13 LXQt 2.1)의 QSS 객체 이름, 아래 줄 단추 지원 여부(없으면 '나가기' 범주 또는 메뉴 항목으로 대체),
메뉴 파일(`lxqt-applications.menu`)에서 설정 페이지 노출 방식. Super 키 열기는 lxqt-globalkeys.

## 3. 알림 — lxqt-notificationd

규격은 `components.json`의 `notification`. QSS는 `themes/lxqt/*/lxqt-notificationd.qss`(v1)를 이 규격으로 맞춘다.

- 위치: 오른쪽 위, 위쪽 띠 아래 8px, 쌓을 때 간격 8, 최대 3개.
- 종류: 일반(5초) · 동작 2개 · 진행(같은 알림 갱신) · **긴급(critical)** — 닫을 때까지 유지, 왼쪽 3px danger 막대 + danger 아이콘.
- 방해 금지: lxqt-notificationd의 Do Not Disturb(트레이 메뉴) — 긴급만 팝업, 트레이 아이콘 `notifications-disabled`.
- 미확인 목록: lxqt-notificationd 'Unattended Notifications' 기능에 맞춘 시안. 목록 팝업의 구조가 다르면 색 · 글꼴만 맞춘다.
- 자체 앱(Control Center 등)은 알림을 직접 그리지 않고 `org.freedesktop.Notifications`로 보낸다.

## 4. 입력기 — Fcitx5

| 항목 | 규격 |
|---|---|
| 한글 조합 | 앱 안에서 조합(preedit inline), 밑줄 + selection 바탕. 후보 창은 한자 변환 등 후보가 있을 때만 |
| 후보 창 | surfaceRaised, 1px border, 반경 8. 번호 caption textSub + 글자 15px. 선택 = accent 바탕 + onAccent |
| 가로/세로 | 기본 가로, 설정으로 세로 목록 |
| 입력기 바꿈 | 커서 옆 1초 표시 "한국어 · 한글" / "영어 · 키보드" (Fcitx5 ShowInputMethodInformation) |
| 트레이 | `fcitx-hangul`(한, 채움) / `input-keyboard`(A, 테두리) |
| 글꼴 | `classicui.conf` Font="Pretendard Variable 11" — 한자는 Noto Sans CJK KR로 폴백 |

구현 파일: `themes/fcitx5/Kokage-Azure-{Light,Dark}/theme.conf` + `panel.svg` · `highlight.svg` · `prev.svg` · `next.svg` · 메뉴용 SVG.
설치 `/usr/share/fcitx5/themes/`, 기본값 `~/.config/fcitx5/conf/classicui.conf`의 `Theme=Kokage-Azure-Dark`, `UseDarkTheme`가 있으면 라이트/다크 자동 전환.
SVG 이미지는 gdk-pixbuf SVG 로더(`librsvg2-common`, PR #10 패키지 목록에 있음)가 필요하다. 키 이름은 Debian 13 Fcitx5 기본 테마와 대조할 것.
