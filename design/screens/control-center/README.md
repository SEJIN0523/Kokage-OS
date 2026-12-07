# Control Center — 페이지 구조 · 시안 · 구현 구분 (v4)

## 1. 정보 구조

PR #10(`d5df18a`)의 `native/kokage-control` 페이지 id 11개를 기준으로, 요청 범위에 맞춰 12개 페이지로 정리했다.

| 묶음 | 사이드바 이름 | 페이지 제목 | PR #10 id | 변화 |
|---|---|---|---|---|
| 시스템 | 시스템 정보 | 시스템 정보 · 진단 | `system` + `hardware` | **합침** — 탭 '정보' · '진단' |
| | 시스템 모드 | 시스템 모드 | `profiles` | 그대로 (v2 이후 시안 유지) |
| | 배터리 · 전원 | 배터리 · 전원 | `power` | 탭 '배터리' · '절전 · 잠금' |
| 연결 · 장치 | 네트워크 | 네트워크 · Bluetooth | `network` | |
| | 디스플레이 | 디스플레이 · 배율 | `display` | 배율을 개인화에서 이쪽으로 (개인화에는 바로가기만) |
| | 소리 | 소리 | `audio` | **나눔** — 소리만 |
| | 입력 장치 | 키보드 · 마우스 · 터치패드 | (새 id `input`) | `audio`에서 분리 |
| | 내 컴퓨터 | 내 컴퓨터 | `storage` | 그대로 |
| 개인 설정 | 개인화 | 개인화 | `appearance` | |
| | 기본 앱 | 기본 앱 | `apps` | |
| | 계정 | 사용자 계정 | (새 id `accounts`) | **새 페이지** |
| 관리 | 업데이트 | 업데이트 · 소프트웨어 | `updates` | |

- 사이드바는 짧은 이름, 페이지 머리는 긴 제목(지금 구현의 `navigationTitle` 방식과 같음).
- 창 제목이 "Kokage 설정"이므로 사이드바 위 브랜드 글자("Kokage 설정")는 빼고 그 자리를 항목에 쓴다(2×에서 세로 공간 확보).
- 머리 오른쪽 동작: 외부 도구 열기 단추(`external` 아이콘) 또는 새로 고침 아이콘 단추. 수집 중에는 새로 고침이 '취소'로 바뀐다 — 지금의 "새로 고침 / 수집 취소" 단추 하나를 대체.

## 2. 시안

| 페이지 | 라이트 | 다크 |
|---|---|---|
| 시스템 정보 · 진단 — 정보 | [보기](system-info-light.svg) | [보기](system-info-dark.svg) |
| 시스템 정보 · 진단 — 진단 | [보기](system-diagnostics-light.svg) | [보기](system-diagnostics-dark.svg) |
| 배터리 · 전원 — 배터리 | [보기](../battery-light.svg) | [보기](../battery-dark.svg) |
| 배터리 · 전원 — 절전 · 잠금 | [보기](power-sleep-light.svg) | [보기](power-sleep-dark.svg) |
| 네트워크 · Bluetooth | [보기](network-light.svg) | [보기](network-dark.svg) |
| 디스플레이 · 배율 | [보기](display-light.svg) | [보기](display-dark.svg) |
| 소리 | [보기](sound-light.svg) | [보기](sound-dark.svg) |
| 키보드 · 마우스 · 터치패드 | [보기](input-light.svg) | [보기](input-dark.svg) |
| 사용자 계정 | [보기](accounts-light.svg) | [보기](accounts-dark.svg) |
| 업데이트 · 소프트웨어 | [보기](updates-light.svg) | [보기](updates-dark.svg) |
| 개인화 | [보기](../control-center-light.svg) | [보기](../control-center-dark.svg) |
| **상태 모음 — 지원 안 됨 · 권한 · 실패 · 복구** | [보기](states-light.svg) | [보기](states-dark.svg) |
| 세션 끝내기 (로그아웃 · 재시작 · 종료 · 절전) | [보기](../../system/leave-light.svg) | [보기](../../system/leave-dark.svg) · [업데이트 중](../../system/leave-inhibit-dark.svg) |
| 화면 캡처 | [보기](../screenshot-light.svg) · [영역 선택](../screenshot-area-light.svg) | [보기](../screenshot-dark.svg) · [영역 선택](../screenshot-area-dark.svg) |

시안의 하드웨어 이름(Wi-Fi 칩, 메모리 용량 등)과 네트워크 · 기기 이름은 **예시값**이다. 실제 값은 수집기가 채운다.

## 3. 상태 패턴 — 모든 페이지 공통

| 상태 | 표현 | 컴포넌트 |
|---|---|---|
| 지원 안 됨 (장치 없음 · 펌웨어 미제공 · 하드웨어 스위치) | 카드는 남기고 `stateView` inline: 무엇이 없는지 + 확인 방법. **꺼진 스위치로 위장하지 않음** | stateView(unsupported) · tag '지원 안 됨' |
| 권한 필요 | 잠긴 영역 한 줄 + [잠금 해제] → polkit 인증 → 성공 시 아래 컨트롤 활성 | **permissionGate (v4 추가)** |
| 권한 거부 | danger 인라인 알림 "바꾸지 않았습니다" + [다시 요청], 컨트롤은 원래 값 | infoArea(danger) |
| 작업 실패 | 원인(사용자 말) + [다시 시도] + 접힌 '자세히'(고정폭 원문) | infoArea + card(inset) |
| 수집 중 | 300ms 뒤 자리 표시 줄 + 불확정 막대, 머리의 새로 고침 → [취소] | stateView(loading) |
| 되돌리기 | 해상도 · 배율처럼 화면을 못 볼 수 있는 변경은 15초 카운트다운, 기본 포커스 '되돌리기' | confirmDialog + progress |
| 복구 완료 | success 인라인 알림 "이전 설정으로 돌아갔습니다" | infoArea(success) |
| 이 기기에 없음 | 배터리 없는 기기: 페이지 이름 '전원', 배터리 카드 대신 안내 1줄 | stateView(unsupported) |

## 4. 디자인과 구현 구분

"현재 구현"은 PR #10 `d5df18a`의 코드를 읽어 적은 것이다(실행 확인 아님). 기능 구현 · 검증은 Codex 담당이며 이 표의 오른쪽 두 열은 Codex가 갱신한다.

| 페이지 | 디자인 (Claude) | 현재 구현 (PR #10 코드 기준) | 시안을 위해 필요한 것 | 구현 상태 |
|---|---|---|---|---|
| 시스템 정보 · 진단 | 시안 완료 | 수집기(`control-data.py`) 카드 + 진단 보고서(QTerminal) | 진단 결과를 상태 태그(정상/확인 필요/지원 안 됨)로 내는 구조화 출력 | Codex |
| 배터리 · 전원 | 시안 완료 (탭 2개) | 수집기 카드 + `lxqt-config-powermanagement` 실행 | 절전 · 덮개 · 전원 단추 값은 lxqt-powermanagement 설정 파일 읽기/쓰기, 최대 절전 지원 판정 | Codex |
| 네트워크 · Bluetooth | 시안 완료 | `nm-connection-editor`, `blueman-manager` 실행 | NetworkManager · BlueZ D-Bus(또는 nmcli/bluetoothctl) 목록 · 연결 백엔드, rfkill 상태 | Codex — 1단계는 요약 + 도구 실행으로 충분 |
| 디스플레이 · 배율 | 시안 완료 | `lxqt-config-monitor`, `lxqt-config-brightness` 실행 | 배율은 기존 Xft.dpi 파일(56kokage-kwin) 쓰기, 해상도 읽기(xrandr), 되돌리기 타이머, 밝기(백라이트 권한) | Codex |
| 소리 | 시안 완료 | `pavucontrol-qt` 실행 | PipeWire(`wpctl`/pulse API) 장치 목록 · 음량 · 입력 레벨 | Codex |
| 키보드 · 마우스 · 터치패드 | 시안 완료 | `lxqt-config-input`, `fcitx5-config-qt` 실행 | LXQt 입력 설정 값 읽기/쓰기(libinput 속성), 터치패드 유무 판정 | Codex |
| 사용자 계정 | 시안 완료 | **없음** | 내 암호 변경(PAM), 사진(`~/.face`), 자동 로그인(LightDM 설정, polkit), 사용자 추가 — **보안 검토 필요**. 1단계는 내 계정 정보 + 암호 변경만 권장 | Codex |
| 업데이트 · 소프트웨어 | 시안 완료 | `synaptic-pkexec` 실행 | 업데이트 수 · 마지막 확인(APT 상태 읽기), 중단된 dpkg 감지, Software 앱(v2 시안)은 별도 | Codex |
| 세션 끝내기 | 시안 완료 | lxqt-leave (lxqt-session) | lxqt-leave 버튼 배치가 시안(4열 타일)과 다르면 색 · 반경 · 순서만 맞춤. 최대 절전 미지원 숨김, systemd inhibitor 표시 | Codex |
| 화면 캡처 | 시안 완료 | ScreenGrab (essentials) | ScreenGrab의 기존 구조(유형 · 지연 · 새 캡처 · 저장 · 복사)와 대응. 영역 선택 오버레이 · 문구는 ScreenGrab 자체 — 바꿀 수 있는 범위만 | Codex |

## 5. 화면 캡처 예외

영역 선택 중에만 화면을 어둡게 덮는다(검정 45%). 블러 · 반투명 금지 원칙의 유일한 예외이며, 선택 영역을 보이게 하는 기능상 필요 때문이다.
캡처가 끝나면 알림(저장 위치 + [폴더 열기] [열기])으로 결과를 알린다.

## 6. 실제 구현 (Claude Code, `feat/claude-gui`)

| 페이지 | 구현 | 데이터 · 동작 | 남은 백엔드 (Codex) |
|---|---|---|---|
| 시스템 정보 · 진단 | IMPLEMENTED — 탭, 머리 카드, 통계 4개, 하드웨어 속성, 진단 상태 태그 | `control-data.py hardware/updates`, `QStorageInfo`, `apt list --upgradable` | 진단 항목별 구조화 상태 |
| 시스템 모드 | IMPLEMENTED — 모드 카드 4개, 추천 알림, 복원 | `kokage-profile status/set/restore` | — |
| 배터리 · 전원 | IMPLEMENTED — 충전량 · 건강 · 절전 도구 | 수집기 배터리 절, `lxqt-config-powermanagement` | 절전 값 읽기/쓰기 |
| 네트워크 · Bluetooth | IMPLEMENTED — 장치별 상태 태그, 미지원 상태 | 수집기 `network`, `nm-connection-editor`, `blueman-manager` | 목록 · 연결 백엔드 |
| 디스플레이 · 배율 | IMPLEMENTED — 화면 배치 그림, 해상도(읽기), 배율 선택 + 작업 공간 계산 | `QScreen`, `kokage-azure --scale` | 해상도 변경 · 되돌리기 타이머 · 밝기 |
| 소리 · 입력 장치 | IMPLEMENTED — 도구 연결 | `pavucontrol-qt`, `lxqt-config-input`, `fcitx5-config-qt` | 장치 목록 · 음량 |
| 내 컴퓨터 | IMPLEMENTED — 볼륨 카드, 사용량, 마운트 · 해제 · 안전 제거 (PR #10 안전 검사 유지) | 수집기 `storage`, `udisksctl` | — |
| 개인화 | IMPLEMENTED — 색 모드 타일(Light/Dark) | `kokage-azure light/dark` | — |
| 기본 앱 | IMPLEMENTED — 앱 목록 · 열기 | 기존 목록 | 기본 앱 지정(xdg-mime) |
| 계정 | IMPLEMENTED — 내 계정, 암호 바꾸기(PAM 터미널) | `getpwuid`, `~/.face`, `passwd` | 사용자 추가 · 자동 로그인 (보안 검토) |
| 업데이트 | IMPLEMENTED — 업데이트 수, 복구 상태, 설치 도구 | `apt list --upgradable`, 수집기 `updates`, `synaptic-pkexec` | 마지막 확인 시각 |

캡처: `kokage-control --sample-data sample-data --theme light|dark --size WxH --capture <폴더>` (예시 데이터는 [`sample-data/`](sample-data/README.md)).
