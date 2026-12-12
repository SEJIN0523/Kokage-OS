# Known issues

## 1.0.12 · 2026-12-13

파일 미리보기는 읽기 전용이다. 기존 실험용 미리보기 패키지는 통합본과 함께 설치할 수 없다. 하단 독은 단일 기본 패널에서 분리한다. 설치된 MacBook의 업데이트 인증과 절전 복귀, 실기기 패널 배치는 미확인이다. 이전 VM에서의 WHPX 절전 오류를 실기기 결과로 간주하지 않는다.

## 1.0.10 키보드 개선 후보

- 맥북 실기기에서 임시 fnmode=2 및 직접 Hangul 매핑 성공. 새 패키지 설정 화면에서 선택 후 실제 재부팅/입력 속도, Fn 밝기·음량, 잠금 복귀, 입력기 재시작/다른 XKB 레이아웃 전환은 실기기 확인 필요. X11에서 오른쪽 Command를 한/영으로 사용하면 해당 키의 Super 조합은 사라지고, 왼쪽 Command 및 기존 오른쪽 Alt 한/영은 유지.
- 누락된 Kokage 기본 단축키는 로그인 때 복구한다. 사용하지 않을 단축키는 삭제가 아니라 비활성화로 명시하면 자동 복구하지 않는다.

## v1 검토 후 남은 항목 (2026-12-08)

- 최종 ISO eeef330은 업데이트 설치 · 되돌리기 결함이 있는 상태다. 실기기 SSD 설치 전에 `fix/v1-review`로 ISO를 다시 빌드하고 BIOS/UEFI 설치 회귀를 돌린다. 이미 eeef330으로 설치했다면 터미널에서 `sudo apt update && sudo apt upgrade`로 고친 `kokage-desktop`을 받는다(새 버전 게시 후).
- 첫 업데이트의 Debian 패키지는 여전히 되돌리기가 안 될 수 있다(ISO에 이전 .deb가 없음). Kokage 저장소 패키지는 저장소가 이전 버전을 보존하므로 가능.
- `ideapad_acpi`의 새 인터페이스(`charge_types` = Long_Life)는 Debian 13 기본 커널(6.12)에 없어 다루지 않았다. Backports 커널로 바꾸면 확인 필요(Hiyori는 이미 처리).

## v1.0 시스템 · 통합 (2026-12-08)

- UEFI 라이트 2× 가상 PC 회귀에서 파일 작업 시험이 가끔 실패했다(4번 중 3번). 원인 두 가지를 확인했다. ① 충돌 대화상자를 닫은 뒤 활성 창이 없어 다음 키가 갈 곳이 없음 ② 빠른 합성 타자 입력이 입력기를 거치며 순서가 바뀜("/tmp" → "/mtp", "오류" 대화상자). 시험은 포커스를 되돌리고, 오류가 나면 경로를 한 번 더 입력하도록 고쳤다. 사람이 치는 속도에서는 재현되지 않을 것으로 보지만 **실기기에서 확인 필요**(주소창에 빠르게 경로 입력 · 대화상자 닫은 뒤 포커스).
- 업데이트 · 되돌리기의 관리자 인증(Polkit 창)은 실기기 NOT TESTED. 버전 간 업데이트 자체는 Debian 13 컨테이너에서 실제 APT로 PASS.
- Kokage 패키지(`kokage-desktop`)에는 이름에 kokage가 들어간 `/usr` · `/etc` 파일만 들어간다. 새 사용자 기본값(`/etc/skel`)과 다른 패키지 설정은 ISO에만 있어 온라인 업데이트로 바뀌지 않는다.

## GUI 최종 개편(실기기 피드백)에서 남긴 제약

- 작업 표시줄: 고정 앱과 실행 중 앱의 중복 제거는 Kokage Qt 스타일이 lxqt-panel 안에서 LXQt의 공개 Qt 객체(클래스 이름 · 동작 데이터)를 보고 한다. LXQt 내부 구조가 바뀌면 중복 아이콘이 다시 보이는 쪽으로만 실패한다(숨김 · 클릭 오동작 없음). 고정 앱에 창이 여러 개면 왼쪽 클릭이 창 목록을 연다. 실행 중인 고정 앱의 오른쪽 클릭은 고정 메뉴(고정 해제 · 이동)라 창 닫기는 창 제목줄에서 한다.
- 작업 표시줄의 크기 · 위치 · 자동 숨김 · 아이콘 크기 · 간격은 `kokage-taskbar` 백엔드(Codex)가 생기기 전까지 개인화 페이지에서 읽기 전용이다. 지금은 작업 표시줄 오른쪽 클릭 → 패널 설정.
- 트레이 아이콘 순서는 각 프로그램이 등록한 순서다(StatusNotifier). Bluetooth는 상주 애플릿 없이 설정으로 가는 고정 단추이며 연결 상태를 아이콘에 표시하지 않는다.
- 실시간 테마 전환: Kokage 스타일을 쓰는 Qt 앱(설정 · 파일 · 작업 표시줄 · 알림 · KWrite 창틀 등)은 바로 바뀐다. KWrite 편집 영역 색, QTerminal 글자 색, Firefox 등 GTK 앱은 다시 열어야 바뀐다. 어느 경우에도 앱을 닫거나 다시 시작하지 않는다.
- 실시간 테마: 1.0.11의 파일 탐색기에서 목록과 도구 모음에 이전 테마 색이 남는 현상을 설치 VM에서 재현했다. PR #23 후보의 1×/2× 전환 시험에 개선과 남은 검증을 기록했다. [GUI 검증 보고서](docs/UI_POLISH_REPORT_KO.md)
- 전역 단축키: Debian 13 이미지에서 `/etc/xdg/lxqt/globalkeyshortcuts.conf`가 파일이 아니라 디렉터리라 LXQt 기본 단축키가 읽히지 않는다(refine 로그로 확인). 새 사용자 skel에 LXQt 기본값 + Kokage 단축키를 넣어 해결했고, 기존 사용자 설정은 건드리지 않는다.
- 로그인 화면은 모든 사용자가 함께 쓰는 시스템 화면이라 테마를 따르지 않는다(Azure 다크 유지). 잠금 화면은 사용자 테마의 그림과 색만 따른다(i3lock · PAM 그대로).
- Kokage 캡처: LXQt에 클립보드 관리자가 없어 편집 창을 닫으면 클립보드 그림이 사라진다(파일은 남음). X11 전용.
- Kokage 화면 분할: 최대화 단추에 마우스를 올려 여는 방식과 스냅 도우미(남은 칸 채우기)는 없다. Win+Z와 KWin의 Win+화살표를 쓴다.
- 첫 로그인 기본 배율은 패널 EDID의 실제 크기(mm)로 고른다(15.3형 1920×1200 → 150%). EDID에 크기가 없으면 100%. 실기기 값은 Codex 진단으로 확인해야 한다(NOT TESTED).
- 히요리 헤리티지는 Hiyori 저장소에 라이선스가 없어 파일을 복사하지 않고 색값과 구성 원리만 따랐다. 닫기 단추만 강조색인 Hiyori 창 장식은 Breeze로 재현할 수 없다(`docs/HIYORI_HERITAGE.md`).
- 온라인 업데이트는 GUI와 연결 규격만 있다(`kokage-update`, Codex). 백엔드가 없으면 설치된 버전만 보인다.

## GUI 구현 2단계에서 남긴 제약

- 런처(fancymenu)는 LXQt 구조(검색 · 왼쪽 앱 · 오른쪽 범주 · 아래 단추)를 그대로 쓴다. 시안의 두 줄 항목(이름 + 설명)과 아래 사용자 줄은 fancymenu가 지원하지 않아 QSS로 색 · 간격만 맞췄다.
- lxqt-leave의 타일 테두리는 목록 위젯 자체 스타일시트 때문에 일부만 적용된다. 카드 모양 · 아이콘 크기는 적용된다.
- 잠금 화면 자물쇠 아이콘 · 배터리 표시는 i3lock-color로 그릴 수 없어 빠진다(시안 참고 요소).
- 로그인 화면은 LightDM GTK greeter 배치(사용자 → 암호 → 단추)를 바꿀 수 없다. 라이브 세션은 사용자 목록이 숨겨져 이름 입력란이 보인다.
- KWrite(Kokage 노트)는 자체 편집기 색 구성을 써서 다크 세션에서도 편집 영역이 밝게 보일 수 있다(실제 세션 캡처에서 확인). KTextEditor 색 구성 연결이 후속 과제다.
- Plymouth: 상태 줄(systemd unit 이름)은 모드 문구(준비 · 종료)로만 보인다 — Debian Plymouth 스크립트의 문자열 함수로 unit 이름을 가려낼 수 없음을 실제 VM에서 확인했다. 사람에게 보내는 메시지(`display-message`, fsck · 복구 안내)는 아래 별도 줄에 그대로 남고, 암호 · 질문 프롬프트도 그대로다. 원문 로그는 Esc 상세 화면.
- `gui-review`의 VM은 QEMU virtio GPU다. 색 · 배치 검토용이며 실기기 · 성능 결과가 아니다.

## GUI 구현 1단계에서 확인한 제약

- 캡처는 offscreen 플랫폼 + Fusion 기반이다. 실제 세션의 Kokage 스타일(Breeze 기반) 스크롤바 · 드롭다운 목록 · 대화상자, KWin 제목줄, 스트럿을 반영한 창 크기는 아직 실행 확인 전이다(NOT TESTED).
- 디스플레이: 해상도 · 새로 고침 빈도는 읽기 전용(QScreen)이며 변경은 `lxqt-config-monitor`에 맡긴다. 175% 배율은 `kokage-azure`가 지원하지 않아 선택지에서 뺐다. 배율은 다시 로그인해야 적용된다.
- 소리 · 입력 장치 · 밝기 · 절전 값은 아직 Kokage 화면에서 직접 바꾸지 못하고 각 LXQt/PipeWire 도구를 연다(시안의 슬라이더 · 스위치는 백엔드 연결 후).
- 계정 페이지의 사용자 추가 · 자동 로그인은 보안 검토 전이라 '지원하지 않음' 상태로 표시한다.
- `apt list --upgradable`은 마지막으로 받은 목록 기준이다(목록 새로 고침은 하지 않는다).
## 디자인 v2 구현 시 확인한 제약

- Debian의 `fonts-pretendard` 파일 목록은 정적 OTF 9종이다. 현재 ISO는 OFL 고지와 해시를 보존한 Pretendard Variable 및 JetBrains Mono 원본을 사용한다. [Debian 패키지 파일](https://packages.debian.org/trixie/all/fonts-pretendard/filelist)
- KWin 6.3.6은 장식 글꼴을 Qt의 `QFontDatabase::TitleFont`로 요청한다. LXQt 플랫폼 플러그인 2.1은 SystemFont와 FixedFont를 직접 처리하고 나머지는 Qt에 위임한다. 따라서 kdeglobals에 10.5pt를 기록한 것만으로 제목 글꼴의 실측을 확정할 수 없다. Breeze 6.3.5에 있는 ShadowSize와 ButtonSize는 사용하며 지원되는 모서리 반경 키는 찾지 못했다. [KWin](https://github.com/KDE/kwin/blob/v6.3.6/src/decorations/settings.cpp) · [LXQt](https://github.com/lxqt/lxqt-qtplugin/blob/2.1.0/src/lxqtplatformtheme.cpp) · [Breeze](https://github.com/KDE/breeze/blob/v6.3.5/kdecoration/breezesettingsdata.kcfg)
- X11 배율은 세션 전체에 적용된다. 1.25×·1.5× 외부 모니터 조합, 실기기 전력, 실제 패널의 글자 크기와 최종 시각 승인은 별도 검토 항목이다. 설치 화면 SVG는 검토 시안이며 Debian Installer의 인증·디스크 동작은 기존 설치기가 처리한다.

## 디자인 v1 통합 검토 이력

- d103acb 소형 로고의 접선 좌표 한 곳이 환경별 Python 재생성 시 46.97/46.98로 반올림된다. 배포 입력은 PR에 등록된 SVG 원본이며, 복사 바이트 일치를 검사한다.
- PR #11은 LXQt와 KWin의 정적 테마 및 색 구성까지 정의한다. Control Center의 공통 컴포넌트 상세, GTK 전용 스킨과 Plymouth 전용 글꼴 최적화는 디자인 검토 범위에 남아 있다. GTK는 배포판 기본 위젯에 공식 색을 연결한다. 부팅 환경에서는 기존에 initrd에 준비한 한글 대체 글꼴을 사용한다.

## 현재 Preview

- **VirtIO 가상 GPU S3 복귀 — 호환성 제한**: 47654915298에서 VM wake/커널 복귀는 PASS이나 VirtIO 표면이 비활성이었다. 동일 OS·PAM·잠금 정책의 표준 VGA는 47656321331 및 최종 47659245822에서 BIOS/UEFI 잠금·실제 절전·화면 복귀·인증 모두 PASS다. CI 설치 회귀는 표준 VGA를 사용하며 VirtIO 실패를 숨기거나 실기기 AMD로 일반화하지 않는다. 배포 OS의 그래픽/전력 정책은 변경하지 않았다.
- **디자인 — 총괄 승인 전**: Light/Dark 1x/2x 실제 화면과 기본 앱 창은 확보했다. 부팅/종료의 일부 내부 서비스·장치명, 무컴포지터 알림의 검은 모서리 및 일부 영문 네트워크 알림은 후속 개선 대상이다. 폴더 작업·다중 창/패널 세부 UX 및 기본 앱의 심화 기능도 후속 검증한다.
- **보안 유지보수**: i3lock-color는 고정 upstream 소스로 별도 빌드한다. Debian PAM 정책은 유지하지만 이 실행 파일의 보안 수정은 Debian i3lock 업데이트만으로 자동 반영되지 않는다. native/locker-source.json과 README의 출처/고지/업데이트 책임을 따른다.
- **범위**: 실제 AMD/Lenovo 절전·배터리·소비전력·외부 장치·Secure Boot는 NOT TESTED. 잠금 중 Fcitx 한글 암호 조합 입력도 검증하지 않았다. 가상 환경 PASS를 실기기 또는 최종 디자인 승인으로 대체하지 않는다.

## 이전 단계 이력

과거 중단/실행 제한 문구는 당시 이력이며 현재 운영은 AGENTS.md의 최신 사용자 지시를 따른다.

| 항목 | 상태 | 재현/영향 | 다음 조치 |
|---|---|---|---|
| binary hook 상대 경로 오류 | PASS | 47575676395에서 FAIL, 47576845916 빌드 및 경량 회귀 검사에서 해결 | 해결됨 |
| Live 사용자 누락 | PASS | 47576845916에서 FAIL, user-setup 추가 후 47579357662의 BIOS/UEFI readiness PASS | 필수 패키지/빌드 검사 유지 |
| TCG 설치 900초 제한 | PASS | 47579357662에서 최종 정리 중 시간 초과. 동일 ISO의 KVM 재검증 47582573310에서 설치와 디스크 부팅 모두 PASS | 기존 KVM 우선, 미지원 시 1800초 TCG 예산. 확대된 TCG 설치 완료 자체는 NOT TESTED |
| CI 사용자/그룹 전환 명령 | PASS | 47582267642에서 sudo 직접 전환 실패. 허용된 root 명령의 runuser 호출로 해결 | sudoers/장치 권한 변경 없이 유지 |
| GUI/한국어 입력/대화형 로그인 | PASS | 47600548071 BIOS/UEFI 설치 후 실제 LightDM 로그인 및 한글 입력 | 실기기 검증은 별도 |
| 설치 후 네트워크/Secure Boot | 부분 PASS | 47600548071 가상 NIC 연결·게이트웨이·DNS PASS. Secure Boot NOT TESTED | Secure Boot/실기기 무선랜 별도 검사 |
| 실기기 지원·절전·전력 | NOT TESTED | 실제 노트북에서 미검증 | 사용자 승인 하에 별도 실기기 검증 |
| Debian 미러 시간에 따른 패키지 변경 | IMPLEMENTED | 같은 커밋이라도 업데이트로 해시가 달라질 수 있음 | manifest/빌더 버전 기록, 출시 시 snapshot 검토 |
| 개발 아티팩트 만료 | IMPLEMENTED | ISO 1일/로그 3일. 재사용 검증 입력은 기존 아티팩트가 필요 | 만료되면 전체 빌드 후 .ci/iso-validation.json 갱신 |
| 수동 workflow_dispatch 초기 등록 | IMPLEMENTED | main 등록 전 CLI 수동 실행 제한 | 초기 기능 브랜치 push로 검증. 병합 후 수동 실행 사용 |

Phase 1 검사 범위 안에서 현재 재현되는 설치/부팅 결함은 없다. 실기기 지원 또는 전체 데스크톱 안정성을 뜻하지 않는다.
기존 클라우드 연결 장애 및 Docker mount 권한 복구는 개발 경로에서 제외한다.
Windows에 WSL2/Docker/VM 또는 유료 서비스를 추가하지 않았다.

Phase 2 설치 회귀: 실행 47589563615의 BIOS/UEFI 시리얼에서 C/English만 제공하는 Select a language 입력 대기를 확인했다. CI의 ko_KR 설치 언어 강제가 원인이며 en_US로 복원한 뒤 한국어 OS 세션을 별도 검증한다. 네트워크/패키지 구성/디스크 용량 단계에 도달하기 전의 회귀다. 제한 시간 확대 및 패키지 제거는 수행하지 않는다.

설치 언어 회귀 해결: PASS — [47600548071](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47600548071) BIOS/UEFI 설치 및 실제 그래픽 로그인/한국어 입력 성공. 일반 ISO는 변경하지 않았다. 별도 진단 패치 확대는 필요하지 않아 적용하지 않았다. 일부 PCManFM 보조 문자열 번역 누락은 남아 있으며 본 설치 회귀 수정에 패키지 변경을 섞지 않았다.

Phase 3 VM 검증 PASS: [47602702682](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682). 배터리 없는 새 세션의 경고/첫 실행 알림과 빈 패널 영역 정리 확인. 기존 사용자 및 Battery/Lid 경로는 Linux fixture 회귀 검사 PASS, 실제 배터리/덮개 장치는 NOT TESTED. 이전 통합 결과 필드를 GUI/네트워크/오디오와 실기기 상태로 분리했다. CPU idle trace는 실제 수집됐으나 게스트 지표이며 하드웨어 전력·배터리 개선은 미검증이다. Secure Boot/실기기 Wi-Fi·오디오·절전 및 일부 PCManFM 보조 번역은 남아 있다.


## 2026-12-06 재개 점검: 기능 증거 보존 / 디자인 재설계

- Phase 4A: PASS (읽기 전용 Linux VM 및 fixture). 실제 AMD/Lenovo/배터리는 NOT TESTED, 전력 정책 변경 없음.
- 기존 Azure: 기능 PASS, 디자인 FAIL(총괄 검토). 단순 테마를 제품 완성으로 판단하지 않는다.
- 원본 47611203717은 모든 VM 잡 PASS, 보고서 범위 오류로 전체 FAIL이라는 이력을 유지한다. 수정된 보고서와 cold Light 검사는 47614761040 전체 PASS. 원본 ISO 재빌드·설치 반복 없음.
- Cold Light BIOS/UEFI RAM 437.13/422.37 MiB, PSS 342.88/343.10 MiB, 서비스 14/9. Hot-switch PSS 증가가 최초 로그인에서는 재현되지 않았다. 캐시 원인 확정은 아님; 로그인 전 구성과 전환 직후 측정을 구분한다.
- 기존 2x(1920×1200) Dark/Light RAM 522.14/526.37 MiB: 500 MiB 목표 FAIL. 1x와 다른 화면 조건이며, 같은 2x 기준선 비교 및 개선 필요.
- Phase 5A: 토큰·풍류 추상 로고 후보·여러 색상 아이콘과 비교 시트. Phase 5B: 상단 상태 표시줄/하단 중앙 앱 패널, 기본 위젯·인증·실제 부팅 UI와 화면 검증.
- 기능/디자인 상태를 분리하고 디자인 총괄 승인 전 PR #4 병합 및 Phase 6 진행 보류. 원본 기능 기준선 .ci/azure-functional-results.json, cold Light .ci/azure-cold-light.json 보존.
- VM 화면은 실제 결과로만 제출한다. 미구현·미검증 항목은 별도 표기한다. 상주 서비스 추가 금지, 실기기 전력 최적화는 Alpha 이후 별도.

## 2026-12-07 선택 Plasma 통합 후보

- IMPLEMENTED / NOT TESTED: 새 단일 Plasma 이미지의 LightDM 로그인·Debian KScreenLocker PAM·잘못된/정상 암호·자동 잠금·실제 S3 복귀·HiDPI·일상 앱 검증은 새 ISO에서 확인해야 한다. 기존 LXQt의 PASS를 이 구성으로 전이하지 않는다. 기존 source/ISO/태그와 인증 증거는 보존한다.
- 비교 원본 Plasma menu.png는 desktop.png와 같아 메뉴 동작 증거가 아니다. 신규 레이아웃은 Alt+F1을 표준 전역 단축키로 지정했다. 비교 프로토타입의 어두운 상태 아이콘은 Dark Breeze fallback 아이콘 변형으로 수정했으나 실제 제품 화면 확인은 후속이다.
- 47683095297은 설치·로그인과 8개 앱 범주/서명 APT PASS, 파일 이름 변경·UTF16 문서 준비·스크린샷 저장 및 이후 설정/잠금 실행기 장면 FAIL. 인증 거부 재현으로 단정하지 않으며 새 구성에서 기존 GUI 창 관찰 코드로 검사한다.
- 자체 Plasma 메타데이터·레이아웃·색상 자산의 공개 재배포 라이선스 확정은 소유자 최종 검토 항목이다. Debian Breeze 원본 자산/코드의 기존 라이선스와 고지는 유지하며 자체 자산에 임의의 광범위 라이선스 허락을 부여하지 않았다. 공개 Release는 보류 상태다.

- 47698073169: 새 후보 네 시각 프로필과 두 설치·실제 로그인 PASS이나 잠금 진입 미관측으로 인증/S3는 미검증이다. Meta+L 실패를 PAM 결함으로 단정하지 않는다. 기존 실패 저널/실제 잠금 요청 화면 확보 후 원인 구분 중이며 실사용/공개 Release 승인은 하지 않는다. Files 첫 비동기 목록·마운트별 휴지통 및 일부 CI 창/파일 쓰기 경합은 기존 ISO에서 수정 검증한다.
- 시작 메뉴는 실제 간결한 목록/Light·Dark 적용을 확인했으나 즐겨찾기 두 개만 남았다. KDE 공식 KAStatsFavoritesModel::portOldFavorites가 제공하는 kicker-extra-favoritesrc 배포 기본값을 이용해 초기 모델 경합을 제거한다. 기존 사용자의 즐겨찾기 DB/설정을 덮어쓰지 않는다. 파일 창 실행 시 도크의 별도 파일 아이콘 중복은 남은 UI 마감 항목이다.

- 47703326518 최신 기능: 두 설치 경로의 13개 일상 기능 범주는 모두 PASS. 이전 파일 작업 오류는 수정됐다. 잠금은 UEFI 실제 오인증 거부 PASS이나 올바른 암호/S3는 CI 입력/관측 순서 수정 후 검증 중이다. Breeze의3000ms 재입력 제한은 유지한다.
- 디자인 잔여: 실제 메뉴 다섯 즐겨찾기 적용은 PASS. taskmanagerrulesrc 매핑 후에도 파일 창의 별도 도크 아이콘이 남아 해결로 판정하지 않는다. 모드 설정 페이지의 긴 상태 정보와 버튼 배치, Light 잠금 시계의 강한 그림자 등은 후속 시각 검토 항목이다. 기능 성공과 최종 디자인 승인을 구분한다.

- b435862/47707076761: UEFI 정상/오인증·자동 잠금·실제 S3/화면/복귀 후 인증·종료 PASS, 두 환경의 실제 사용자 후속 설정 보존 PASS. 브라우저는 기존 창 검색기의 X_QueryTree BadWindow 경합으로 FAIL이며 이전230의 실제 웹 사용 PASS를 보존한다. BIOS 정상 인증은 고정 대기 대신 upstream PAM 실패 완료→새 prompt의 준비 로그를 기다리도록 CI 입력을 수정 중이다. 이 로그는 응답 값/암호를 기록하지 않는다. 원인 미확정 BIOS 인증을 성공으로 판정하거나 PAM을 변경하지 않는다.

- 47709135924 최종 BIOS 전체 PASS로 정상 인증 입력과 브라우저 창 경합 검증을 마쳤다. 실제 stock PAM 실패 완료 후 다음 prompt를 기다리는 기존 저널/시리얼 방식으로 수정했으며 제품 잠금 정책·보안 지연은 유지한다. UEFI47707076761 실제 인증/자동/S3/화면/종료 PASS와 함께 보존한다. UEFI 전체 잡의 브라우저 수집 FAIL은 이력에 남기며 재실행해 지우지 않는다. 현재 표준 VGA CI 경로에서 재현되는 인증 결함은 없으나 VirtIO S3·실기기·한글 암호·Secure Boot·최종 디자인은 별도다.

## PR8 제품 마감 현재 검증

- 47719520739 두 visual PASS, 파일 창 도크 중복 해소 확인. 실제 Light2x의 Control 사이드바 검은 스크롤 배경/가로 스크롤 및 과한 카드 테두리는 소스9ed2843에서 수정했고 수정 화면 검증은 후속이다.
- BIOS Lite 순환의 설정 복원은 후속 KConfig 파일 변경을 감지해 안전하게 거부(FAIL). 사용자 변경 보호를 제거하지 않고 기존 ISO47721741403에서 실제 기대/관측 차이를 확인한다. 현재 순 Lite 자원 절감량은 NOT TESTED.
- UEFI 앱 수집기는 추가 모드 측정30초가 기존240초 예산에 포함되지 않아 control-updates 뒤 종료돼 전체FAIL. 기존 브라우저 BadWindow 수집 오류는 해당 실행에서 재현되지 않았으나 전체 앱 PASS로 표기하지 않는다. 설치 예산은 변경하지 않고 추가 측정30초만 수집 예산에 반영한다.
- 같은 새 이미지의 BIOS/UEFI 설치·실제 로그인·PAM 오인증/정상 인증·자동 잠금·실제 S3/화면/재인증, UEFI 종료 PASS. 기존 VirtIO S3 및 다기종 실기기/SecureBoot 미검증은 유지한다. 최종 디자인/실사용 승인은 별도다.

- 복원 거부 원인 확인: 47721741403의 원본 차이는 KWin OpenGL 초기화용 `Compositing/LastFailureTimestamp` 삭제뿐이다. 공식 KWin6.3 소스의 정상 런타임 갱신과 일치한다. 해당 키만 보호 비교에서 분리하고 복원 시 현재 런타임 값/부재를 보존한다. 그 밖의 설정/서비스 사용자 변경은 기존대로 거부한다. 실제 실패 데이터 및 삭제/갱신·후속 사용자 키 보존 fixture PASS, 수정 이미지의 실제 VM 검증은 후속이다.

- 최종47725023673: Lite 복원 거부 및 UEFI 앱 수집 미완료 모두 해소, 두 설치13개 기능/서명 APT/실제 PAM·자동 잠금·S3/복귀 인증 PASS. KWin GL probe timestamp만 현재 상태로 보존하고 모든 다른 사용자 변경은 계속 보호한다. 기존 실패 원본/JSON은 유지한다.
- 디자인 총괄 잔여: 실제 boot-installed-bios-16.png에서 일부 내부 서비스명이 노출되므로 부팅 친화 문구 전체 적용 PASS로 표기하지 않는다. Light 잠금 시계의 기본 그림자와2x 사이드바 스크롤 끝단의 작은 표시도 추가 마감 대상이다. 초기 잠금 캡처는 기본 등장 애니메이션 중간 프레임일 수 있어 안정 인증 장면과 분리한다. 인증/잠금 정책을 우회하거나 자체 인증 UI로 교체하지 않았다. 최종 디자인 및 실기기/실사용 승인은 별도다.

## v1.0.4 이후 남은 항목 (2026-12-09)

- 창 버튼(맥 색상 완만한 네모): Debian 13 KWin 6.3에 Aurorae 엔진 없음 → 전용 KDecoration 플러그인 필요. 현재 Breeze.
- 상단 바: 고정 앱 실행 시 위치가 창 목록 쪽으로 이동(안전한 런처 숨김 방식). 순서 고정은 전용 패널 플러그인 필요 — 사용자 결정으로 보류.
- Firefox 제목 줄 기본값(browser.tabs.inTitlebar): VM에서 미적용, 실기기 NOT TESTED.
- 상단 바 배터리 글자, 이름 바꾸기 설정: 실기기 NOT TESTED.
- 설치기: root 암호를 정하면 사용자 계정이 sudo 그룹에 들어가지 않음(다음 ISO에서 수정 필요).


## 2026-12-12 UI 개선 후보
- BLOCKED: Actions 48914405051은 전체 PASS이나 `gh run download`와 `gh run view --log`의 결과 저장 서버 연결이 HTTP 403. 필요한 도메인은 `productionresultssa3.blob.core.windows.net`, `results-receiver.actions.githubusercontent.com`. 기존 restricted 정책/패키지 프리셋은 유지하고 두 도메인 추가 초안을 저장했다. 환경 설정 검토·저장·게시 후 새 연결로 재검증해야 한다. 토큰이나 서명 URL은 기록하지 않는다.
- 직접 화면 검토/맥북 적용/패키지 업데이트는 미완료. 자동 캡처 성공을 최종 디자인 승인으로 간주하지 않는다.

- 후속 캡처 검토: 사용자 첨부로 직접 이미지 검토 완료. Files 다크 fixture에서 밝은 목록/입력창이 남는 시각 FAIL을 확인했다. 제품 결함 여부/원인은 실제 PCManFM에서 추가 재현해야 한다. 1x/2x 논리 작업영역이 달라 HiDPI 동일 조건 비교는 NOT TESTED. 자동 테스트의 팔레트/렌더 결과 단언 부족 및 실제 앱 캡처 부재를 기록했다. 상세: docs/UI_CAPTURE_REVIEW_KO.md.

## 2026-12-12 GUI Polish Rev.1 — 후속 상태

- 기존 Files 다크 fixture 실패는 전체 창 QSS의 초기 하위 팔레트 고정으로 원인을 분리했다. 수정 전 강화 검사48956816815 FAIL, 수정 후 native48960293979 및 실제Debian48962858879 자동 렌더/텍스트/동일논리1x2x PASS. 예전 실패 기록을 삭제하지 않는다.
- 실제 원본1.0.11은 Light→Dark→Light 중 복귀 snapshot에서 목록 Base #131b2f를 관측했다(두 DPR). snapshot 시점 이후 지속 시간은 미측정이며 fixture의 초기 다크 실패와 같은 관측으로 혼동하지 않는다. 후보20회 전환 검사는 PASS.
- 로컬에서 GitHub Actions의 최종 원본·후보 ZIP을 내려받아 해시를 대조하고 대표 PNG를 직접 확인했다. 과거 클라우드 다운로드 차단은 로컬에서 해소됐다. [GUI 검증 보고서](docs/UI_POLISH_REPORT_KO.md)
- NOT TESTED: 전체 Kokage/KWin·패널·트레이, 북마크/볼륨/휴지통/권한거부/큰목록, 전수 대화상자·접근성, 신규설치/서명 업데이트 GUI/설치VM, 맥북 Retina·Fcitx·유휴CPU·전력. local 패키지 시험의 성공으로 대체하지 않는다.
- 정식 배포 승인 전 중간 후보/draft 유지. 전체 추적과 정확한 증거: docs/UI_POLISH_REPORT_KO.md.

## 2026-12-12 · Lumen / Shizuku Preview

미리보기 패키지와 통합 데스크톱 후보는 테마 파일을 공유하므로 동시에 설치하지 않는다. 미리보기는 원복 후 제거한다. 파일 쓰기 작업은 기존 탐색기에서 한다. 설치 VM의 실제 패널 배치, 잠금·절전 및 실기기 성능은 미검증이다.

## 2026-12-13 · Studio VM

이전 후보에서 2× 독 폭 문제가 재현됐다. 새 후보에서 설치 VM 재확인이 필요하다. WHPX 오류를 동반한 절전 복귀 실패는 별개로 유지한다. 동일 디스크의 일회용 복제본을 이용해 WHPX와 다른 가속 조건을 분리한다. 잠금 인증 성공만으로 절전 복귀를 통과 처리하지 않는다.
