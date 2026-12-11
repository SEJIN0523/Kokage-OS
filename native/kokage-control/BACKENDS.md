# Control Center 백엔드 연결 규격 (Codex용)

GUI는 `feat/claude-gui`에 구현되어 있다. 아래 표의 **연결 안 됨** 항목은 지금 해당 LXQt · PipeWire · NetworkManager 도구를 여는 줄로 대신하며, 화면에 그 사실을 적어 둔다. 백엔드가 생기면 GUI 쪽은 해당 줄을 실제 컨트롤(`Dropdown`, `Slider`, `Switch`, `Segmented`)로 바꾼다.

## 1. 공통 약속

- **명령 하나 = JSON 객체 하나**를 표준 출력에 쓴다. 성공은 종료 코드 0.
- 실패는 0이 아닌 종료 코드 + `{"error": "사용자에게 보일 한 문장", "code": "UNSUPPORTED|PERMISSION|DENIED|BUSY|FAILED", "detail": "원문(선택)"}`.
  GUI는 `code`로 상태를 고른다: `UNSUPPORTED` → 지원 안 됨(`StateView::Unsupported`), `PERMISSION` → 잠금 해제 줄(`PermissionGate`), `DENIED` → "바꾸지 않았습니다"(위험 알림), `BUSY` → 다시 시도, `FAILED` → 오류 + '자세히'.
- **읽기 명령은 root 없이** 동작하고 시스템을 바꾸지 않는다. 쓰기 명령은 인자를 검증하고, 권한이 필요하면 Polkit(`pkexec` 또는 D-Bus)으로만 올린다. 비밀번호를 GUI가 받지 않는다.
- 쓰기 명령은 `--dry-run`을 지원한다(바꿀 내용을 JSON으로 출력하고 끝). GUI의 예시 데이터 · 캡처 모드는 어떤 명령도 실행하지 않는다(`guard()`, CI `--sandbox-check`).
- 시간 제한: 읽기 12초, 쓰기 120초(테마 40초). 수집은 페이지를 열거나 새로 고칠 때만 — 상주 감시 없음.
- 사용자 문구는 한국어, MAC · IP · 시리얼은 출력하지 않는다.

## 2. 페이지별 상태와 필요한 인터페이스

| 페이지 · 항목 | 지금 | 상태 | 필요한 인터페이스 |
|---|---|---|---|
| 시스템 정보 | `control-data.py hardware` | 연결됨 | — |
| 진단 상태 태그 | `control-data.py updates`(서비스 · dpkg) | 연결됨 | `kokage-diagnostics --json`: `{"checks":[{"id","title","status":"OK|WARN|UNSUPPORTED|FAIL","detail"}]}` |
| 시스템 모드 | `kokage-profile status/set/restore` | 연결됨 | — |
| 배터리 | 수집기 배터리 절 | 연결됨 | — |
| 절전 · 덮개 · 전원 단추 | `lxqt-config-powermanagement` 열기 | 연결 안 됨 | `kokage-power status` → `{"idle_dim_s","idle_off_s","idle_suspend_s","lid":"suspend|lock|nothing","power_button":"ask|poweroff|suspend","hibernate":"supported|unsupported"}` (lxqt-powermanagement 설정 파일 읽기), `kokage-power set KEY=VALUE…` |
| 네트워크 목록 | `control-data.py network`(nmcli 장치 요약) | 읽기만 | `nmcli -t` 기반 `kokage-network status` → `{"wifi":{"enabled","hardware_blocked","networks":[{"ssid","signal","secure","active"}]},"wired":[…]}`. 연결 · 비밀번호는 NetworkManager 에이전트가 처리 — GUI는 `nmcli device wifi connect` 호출만 |
| Bluetooth | 어댑터 유무, `blueman-manager` | 읽기만 | `kokage-bluetooth status` → `{"powered","blocked","devices":[{"name","paired","connected","kind"}]}`, `power on|off` |
| 해상도 · 새로 고침 · 방향 | QScreen 읽기, `lxqt-config-monitor` | 읽기만 | `kokage-display status` → `{"outputs":[{"name","primary","modes":[{"w","h","hz","preferred"}],"current":{"w","h","hz","rotation"}}]}`, `kokage-display set OUTPUT WxH@HZ [ROTATION]`, `kokage-display revert`. GUI가 15초 되돌리기 대화상자를 띄운다(기본 포커스 '되돌리기') |
| 화면 배율 | `kokage-azure VARIANT --scale S` | 연결됨 | 175%가 필요하면 `kokage-azure`의 `--scale` 선택지에 1.75 추가 |
| 밝기 | `lxqt-config-brightness` 열기 | 연결 안 됨 | `kokage-display brightness [0-100]` (logind `SetBrightness`, root 불필요), 출력 `{"device","percent","writable"}` |
| 소리 | `pavucontrol-qt` 열기 | 연결 안 됨 | `kokage-audio status` (wpctl) → `{"outputs":[{"id","name","volume","muted","default"}],"inputs":[…]}`, `set-volume ID 0-150`, `mute ID on|off`, `default ID` |
| 키보드 · 마우스 · 터치패드 | `lxqt-config-input` 열기 | 연결 안 됨 | `kokage-input status` → `{"keyboard":{"delay","rate"},"pointer":{"speed","left_handed"},"touchpad":{"present","tap","natural_scroll"}}`, `set KEY=VALUE` (LXQt 설정 + 즉시 적용) |
| 한국어 입력 | `fcitx5-config-qt` 열기 | 도구 | 전환 키 표시만 필요하면 `fcitx5` 설정 파일 읽기 |
| 내 컴퓨터 | `control-data.py storage`, `udisksctl` | 연결됨 | — |
| 색 모드 | `kokage-azure light|dark` | 연결됨 | — |
| 기본 앱 | 앱 열기 목록 | 연결 안 됨 | `kokage-default-apps status` → `{"web","mail","files","text","image","pdf","video"}`(xdg-mime), `set ROLE DESKTOP_ID` |
| 계정 — 내 정보 · 암호 | `getpwuid`, QTerminal `passwd` | 연결됨 | 사진: `~/.face` 복사(사용자 권한) |
| 계정 — 사용자 추가 · 자동 로그인 | 지원 안 됨으로 표시 | 보안 검토 대기 | `kokage-accounts` (Polkit), LightDM `autologin-user` — **보안 검토 후** |
| 업데이트 수 | `apt list --upgradable` (읽기) | 연결됨 | 마지막 목록 갱신 시각: `kokage-updates status` → `{"upgradable","security","lists_age_s","dpkg_interrupted"}`, `refresh`(Polkit) |

## 3. 백엔드 슬롯 — GUI 준비 완료

`kokage-display` · `kokage-audio` · `kokage-input` · `kokage-power` 네 명령은 GUI 쪽 연결이 **이미 구현**되어 있다. 명령이 PATH에 있으면 해당 페이지가 `<명령> status`를 읽어 실제 컨트롤을 그리고, 사용자가 바꾸면 아래 인수로 호출한다. 명령이 없으면 컨트롤을 그리지 않고 기존 도구 줄만 "이 화면의 직접 조절은 아직 연결되지 않았습니다"로 보인다.

| 명령 | `status` 출력 (예시: `design/screens/control-center/sample-data-backends/`) | GUI가 부르는 쓰기 |
|---|---|---|
| `kokage-display` | `{"brightness":{"device","percent","writable"}}` | `brightness N` (1–100) |
| `kokage-audio` | `{"outputs":[{"id","name","volume","muted","default"}],"inputs":[…]}` | `set-volume ID N` (0–100), `mute ID on|off` |
| `kokage-input` | `{"keyboard":{"delay","rate"},"pointer":{"speed","left_handed"},"touchpad":{"present","tap","natural_scroll"}}` | `set pointer.speed=-1..1`, `set pointer.left_handed=true|false`, `set keyboard.delay=ms`, `set touchpad.tap=…`, `set touchpad.natural_scroll=…` |
| `kokage-power` | `{"idle_off_s","idle_suspend_s","lid","power_button","hibernate"}` | `set idle_off_s=초`, `set idle_suspend_s=초` (0=안 함), `set lid=suspend|lock|nothing`, `set power_button=ask|suspend|poweroff` |
| `kokage-taskbar` (개인화 페이지, v3 신규) | `{"position":"bottom|top|left|right","size":"small|medium|large","icon_size":24|28|32,"spacing":"compact|normal|wide","autohide":bool,"pinned":[desktop 파일 경로…]}` | `set position=…`, `set size=…`, `set icon_size=…`, `set spacing=…`, `set autohide=true|false` |

| `kokage-update` (업데이트 페이지, v3 신규 — Kokage 자체 온라인 업데이트) | `{"kokage":{"installed","channel","latest","checked_at"(epoch|null),"state":"idle|checking|downloading|installing|failed","progress":{"percent","bytes_done","bytes_total"}|null,"error","reboot_required":bool,"changelog":[{"version","date","items":[…]}],"history":[{"version","date","result":"success|failed|rolled-back"}],"rollback":{"available":bool,"version","reason"}}}` | `check`, `install`, `rollback`, `reboot` |

`kokage-taskbar` 구현 메모: 설정은 `~/.config/lxqt/panel.conf`의 첫 패널(`[General] panels`의 첫 항목)이다. `size`는 `panelSize` 40/48/56, `icon_size`는 `iconSize`, `spacing`은 `[taskbar] buttonWidth` 40/44/52, `autohide`는 `hidable`(+`visible-margin=true`), `position`은 `position` Bottom/Top/Left/Right다. lxqt-panel은 패널 단위 키를 실행 중에 다시 읽지 않으므로, 원자적으로 쓴 뒤 세션 모듈을 다시 시작한다(`dbus-send --session --dest=org.lxqt.session --type=method_call /LXQtSession org.lxqt.session.stopModule string:lxqt-panel.desktop` 다음 `startModule`). 고정 앱 목록(`[quicklaunch] apps\N\desktop`)은 사용자가 패널에서 바꾸며 이 명령은 읽기만 한다. 명령이 없을 때 개인화 페이지는 현재 값을 **읽기 전용**으로만 보인다.

`kokage-update` 구현 메모: Debian 패키지(`kokage-updates`, apt)와 별개인 **Kokage 배포 단위** 업데이트다. `install`은 곧바로 돌아오고 실제 작업은 분리된 일회성 작업(예: `systemd-run --user --collect` 또는 Polkit 뒤 시스템 단위)으로 돌린다 — 상주 서비스를 두지 않는다. GUI는 `state`가 checking/downloading/installing인 동안 페이지가 열려 있을 때만 1.5초마다 `status`를 다시 읽는다. 끝나면 백엔드가 `org.freedesktop.Notifications`로 “업데이트 완료 · 다시 시작하면 적용됩니다” 알림을 한 번 보낸다. `rollback`은 되돌릴 수 있을 때만(`rollback.available`) 받아들이고, 사용자 파일은 건드리지 않는다. `reboot`는 GUI가 확인 대화상자를 거친 뒤에만 부른다. 명령이 없으면 업데이트 페이지는 설치된 버전(`/etc/kokage-release`)과 “아직 연결되지 않았습니다”만 보인다 — 확인 · 설치 단추를 그리지 않는다. 화면 예시: `design/screens/control-center/sample-data-backends/kokage-update.json`.

쓰기 뒤 GUI는 `status`를 다시 읽어 실제 값을 보인다(낙관적 표시 없음). 오류는 1절의 `code` 규칙을 따른다.
백엔드 개발 중에는 `kokage-control --sample-data design/screens/control-center/sample-data-backends`로 화면을, `--sandbox-check`로 격리를 확인한다.

## 4. GUI 쪽 연결 지점

`native/kokage-control/main.cpp`

- 수집기 경로: `collect(id, which, done)` — `which`가 `control-data.py`의 인자. 새 명령은 여기에 분기를 추가한다.
- 쓰기: `asyncCommand(program, args, done)` — `guard()`가 예시 모드를 막는다. 성공/실패 문구는 `showMessage(Tone, 제목, 본문)`.
- 백엔드 슬롯: `backendPrograms`(페이지 → 명령), `renderBackend(id, data)`(컨트롤), `backendSet(id, args, 문구)`(쓰기). 새 슬롯은 이 세 곳에 추가한다.
- 페이지 빌더: `buildDisplay()`, `buildSound()`, `buildInput()`, `buildPower()` 등.
- 예시 데이터: `design/screens/control-center/sample-data/<which>.json`. 새 백엔드마다 같은 형식의 예시 파일을 추가하면 CI 캡처와 `--sandbox-check`가 자동으로 그 페이지를 덮는다.

## 5. v1 시스템 백엔드 (`feat/v1-system`, Claude) — 구현됨

| 명령 | 상태 | GUI 연결 |
|---|---|---|
| `kokage-update` | 3절 규격 그대로 구현. `latest`는 Kokage 저장소의 새 `kokage-release` 버전, 없으면 "업데이트 N개"(가짜 버전 없음). 추가 필드 `pending`(대기 중 패키지 수). `check`=목록 새로 고침(암호 없음), `install`/`rollback`=관리자 인증 1번, 바로 돌아오고 일회성 작업이 진행 | 업데이트 페이지 그대로 동작 |
| `kokage-taskbar` | 3절 규격 그대로. 쓰기 뒤 `restarted`(lxqt-panel 다시 시작 여부) 추가 | 개인화 페이지 그대로 동작 |
| `kokage-battery` (신규) | `status` → `{"supported","method":"ideapad|threshold|none","protect","limit","limits":[60,80,90,100]|[],"note"}`. 쓰기: `set protect=on|off`, `set limit=N`(threshold일 때만). Polkit `org.kokage.battery`(활성 사용자 암호 없음), 부팅 때 선택값 재적용 | **GUI 필요**: 배터리 · 전원 페이지에 스위치 "배터리 보호"(+ threshold면 60/80/90/100 선택). `supported=false`면 `note`만 보이고 컨트롤 없음 |
| `kokage-network` (확장) | `status`의 각 네트워크에 `saved` 추가, SSID 중복 제거. `scan`(다시 검색), `connect SSID [--password-stdin]`(암호는 **표준 입력 한 줄**로만 — 명령줄에 넣지 않음), `disconnect`, `forget SSID` | **GUI 필요**: 네트워크 페이지에 와이파이 목록(신호 · 자물쇠 · 연결됨), 행 클릭 → 저장되었거나 열린 네트워크면 바로 `connect`, 아니면 암호 대화상자 → `QProcess`에 암호를 써 넣고 `connect SSID --password-stdin`. 오류 `DENIED`면 "암호를 확인하세요" |

## 1.0.10 Apple keyboard preferences

`kokage-input status` additionally reports `keyboard_preferences`: Apple MacBook detection, live and saved fnmode, selected switch key, and right Command availability/mapping. `set keyboard.fnmode=1|2|3` requires administrator authentication, verifies and persists the live setting; `set keyboard.switch_key=right-alt|right-command|custom` is per-user. Existing Fcitx triggers and left Command are preserved. `keyboard-restore` is an internal one-shot X11 session action. No new daemon.
