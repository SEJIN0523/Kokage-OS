# Kokage OS 최종 GUI 개편 — Codex 인계 문서

Lenovo IdeaPad Slim 3 15AHP10 OLED에서 Live USB로 확인한 피드백과 추가 요구사항(테마 · 업데이트 화면)을 반영한 **SSD 설치 전 마지막 대규모 GUI 개편**이다. 이후 GUI는 설치된 Kokage를 업데이트하며 고친다. main 병합 · 공개 Release는 사용자 승인 전까지 하지 않는다.

## 1. 후보

| 항목 | 값 |
|---|---|
| 소스 | 브랜치 `feat/gui-v1-final` (기반: PR #16 `feat/personal-v1-rc` `87e84e7`, Codex 백엔드 포함) |
| 후보 ISO를 만든 방법 | `gui-review.yml` refine: 검증된 RC 전체 빌드 ISO(`6c2d9b5`, Actions 47837845814)의 패키지 · 커널 · 설치기를 그대로 쓰고 rootfs의 GUI 파일 · native 바이너리만 다시 만듦. 패키지 목록은 바이트 단위로 같다(`cmp package-sizes.tsv`). |
| 후보 ISO를 만든 커밋 | `efc0414e5da51178bffb1aa82152f7342fd4041a` |
| 후보 ISO 아티팩트 | `kokage-iso-efc0414e5da51178bffb1aa82152f7342fd4041a` — [Actions 47885895061](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47885895061), 1,777,008,981 bytes(zip), **2026-12-14 18:09 UTC 만료** (같은 실행에 `kokage-build-…` · `kokage-fixture-…`도 있어 다음 정제의 기반으로 쓸 수 있다) |
| ISO SHA-256 | `aa9efa8be05a912e4ce061d1982ea9cddc6421c8075ac0c48ad06ad6f3b4d1fa  kokage-amd64.iso` |
| native SHA-256 (rootfs 안) | `kokage-control` `b5967e3c…42bc8` · `kokage-capture` `4aa5e805…334c4` · `kokage-snap` `0ee43b04…2c5e` · `libkokage.so` `a9de286e…708d` (전체 값은 refine 로그 `native-sha256.txt`) |
| 보존 | PR #10 · #15 · #16, RC ISO와 이전 검증 ISO는 건드리지 않았다 |

다음 전체 빌드(`iso.yml`)도 같은 결과를 내도록 `scripts/build-in-debian.sh`에 도구 빌드(`scripts/build-tools.sh`)를 넣었다. 정제된 ISO 아티팩트는 7일 보존하고 CI 고정 자료(fixture)를 함께 올려, RC 아티팩트가 만료된 뒤에도 그 ISO를 기반으로 다시 정제할 수 있다.

## 2. 바뀐 것

### 작업 표시줄 (요구 §2)
- 위 상태 표시줄 + 아래 도크 → **아래 전체 너비 작업 표시줄 하나**(48px). 왼쪽부터 시작 · 고정 앱 · 실행 중 앱, 오른쪽 트레이(입력기 한/A · Wi-Fi · 배터리 · 알림 목록 · 그 밖의 StatusNotifier) · Bluetooth · 음량 · 시계(시각/날짜 두 줄) · 바탕화면 보기.
- **고정 앱 중복 없음**: 고정 앱이 실행되면 작업 단추를 숨기고 고정 아이콘 아래에 실행 표시(점), 활성 창이면 긴 강조 막대와 바탕을 그린다. 고정 아이콘 왼쪽 클릭 = 창 올리기/내리기(창이 여럿이면 목록), 가운데 클릭 = 새 창. 고정하지 않은 앱은 LXQt 작업 단추 그대로. 구현은 Kokage Qt 스타일 안(lxqt-panel 프로세스, `native/kokage-style/taskbar.h`) — 새 프로그램 · 상주 프로세스 없음.
- 기존 사용자의 위 띠 + 도크 배치는 `kokage-azure`가 고정 앱 순서를 지키며 한 번 옮긴다(사용자가 직접 만든 배치는 그대로).
- 알림은 오른쪽 아래(작업 표시줄 위)로, 놓친 알림 목록은 lxqt-notificationd의 트레이 아이콘.
- 크기 · 위치 · 자동 숨김 · 아이콘 크기 · 간격: 개인화 페이지에 **`kokage-taskbar` 백엔드 슬롯**(BACKENDS.md §3). 백엔드가 없으면 현재 값을 읽기 전용으로만 보인다.

### 크기와 비율 (요구 §3)
- 글자 13→14px(본문 · 단추 · 메뉴), 작은 글자 12→13, 페이지 제목 20→22. 컨트롤 32→36, 목록 행 36→40, 메뉴 행 32→34, 표 행 24→28, 제목줄 단추 Breeze 작게 → 보통, 터미널 10→11pt.
- 작업 표시줄: 앱 아이콘 28, 트레이 20(같은 패널에서 Kokage 스타일이 줄여 그림), 단추 폭 44/34.
- 앱 타일 아이콘: 옅은 강조색 바탕 + 글리프 2.6배(전체의 65%). 25px 이상은 타일, 24px 이하(메뉴)는 선 아이콘.
- 첫 로그인 기본 배율: 배율을 고른 적 없으면 패널의 실제 크기(EDID mm)로 고른다 — 15.3형 1920×1200(약 148dpi) → 150%, 약 168–199dpi → 175%, 200dpi 이상 → 200%. 175% 선택지를 추가했다.

### 실시간 테마 (요구 §4 · 추가 §4)
- 모든 Kokage 스타일 Qt 앱이 `~/.config/kokage`를 감시(inotify 한 개, 타이머 · 프로세스 없음)하고 `azure.json`의 테마 · 밝기가 바뀌면 그 패밀리의 정확한 팔레트와 아이콘 테마로 바꾼다. 앱을 닫거나 다시 시작하지 않는다.
- `kokage-azure`는 KDE 설정 변경 알림(`org.kde.kconfig.notify` /kdeglobals, /kwriterc)과 KGlobalSettings 신호, `fcitx5-remote -r`을 보내 KWin 제목줄 · KDE 앱 · 입력기도 따라오게 한다.
- 제약: KWrite 편집 영역 색, QTerminal 글자 색, Firefox 등 GTK 앱은 다시 열어야 바뀐다.

### 테마 패밀리 7종 (추가 §1–3)
- Azure(대표) · 사쿠라 · 숲 · 안개 · 노을 · 모노 · 히요리 헤리티지, 모두 라이트/다크.
- 원본: `design/tokens/kokage-theme-families.json`(강조색 · 중립 색상 · 채도). `scripts/generate-themes.py`가 Azure 토큰의 명도 구조를 그대로 두고 OKLCH 색상 · 채도만 바꿔 모든 토큰을 만들고 대비 규칙(본문 7:1, 보조 글자 · 링크 4.5:1, 강조색 위 글자 4.5:1, 포커스 3:1 등)을 검사한다 — 14개 조합 모두 PASS.
- 이미지에는 패밀리별 LXQt 테마 · 팔레트, KDE 색 구성(KWin 제목줄), 아이콘 테마(바뀐 파일만, Azure 상속), 입력기 · 터미널 · KWrite 편집기 · GTK 색, 배경화면 · 잠금 그림을 `stage-design.py`가 만든다. 로고와 시작 마크는 모든 테마에서 Kokage 색.
- **새 설치 기본은 Azure 라이트**. 이미 테마를 고른 사용자는 업데이트해도 그대로다(`azure.json`).
- 히요리 헤리티지 조사와 라이선스 판단: `docs/HIYORI_HERITAGE.md`.

### 개인화 페이지 (추가 §4)
- 테마 카드 7개(실제 토큰으로 그린 창 · 작업 표시줄 · 배경 미리보기), 라이트/다크, 지금 테마 표시, 누르면 바로 적용, ‘기본 테마로(Azure 라이트)’.
- 적용 범위: 배경화면 · 작업 표시줄 · 시작 메뉴 · 제목줄 · 아이콘 · 설정 · 파일 · 기본 앱 · 알림 · 입력기 · 잠금 화면. 로그인 화면은 모든 사용자 공용이라 Azure 다크 유지(LightDM · PAM 그대로). 잠금 화면은 그림 · 색만 따른다(i3lock · PAM 그대로).

### Kokage 캡처 · 화면 분할 (요구 §5–6)
- `native/kokage-tools/README.md`. Print · Win+Shift+S · Shift+Print · Alt+Print, Win+Z. ScreenGrab은 메뉴에서 숨겼다(패키지는 그대로).

### 업데이트 화면 (추가 §5)
- Kokage 자체 업데이트 카드(설치 · 최신 버전, 확인, 설치, 진행률, 다시 시작 필요, 변경 내역, 기록, 되돌리기) — **`kokage-update` 백엔드 슬롯**. 없으면 설치된 버전(`/etc/kokage-release`)과 “아직 연결되지 않았습니다”만 보이고 확인 · 설치 단추는 그리지 않는다. Debian 패키지 업데이트 카드는 그대로.

## 3. Codex가 이어받을 일

시스템 백엔드는 Codex의 `feat/v1-system`에서 진행 중이다(이 문서 작성 시점에 원격에는 아직 없음). 이 브랜치는 백엔드 파일(`usr/lib/kokage/backend.py` · `session_*.py` · `desktop_services.py` · `usr/bin/kokage-*` 백엔드 진입점)을 건드리지 않았다. 합칠 때 겹칠 수 있는 파일은 GUI가 함께 쓰는 다음뿐이다: `native/kokage-control/main.cpp`(백엔드 슬롯 표에 `appearance → kokage-taskbar`, `updates → kokage-update` 추가), `native/kokage-control/BACKENDS.md`(§3에 두 명령 추가), `usr/lib/kokage/azure.py`(테마 패밀리 · 작업 표시줄 배치), `etc/X11/Xsession.d/56kokage-kwin`(첫 로그인 기본 배율), `config/hooks/live/0400-kokage-tools.hook.chroot`(단축키 · ScreenGrab 숨김 · 기본 라이트), `scripts/build-in-debian.sh`(도구 빌드 세 줄).

| 우선 | 일 | 규격 |
|---|---|---|
| 1 | Lenovo 실기기에서 패널 EDID 크기 · 기본 배율(150% 예상), 작업 표시줄 · 트레이(배터리 · Wi-Fi · Bluetooth) 표시, 캡처 단축키, Win+Z 확인 | 실기기 해상도와 dpi를 진단 결과로 기록 |
| 2 | `kokage-taskbar` (작업 표시줄 크기 · 위치 · 자동 숨김 · 아이콘 · 간격) | `native/kokage-control/BACKENDS.md` §3 |
| 3 | `kokage-update` (Kokage 배포 단위 업데이트 · 진행 · 알림 · 되돌리기) | 같은 문서 §3, 화면 예시 `sample-data-backends/kokage-update.json` |
| 4 | 이미 만든 `kokage-network` · `kokage-bluetooth` · `kokage-default-apps` · `kokage-updates`의 GUI 연결 — 이번 개편에서 GUI 확장을 멈춰 연결하지 않았다 | 같은 문서 §2 표 |
| 5 | 다음 전체 빌드: `screengrab` 패키지 제외 검토, 새 바이너리 `kokage-capture` · `kokage-snap` 포함 확인(`build-in-debian.sh`에 이미 있음) | `native/kokage-tools/README.md` |
| 6 | 테마: 실기기 OLED에서 다크 · 각 패밀리 가독성, 밝기별 소비전력(다크 테마의 OLED 효과는 VM으로 판단하지 않음) | `design/tokens/kokage-themes.json`의 `contrast` 표 |

## 4. 남은 제약

`KNOWN_ISSUES.md` 맨 위 절.

## 5. 검증 결과

| 항목 | 상태 | 근거 |
|---|---|---|
| 소스 검사(디자인 재생성 일치 · 토큰 · 테마 대비 · 잠금 · Azure) | PASS | Source checks, refine 첫 단계 |
| Ubuntu Qt 6.4 빌드 · 키트 검사 · 예시 모드 격리(작업 표시줄 · 업데이트 슬롯 포함, 실행 0건) · 도구 `--help` | PASS | Native UI checks 47881428964 |
| Debian 13 SDK(Qt 6.8.2) 빌드 · `ldd` · 키트 검사, 패키지 목록 바이트 일치 | PASS | refine |
| 실제 LXQt + KWin 세션 8조합(1920×1200 100/125/150/175/200%, 다크 150%, 2560×1600 175% · 다크 200%) 모든 장면 진행 — 최종 후보 | PASS(시각 검토) | 47885895061 (배치 수치는 같은 소스의 직전 실행 47881409252) |
| 전역 단축키: Print → 캡처 오버레이, Win+Z → 화면 분할 | PASS | 47885895061 `shortcut-print` · `shortcut-win-z` |
| 작업 표시줄: 고정 앱 실행 표시 · 활성 표시 · 중복 없음 · 고정 안 된 앱 작업 단추 | PASS | 같은 실행 `taskbar-running` |
| 화면 분할: 선택 팝업, 좌우 2분할, 4분할 | PASS | `snap-picker` · `snap-halves` · `snap-quarters` |
| 실시간 테마: 라이트→다크, Azure→사쿠라에서 설정 · 작업 표시줄 · 제목줄 · KWrite 창틀이 앱을 닫지 않고 바뀜, 열린 앱 모두 계속 실행 | PASS | `theme-live` · `theme-family-live`, `KOKAGE_LOG live-theme still-running` |
| 캡처: 영역 오버레이(작업 표시줄 포함 전체 화면) · 편집 창 · 클립보드 · 자동 저장 | PASS | `capture-*`, `KOKAGE_LOG saved 스크린샷 …png` |
| 창 · 작업 표시줄 겹침 (설정 · 파일, 모든 조합) | PASS | §6 |
| 한글 입력 · 후보, 알림, 잠금(틀린 암호 · 해제), 로그인, 부팅 · 종료 | PASS(회귀 없음) | 같은 실행 |
| 배터리 트레이 아이콘 · 실기기 dpi 기본 배율 · 트랙패드 · 실제 전력 | NOT TESTED | VM에 배터리 · EDID 크기 없음 — Codex 실기기 |

## 6. 배율별 창 배치 (물리 px, 47881409252)

| 해상도 · 배율 | 작업 표시줄 (y, 높이) | 설정 창 (x, y, w, h) | 설정 창 아래 끝 / 작업 표시줄 위 끝 | 파일 창 (x, y, w, h) |
|---|---|---|---|---|
| 1920×1200 100% | 1152, 48 | 370, 196, 1180, 760 | 956 / 1152 | 481, 324, 958, 539 |
| 125% | 1140, 60 | 223, 95, 1475, 950 | 1045 / 1140 | 481, 325, 958, 529 |
| 150% | 1128, 72 | 75, 52, 1770, 1068 | 1120 / 1128 | 481, 333, 957, 511 |
| 175% | 1117, 84 | 42, 64, 1836, 1047 | 1111 / 1117 | 482, 343, 955, 493 |
| 200% | 1104, 96 | 48, 72, 1824, 1024 | 1096 / 1104 | 481, 348, 958, 478 |
| 2560×1600 175% | 1516, 84 | 247, 93, 2064, 1329 | 1422 / 1516 | 641, 443, 1277, 691 |
| 2560×1600 200% (다크) | 1504, 96 | 100, 72, 2360, 1424 | 1496 / 1504 | 641, 448, 1278, 678 |

모든 조합에서 글자 잘림은 보이지 않았다. 100%는 15형 화면에서 여전히 작아, 첫 로그인 기본 배율을 패널 dpi로 고르게 했다(1920×1200 → 150%).

## 7. 비용

`BENCHMARKS.md` 맨 위 절. 같은 실행 · 같은 장면에서 RC 대비 세션 프로세스 22 → 22, 세션 PSS 334.0 → 327.1 MiB, 유휴 CPU 0 → 0. 새 상주 프로세스 없음.
