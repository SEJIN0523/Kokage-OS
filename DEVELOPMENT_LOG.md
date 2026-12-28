# Development log

## 2026-12-25 · 1.0.16 보안 강화 병합 후보

`feat/security-hardening-1.0`(c6e6463)을 1.0.15(63e34a3)에 병합했다. 브랜치 `feat/security-merge-1.0.16`.

- 설치된 PC에서는 ISO 훅 0470이 실행되지 않는다. `kokage-desktop`에 nftables · unattended-upgrades · apparmor · clamav 의존성을 넣고, 1.0.16 미만에서 올라올 때 postinst가 방화벽과 정의 갱신 타이머를 켠다. 이후 업데이트는 사용자가 끈 항목을 다시 켜지 않는다. 1.0.15 이하로 되돌리거나 제거하면 prerm이 Kokage 테이블과 마스킹만 정리한다.
- 되돌리기 결함 수정: `--no-download`와 로컬 .deb를 함께 쓰면 apt가 "Pathname to install is not absolute"로 중단했다. 보안 브랜치에서 들어온 문제다.
- ISO 빌드 결함 수정: 1.0.12부터 패키지 스크립트가 쓰는 `tools/`가 빌드 환경에 없어 ISO를 만들 수 없었다.
- 시험 정리: 덮어쓰기 대화상자의 기본값(Enter=취소)에 파일 시험을 맞췄고, 만료된 1.0.11 아티팩트 대신 공개 저장소의 패키지를 쓴다. 창 목록을 두 번 조회하던 경합을 없앴다.

[빌드·검증](https://github.com/SEJIN0523/Kokage-OS/actions/runs/51751310108)

## 2026-12-13 · Studio B2 Ink 통합

Ink를 선택 기록이 없는 프로필에 추천한다. 아이콘만 적용할 때 배경과 패널 파일을 건드리지 않으며, 보존 적용은 배경 연동 상태도 유지한다. 후속 변경 충돌이나 누락된 자산을 감지하면 기존 설정을 보존한다. 승인된 SVG 도형으로 Qt 크기·배율 조합 1,296개를 대조했다. 설치 VM에서 GUI 적용과 취소, Shizuku·Lumen 라이트와 다크 전환, 기존 패널 복원을 확인했다.

Debian 13 빌더에서 Studio 기반 아티팩트의 패키지 페이로드에 새 네이티브 바이너리와 수정된 설정 파일을 반영했다. Debian의 `libkf6iconthemes-bin`도 의존성에 지정해 KWrite가 다크에서 기존 Breeze 대체 아이콘 대신 선택한 Ink를 표시한다. [기반 Studio CI](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49032742121).

`kokage-desktop_1.0.15_amd64.deb` · SHA-256 `eadd9f6a0e8aa6f9cba35a00c12186a1d0aeb5480d7f26479135969d80f40725`

## 2026-12-13 · Studio 단색 아이콘 시험판

소스 `86976fce6a82`. B1 Line, B2 Ink, C Cut은 공통 48단위 벡터를 사용한다. 다크는 흰색, 라이트는 남색으로 만든다. 16종 앱 심벌, 폴더와 파일 작업 심벌에 적용했다. 공용 브라우저 심벌은 나침반이다. Firefox, 배포판 시작 로고와 별도 트레이 자산은 교체하지 않았다. 9종 테마의 기존 아이콘을 상속하고, 설정 기록과 LXQt·KDE·GTK 및 Qt의 테마 감시를 연결했다. 별도 데몬이 없다. [Debian 13 실행 결과](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49032742121).

`kokage-desktop_1.0.14+studio.1_amd64.deb` · SHA-256 `44035f18c382e13cdcda9fbf5295a4d03d2246b11cb50d6e00885949734a7e90`

## 2026-12-13 · Kokage 1.0.14

버전 1.0.13은 글자 폭이 짧은 앱에만 아이콘을 덧그렸고 시계에 선택 배경을 적용했다. `8fb253e990e4`에서는 텍스트 모드의 실행 중인 앱과 고정 앱에 이름만 가운데 정렬하고 시계 배경을 투명하게 설정했다. 시작 로고와 상태 아이콘, 아이콘 전용 독은 기존 렌더링을 사용한다. 1.0.13에서 설치 및 롤백 시 시험 설정 보존을 확인했다. [빌드·LXQt 화면 검사](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49008495185) · [서명 배포](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49009392211).

`kokage-desktop_1.0.14_amd64.deb` · SHA-256 `38f825c783852cec8821ee893b6d24c63065f7c0d058d4cb69d0c46d8063f08f`

## 2026-12-13 · 1.0.13

2037e69bcc28에서 PCManFM-Qt 기본 창에 현재 폴더와 네 가지 작업을 배치했다. 공통 Qt 컴포넌트, 설정 메뉴와 개인화, 9종의 라이트·다크 테마, GTK 3, LXQt 패널·시작 메뉴·알림, 잠금 화면 표시를 변경했다. 원본 디자인과 로고를 먼저 검사하고 그 위에 적용하는 UI도 검사한다. 1.0.12 대비 일반 파일 추가 0개, 변경 925개, 제거 0개. 서명 저장소에 올린 데스크톱 단일 패키지는 21,932,400바이트. SHA-256 `ab7b2ed7a9476fdf7f7c0dc70a789b50ecf518a21c449058753d4a43358425b5`. [빌드](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49005624920) · [서명 배포](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49006334193).

## 2026-12-13 · 1.0.12

cb9ba6f29b47에서 새 파일 갤러리와 트리, 경로 편집, 벡터 도구 모음, 저장 공간 표시를 구현했다. 기존 테마 선택기와 파일 미리보기가 같은 테마 데이터를 사용한다. 서명 APT에는 1.0.12 패키지 하나만 추가했다. [운영 기록](docs/COLLECTIONS_PREVIEW_KO.md)

## 2026-12-12 · PR #23 설치 VM 최종 인수 검증

실제 업데이트 GUI의 Polkit 취소·암호 거부·설치·롤백과 파일 작업을 검증했다. 정확한 1.0.11·후보 `.deb`를 격리 APT로 서명해 표준 업데이트 경로를 거쳤다. 전체 세션 PSS와 게스트 CPU 원시 표본을 보존했다. [검증표와 후보 식별](docs/UI_POLISH_REPORT_KO.md)

## 2026-12-12 · PR #23 로컬 설치 검증

원본 1.0.11 ISO와 검토용 후보 패키지를 같은 QEMU/WHPX 사양에서 비교했다. 테마 복귀 결함과 파일 충돌의 암묵적 덮어쓰기를 실제 임시 파일로 재현했다. 기존 libfm-qt 대화상자의 안전한 기본 동작과 한국어 SDK 회귀를 적용했다. 관찰자 입력 요청의 부분 읽기 경합은 원자적 파일 교체로 수정했다. 실제 설치·로컬 Debian·서명 시험 저장소 결과와 남은 검증은 [GUI 검증 보고서](docs/UI_POLISH_REPORT_KO.md)에 기록했다.

## 1.0.10 맥북 입력 · 설정 복구 (2026-12-12)

- 1.0.9에서 양쪽 이전 완료 마커가 남고 Alt+F4가 사라진 실기기 사례: 마커를 백업하고 재로그인해 복구 확인. Xsession 시작 전에 실제 파일을 검증하고 누락된 Kokage 단축키만 되살림. 명시적 비활성/충돌/이전 단축키 유지, 실행 중 데몬 파일 수정 금지.
- 입력 장치 페이지에 MacBook 감지 기반 기능키 모드와 오른쪽 Command → Hangul 옵션을 추가. 관리자 인증의 고정 값/고정 경로 도우미가 fnmode를 즉시 적용·검증 후 modprobe 파일에 기록하고 일회성 boot unit이 재적용. X11 사용자 설정은 선택한 계정에만 저장하고 기존 Fcitx5 준비 후 기존 세션 복원 과정에서 재적용. 사용자 지정/오른쪽 Alt로 돌아가는 경로 제공. 새 상주 서비스 없음.
- 단위 fixture: Apple 하드웨어 감지, 저장 실패 롤백, boot/session restore, 기존 사용자 단축키, 누락과 완료 마커가 공존하는 상태. 실기기 임시 명령은 성공했지만 정식 패키지 재부팅은 아직 NOT TESTED.

## Security Hardening 1.0 (2026-12-08)

검토 ISO를 보존하고 기존 v1 시스템 브랜치에서 분기했습니다. Debian 보안 업데이트는 기존 예약·잠금으로 처리하고, nftables는 Kokage의 전용 입력 테이블로 한정했습니다. 일회성 서명 업데이트와 일반 권한 검사를 UI Kit의 새 보안 페이지에 연결했습니다. 기존 온라인 복구는 서명된 색인에서 해시를 얻을 수 있는 Kokage 자체 패키지로 제한했습니다. 초반 두 소스 검사에서는 종전의 Debian 패키지 다운그레이드를 가정한 시험 데이터가 실패했고, 새 복구 정책을 검증하도록 수정했습니다. [구현·복구 안내](docs/SECURITY_HARDENING_KO.md)

Debian ClamAV 패키지가 vendor 데몬 외에 첫 실행용 서비스·타이머도 활성화하는 것을 확인했습니다. 새 ISO에서 겹치는 단위를 마스킹하고 Kokage의 타이머 하나로 구성했습니다. 공식 정의 시험의 격리 컨테이너에는 Python과 Debian CA 인증서를 추가해 동일한 스캐너 경로와 TLS로 검증했습니다. 최종 ISO의 BIOS·UEFI 회귀에서 부팅 보호 단위와 AppArmor 차단을 확인했습니다. 사용 RAM 증가량의 원인은 [벤치마크](BENCHMARKS.md)에 기록했습니다. [최종 ISO 실행](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47985689393)

## v1 전체 검토 · 수정 (2026-12-08, `fix/v1-review`, Claude)

`feat/v1-system`(85f9a59) 전체를 다시 읽고 Hiyori(e1d7be8)와 비교했다. 기준 단위 검사는 모두 PASS였지만 아래 결함은 검사가 지나가지 않는 경로에 있었다.

- **업데이트 설치 · 되돌리기 요청이 항상 BUSY로 실패** — `action_install`/`action_rollback`이 상태를 `checking`/`installing`으로 먼저 쓰고 `start()`가 다시 BUSY를 검사했다. CI(`update-e2e.sh`)와 단위 검사는 `run-install`을 직접 실행해 이 경로를 거치지 않았다. 실패 뒤 상태가 3시간 동안 진행 중으로 남는 문제도 같은 원인. 검사를 요청 맨 앞(`ensure_idle`)으로 옮겼다. 새 검사는 이전 코드에서 실제로 실패함을 확인했다.
- **큰 업데이트에서 멈출 수 있음** — 진행률을 읽는 동안 apt/dpkg 출력이 파이프에 쌓였고 아무도 비우지 않았다(64 KiB 넘으면 교착). 출력은 임시 파일로 보낸다. 3 MB 출력 검사 추가.
- **되돌리기용 이전 버전** — Debian은 지난 버전을 색인에서 빼므로 `apt-get download 이름=이전버전`이 대개 실패한다. APT 캐시(`/var/cache/apt/archives`, 자동 정리 꺼짐)에 그 버전이 있으면 먼저 쓴다. 두 번째 업데이트부터는 Debian 패키지도 되돌리기가 가능해진다.
- **Wi-Fi 암호를 틀리면 잘못된 프로필이 남음** — nmcli가 실패한 시도에도 프로필을 만들어 목록이 "저장됨"으로 바뀌었다. 이번 시도로 생긴 프로필만 지운다.
- **같은 ESP의 Hiyori가 GRUB에서 빠짐** — 설치 가이드 배치 B(Windows ESP 공유)에서 자기 ESP를 통째로 건너뛰었다. 자기 ESP는 이미 마운트된 `/boot/efi`에서 읽는다(같은 vfat을 ro로 다시 마운트하면 EBUSY).
- **충전 보호 부팅 재적용** — `ideapad_acpi`는 udev가 올리므로 단위가 먼저 실행되면 실패했다. 인터페이스를 최대 20초 기다린다.
- `feat/gui-v1-final`의 커밋 5개(실시간 테마 · 새 사용자 단축키 · 작업 표시줄 재검색 · 문서)가 v1 시스템 브랜치에 빠져 있어 합쳤다. 최종 ISO eeef330에는 이 변경과 위 수정이 없다.

검증: 로컬 단위 검사 8종 · `check-source.py` PASS. shellcheck · native 빌드 · ISO · VM 회귀는 이 환경에서 NOT TESTED(GitHub Actions 필요).

## 최종 GUI 개편 — 실기기 피드백 반영

PR #16 RC에서 `feat/gui-v1-final`을 만들고 RC 전체 빌드 ISO를 refine해 QEMU 실제 세션(1920×1200 100–200% · 2560×1600 175/200% · 라이트/다크)으로 반복 확인했다. 정제 ISO 아티팩트를 7일 보존하고 fixture를 함께 올려 RC 아티팩트 만료(12-08 14:18 UTC) 뒤에도 정제를 이어갈 수 있게 했다.
작업 표시줄 중복 제거는 lxqt-panel 소스(2.1.4)를 읽기 전용으로 확인해 공개 Qt 객체(QuickLaunchButton의 동작 데이터 = desktop 파일, LXQtTaskGroup의 objectName = 창 클래스, LXQtTaskButton의 공개 슬롯)만 썼다. 첫 시험에서 고정 앱 실행 표시가 창 활성화 뒤 사라져, 팝업 안 창 단추의 표시 여부 대신 단추 수로 추적하도록 고쳤다.
캡처 · 분할 도구는 Ubuntu Qt 6.4에서 시작 직후 충돌했다(gdb: `QGuiApplication::screenAdded` 신호 안). `-fPIE` 실행 파일과 reduce-relocations로 빌드된 Qt의 메타 객체 복사 재배치 문제라 `-fPIC -pie`로 바꿔 해결했다.
실시간 테마 첫 시험에서 Control Center · 파일이 바뀌지 않았다. 감시기 설치 시점(스타일의 `polish(QApplication*)`가 항상 불리지 않음)과 파일 제자리 쓰기를 놓친 점을 고치고, lxqt-qtplugin이 먼저 넣은 부분 팔레트를 정확한 패밀리 팔레트로 채우게 했다. KWin 제목줄은 kdeglobals 변경 알림이 없어 따라오지 않아 `org.kde.kconfig.notify`를 보낸다.
QTerminal 강조 테두리 설정이 그동안 적용되지 않은 원인은 키 이름(`highlightCurrentTerminal`, 소문자 h)이었다.
Hiyori 저장소는 라이선스가 없어 색값 · 구성 원리만 참고했다(`docs/HIYORI_HERITAGE.md`).

## GUI 구현 2단계 — 실제 LXQt + KWin 세션 반복 검토

작업 환경에서 Qt 앱을 X11로 띄울 수 없어 GitHub Actions에서 기존 ISO를 다듬고 QEMU로 부팅해 장면별 QMP 캡처를 받는 `gui-review.yml`을 만들었다. 아티팩트 내려받기가 막혀 있어 캡처를 작은 JPEG로 작업 로그에 넣고 로컬에서 되살렸다. 첫 두 번은 장면 표시가 직렬 콘솔에 닿지 않아 실패했고(실제 원인: 사용자 세션이 ttyS0에 쓸 수 없음) 두 번째 직렬 포트로 바꿔 해결했다.
실제 화면에서 찾은 문제: KWin 단추 크기 4(매우 큼) · 가운데 제목 · 핀, 다크 도크가 배경과 같은 색, 알림이 도크 위에 겹침, 파일이 아이콘 보기 · 탭 막대 · 경로 입력란, 로그인 상자에 GTK 기본 모양(빌드 단계 stage-design이 GTK CSS를 덮어써 카드 CSS가 사라짐), Plymouth에 unit 이름 노출, 저장 공간 통계 단위 섞임. 모두 고쳐 다시 캡처했다.
로컬 Qt 6.8.2 소스 빌드에서 `QObject::findChildren`이 0을 돌려주는 현상이 있어(Debian Qt에서는 정상) 예시 모드 검사는 `children()` 순회로 구현했다.

## GUI 구현 1단계 — UI Kit와 Control Center (Claude Code)

PR #10 `7cfab2b`에서 `feat/claude-gui`를 만들고 PR #14 디자인을 적용했다. 작업 환경에 Qt 개발 패키지가 없고 패키지 설치가 막혀 있어 Qt 6.8.2 qtbase · qtsvg를 소스에서 직접 빌드(offscreen, `/opt/qt6`)해 실제 위젯을 그려 확인했다. Debian 13의 Qt와 같은 버전이다.
UI Kit는 컴포넌트를 스스로 그리도록 바꿨다(스타일 플러그인과 무관하게 시안과 같은 모습). Control Center는 외부 도구 실행 단추 목록에서 시안의 카드 · 설정 줄 · 통계 · 상태 화면 구조로 재작성했고, 외부 도구는 각 페이지의 해당 줄 또는 머리 동작으로 남겼다. 시안과 캡처를 같은 크기로 겹쳐 머리 여백 · 카드 간격 · 속성 행 간격 · 반응형 배율 카드를 맞췄다.

## v2 Preview 설치 및 인증 검증 완료

기존 703b815 ISO를 재사용해 3582e99 이미지를 만들었다. Qt 6.8.2에서 정적 UI Kit를 별도 소비자로 연결하고 팔레트·카드·사이드바를 확인했다. ScreenGrab은 공개된 저장 옵션으로 임시 디렉터리에 실제 PNG를 생성하고, 게스트가 APT 결과를 보내기 전에 VM이 종료되지 않도록 증거 수집 순서를 수정했다. [Actions 47742101441](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47742101441)의 여섯 작업이 통과했다. 같은 ISO로 확인했으며 빌드 도구는 이후 greeter만 변경할 때 실제 initrd 입력을 비교한다.

## 디자인 시스템 v2 통합

PR #10에서 디자인 원본 PR #11 `d103acbf7ec9e57ef62eebda72fe2c91d66bda59`와 PR #12 `f87fe4b12b52515a2b1817728ed296c37c46d947`를 사용한다. 앱용 토큰으로 Qt 팔레트와 공통 치수를 생성한다. Control Center가 정보 카드, 반응형 사이드바, 제목 체계 및 F6 영역 이동을 사용한다. Debian 패키지의 정적 Pretendard와 중복되지 않도록 기존 OFL Variable 원본을 유지한다. 비교 기준은 703b815 ISO다.

## 2026-12-07 · LXQt/KWin 및 디자인 v1 통합

PR #11 d103acb의 원본 토큰과 SVG를 PR #10에 도입했다. 정적 Qt Widgets 라이브러리의 첫 소비자는 Control Center다. 세부 컴포넌트는 후속 디자인 명세와 실제 화면 검토를 거친다.
기존 빌드 47733866710(3335a8c)의 LXQt 세션 2.1.1-1, KWin 6.3.6-1+deb13u1, BIOS/UEFI Live 화면 검증 통과. 설치 회귀 작업은 둘 다 실패했다. BIOS에서 디스크 부팅·그래픽 로그인·잘못된 암호 거부·정상 인증은 통과했으나 자동 잠금과 파일·캡처·APT 검사가 실패했다. 원본 ISO와 로그는 비교용으로 보존한다.

## 2026-12-07 — 올라운드 그래픽 구성 비교 구현

47681170905: APT 수정으로 첫 baseline의 signed package 준비와 정상 poweroff가 완료됐다. 이후 종료된 QMP socket의 buffered close가 BrokenPipeError를 던지는 호스트 정리 오류로 중단됐다. 종료 후 촬영을 요청하지 않고 close의 정상 연결 종료를 안전하게 처리하도록 수정했으며 Linux Unix socket 회귀를 경량 검사로 분리한다. UART 완전 프레임 검사는 Windows PASS, 실제 Unix socket 검사는 Linux에서만 수행한다. 일반 제품 installer_apt가 존재하는 새 ISO에서는 CI sources 덮어쓰기를 생략하여 최종 설치 기본값을 실제로 검증한다(구 ISO만 검증된 기존 fixture 보정 사용).

Azure 공통 토큰에서 Breeze/KDE 표준 Light/Dark .colors 자산을 생성하도록 추가했다. 새 테마 엔진·상주 서비스 없이 Qt/KDE에서도 기존 브랜드를 재사용한다. 정상/선택/상태 글자 대비를 검사했고 Dark 선택 배경에서 낮았던 coral 상태 글자를 별도 읽기용 토큰으로 조정했다. 생성 일관성·Light/Dark 대비·기존 설정 복원 검사 PASS이며 실제 비교/제품 화면 승인과는 구분한다.

일반 새 설치의 업데이트 경로도 보완했다. Debian Installer의 기존 finish-install 단계에서 네트워크 binary 저장소가 없을 때만 공식 Deb822 Stable/updates/security 기본값을 제공한다. 기존 .list/.sources 사용자 미러는 바이트 그대로 유지하고 제거된 설치 미디어의 CD-ROM 항목은 주석으로 보존한다. 서명 keyring을 명시하고 계정·파티션·PAM·보안 우회·부팅 상주 서비스는 추가하지 않는다. Python 표준 RFC822 파서를 재사용하며 Python3는 이미 사용하던 제품 런타임을 명시적 의존성으로 고정한다. 임시 target에서 미디어 전용·사용자 미러·멀티라인 Deb822·disabled/source-only·반복 적용 검사 PASS. 실제 새 installer initrd는 다음 선택 구성 ISO에서 검증 전까지 IMPLEMENTED다.

47680119796에서 원문 원인을 확보했다: 첫 준비가 16초에 종료됐고 APT가 CD-ROM 저장소만 참조해 Release 파일 오류가 났다. 그래픽 후보는 여전히 실행 전이다. 기존 CLI 설치 fixture는 공식 Debian3개 저장소 파일을 target에 복사하지만 desktop late_command에서 그 한 줄이 빠져 있었다. 이를 재사용하며 remaster의 마지막에 해당 파일을 확실히 매핑했다. 서명·유효기간 검증은 유지한다. e6 빌드 메타데이터의 Live sources에는 이미 HTTPS trixie/trixie-security/trixie-updates가 존재한다. 일반 대화형 설치의 최종 APT 상태를 이 CI 보정으로 인증하지는 않으며 최종 제품 검사에서 별도로 확인한다.

47ff0f2는 EXIT 간접 호출의 ShellCheck 경고로 경량 단계에서 차단됐고 VM은 시작되지 않았다. 기존 trap 패턴에 맞춰 수정한 49ddd53 / Source 47679942132 PASS를 먼저 확인한 뒤 재사용 비교를 요청한다. 프로필 쓰기 도중 중단된 pending 상태를 덮어쓰지 않고 원래 설정으로 복구하는 추가 임시 폴더 검사도 PASS다.

47676989365 FAIL: 재사용 ISO 설치는 174초 PASS, 디스크 커널/시리얼 로그인 프롬프트까지 부팅했다. 그러나 첫 baseline 준비의 결과 신호가 900초 동안 없어서 후보 3개는 안전하게 실행하지 않았다. 후보 자원·디자인·인증 실패로 해석하지 않는다. 준비 서비스의 조기 실패가 stdout journal에만 남는 빈틈을 보완해 setup/단계 표식·기존 journal/로그를 메시지별 ttyS0 재개방으로 전달하고, DHCP 준비를 기다린 뒤 APT에 개별 네트워크 제한을 적용한다. 준비 중에도 기존 QMP 촬영을 연결하며 준비 진입이 없으면 90초에 종료한다. 제한 시간 연장이 아니며 아직 근본 중단 원인은 미확정이다. 동일 조건을 무작정 재시도하지 않고 이 수정으로 다음 실행에서 원문 오류를 확보한다.

전원/배터리의 읽기 전용 감지와 추천을 추가했다. 배터리 방전 시 Eco, 낮은 메모리에서는 Lite를 참고로 제안하되 저장된 수동 선택을 덮어쓰지 않는다. AC/배터리 fixture와 설정 복구 테스트 PASS. 저장장치 개요에서는 미디어 없는 가상 플로피 슬롯을 제외하며 실제 마운트/USB/시스템 보호 경계는 유지한다.

Debian main/non-free-firmware 범위에서 Intel 마이크로코드·그래픽/SOF, Nouveau용 NVIDIA 펌웨어 및 Atheros/MediaTek/Broadcom 무선 펌웨어를 명시적으로 보완했다. AMD/Intel/Realtek 기존 지원은 유지한다. 독점 NVIDIA DKMS·외부 드라이버 저장소·기기별 강제 전력 정책은 추가하지 않는다. 패키지 제공 범위는 공식 Debian13 자료로 확인했고 최종 이미지 빌드 시 용량/가용성/라이선스와 회귀를 수집한다. 실기기 호환성 PASS 주장이 아니다. 제어 센터의 CPU 전원 드라이버는 벤더 공통 정보를 먼저 표시하고 AMD P-state는 AMD에서만 표시한다.

29cc903 System Profiles 제어 센터는 Source 47677505657 및 Native 47677501041 PASS. 그래픽 비교 47676989365는 같은 e6 ISO 설치를 마치고 후보 실행 중이다. FeatherPad 공식 설정 darkColorScheme을 Azure Light/Dark와 함께 적용·백업해 Dark에서도 편집 영역이 흰색으로 남는 기본값을 개선했다(열린 미저장 문서는 재시작하지 않음). 색상·복원 로컬 검사는 PASS, 실제 화면은 후속 확인이다. ScreenGrab 공식 2.9.0 저장 단축키는 Ctrl+S가 맞음을 확인했고 초기 캡처 중 창 숨김/복원 이후 포커스를 다시 맞추도록 CI 입력만 보완했다.

System Profiles의 사용자 제어 인터페이스와 on-demand 도구를 구현했다. Balanced/Performance/Eco/Lite 선택, KWin 지원 감지, 애니메이션/선택 효과 설정, 사용자 설정 보존, 적용 실패 시 바이트 단위 복원 및 중단 복구를 제공한다. Qt 제어 센터에서 미지원 시 적용을 비활성화한다. 별도 상주 프로세스·sysfs 쓰기·하드웨어 전원 변경·인증 수정은 없다. 자동 전환은 기본 꺼짐이며 현재 수동 기능만 제공한다고 명시한다. Windows 임시 폴더에서 적용/복원/쓰기 실패/미지원 거부 테스트 PASS; 실제 KWin 적용은 비교 후 검증 전까지 IMPLEMENTED로 유지한다.

기존 e6fb37c ISO(47666175080, SHA256 5029260bd3c0d177f2c3b775a1a3b08dc69bad3a6c6ca490293daf0a796b4a00)를 한 번 설치하고 읽기 전용 backing + 후보별 qcow2 overlay에서 baseline / Picom / KWin / 최소 Plasma를 비교하는 Actions를 추가했다. 후보 ISO 빌드는 하지 않는다. 2vCPU/4GiB/BIOS/VGA/1280×800/1x, 설치 후 cold boot 및 같은 앱 warmup/유휴 수집기를 재사용한다. 비교는 현재 소스 전체가 ISO에 들어갔다는 주장이 아니며, 실기기 GPU/전력·후보 잠금/절전 승인은 별도다. Plasma 실험 디스크에 남아 있는 비활성 LXQt 패키지 비용은 최종 최소 Plasma ISO 비용으로 간주하지 않는다.

기존 앱 테스트의 부분 UART 프레임을 완성된 JSON으로 읽던 수집 오류를 개행 완료 후 파싱하도록 수정했다. 불량 프레임은 기능 FAIL로 기록하고 이후 인증 검증을 계속한다. QTerminal 실제 붙여넣기 단축키, XIM 경로 입력 간격, 독립 FeatherPad 창, 다운로드 바이트 완료 대기 및 장면 이름도 수정했다. 47671326887의 부분 앱 성공 증거를 전체 앱/인증 PASS로 승격하지 않는다. 로컬 Python 구문·Azure 토큰·디자인 생성·파일 기본값·완전/부분 시리얼 프레임 검사는 PASS. Windows cp949 기본 인코딩 때문에 실패한 디자인 검사 한 곳은 명시적 UTF-8로 수정했다. Linux 경량 검사와 실제 비교는 Actions 결과를 기다린다.

## 2026-12-06 — 일상 사용 Preview 후속 구현 시작

- PR6 adbac6e / d5af867 ISO와 측정값을 `.ci/preview-baseline.json`에 고정하고 후속 브랜치에서 보존한다. main 46d0b4a 및 PR4/5/6은 병합하지 않는다.
- PCManFM-Qt 파일 엔진을 유지하고 도구 모음·탭·즐겨찾기 기본값 및 독립 저장장치 개요를 통합한다. Qt6 on-demand Control Center로 기존 LXQt 설정·Phase4A 읽기 전용 진단·공식 APT UI를 연결한다. 새로운 인증·파일 연산 엔진은 작성하지 않는다.
- 알림 X Shape 영역과 이벤트 기반 부팅 상태를 개선한다. 계산기/캡처는 Qt6 기존 앱을 사용하고 Bluetooth 매니저의 트레이 자동 시작을 억제한다. 구현/기능 검증은 진행 중이며 VM 통과로 기록하지 않는다.

- 2026-12-06: Public 저장소 개발 계획 및 AI 운영 규칙 초기화. 아직 ISO 빌드/실기기 테스트 없음.
- 2026-12-06: Phase 1 로컬 개발 전환 착수. 기존 문서 8개와 clean main을 확인하고
  `feat/phase1-local-actions` 브랜치를 생성했다. GitHub CLI 인증/저장소 쓰기 권한/Actions 허용 상태 확인.
  샌드박스 안의 DNS 제한을 실제 토큰 오류로 취급하지 않고 정상 네트워크에서 인증을 확인했다.
- 2026-12-06: Debian 13 CLI Live 기준선, BIOS/UEFI ISO, 고정 Action SHA와 최소 read 권한,
  경량 검사, 단기 아티팩트, 커밋/패키지 manifest 및 SHA-256을 구현했다.
  Ubuntu 도구 버전의 영향을 줄이기 위해 Debian chroot 안에서 공식 Debian live-build를 사용한다.
  Debian 서명 키는 공식 키링 패키지를 SHA-256으로 검증하며 APT 서명 검증을 유지한다.
  QEMU는 Actions 러너에만 설치하고 TCG로 실제 ISO의 두 펌웨어 부팅을 검사한다.
  설치/네트워크/GUI/실기기 검증과 비트 단위 재현성은 아직 주장하지 않는다.

- 2026-12-06: 기반을 Debian 13 Stable 기본 커널로 확정. Backports는 근거 기반 비교 실험으로 제한. OLED/Lenovo/AMD 전력 최적화 및 동일 기기 비교 기준 추가. Codex Cloud 연결 장애에 대응하여 로컬 소스 개발 + GitHub Actions 빌드 방식을 채택. 아직 실기기 결과 없음.
- 2026-12-06: origin/main 4c07dd7을 병합하고 AGENTS.md 및 마스터 계획을 다시 읽었다. Debian 13 Stable 기본 커널/공식 펌웨어 정책과 전력 실측 지침을 보존했다. 문서 충돌은 양쪽의 정책 및 개발 이력을 모두 유지해 해결했다. 정상 설치/부팅을 우선하며 Backports·디자인·자체 기능은 추가하지 않는다.
- 2026-12-06: 첫 ISO 실행 [47575676395](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47575676395)은 FAIL. Debian 패키지/Live rootfs와 부트로더 준비 후 사용자 binary hook의 경로 검사에서 실패했다. Debian 공식 live-build 소스를 확인해 binary hook의 현재 디렉터리가 이미 `binary/`임을 확인했고 중복 접두사를 제거했다. 경량 CI에 실제 hook 실행 디렉터리 회귀 검사를 추가했다.
- 2026-12-06: Debian 공식 텍스트 Live Installer를 포함하고 Stable 기본 `linux-image-amd64`/Backports 비활성화를 명시했다. Actions에만 새 폐기용 qcow2 디스크의 BIOS/UEFI 설치 및 ISO 제거 후 부팅 검사를 추가했다. 자동 파티션·계정 fixture는 CI용 복사본에만 삽입하고 배포 ISO에는 포함하지 않는다. 일반 사용자 권한에서 Git 메타데이터를 수집하도록 정리하고 push/PR 경량 검사 중복도 제거했다. 재빌드/설치 결과는 확인 전까지 NOT TESTED.

- 2026-12-06: Kokage Essentials 기본 앱 전략 추가. Kokage Files를 우선 대상으로 지정하고 PCManFM-Qt 기반 확장, 공통 디자인, 기존 경량 앱 선정과 실측 기반 자체 구현을 지시. 아직 실제 앱 구현/측정은 수행하지 않음.
- 2026-12-06: 추가 갱신된 origin/main 8c177fa을 병합하고 AGENTS.md 및 마스터 계획을 재확인했다. Kokage Essentials 정책을 보존하며 최소 ISO 이전에 앱 제품군으로 범위를 확대하지 않는다. 문서 변경만 반영하므로 진행 중인 ISO 빌드는 중복 실행하지 않는다.
- 2026-12-06: [실행 47576845916](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47576845916)에서 ISO 빌드/체크섬/BIOS+UEFI 부트 카탈로그는 PASS. ISO 1,119,682,560바이트, Stable 커널 6.12.118-1. 두 펌웨어 모두 Live 사용자 생성 누락(`id: live: no such user`)으로 readiness FAIL, 설치 검사는 실행하지 않았다. 공식 live-config 소스와 패키지 정보를 확인해 추천 의존성인 user-setup을 명시적으로 추가하고 빌드 시 필수 실행 파일을 검사했다. 게스트 실패 마커로 불필요한 5분 대기를 줄이고, 빌드/Live/설치 잡을 분리해 빌드 ISO 보존과 실패 검증 잡만의 재실행을 가능하게 했다. BIOS/UEFI 검증은 표준 Ubuntu 매트릭스에서 각각 실행한다.

- 2026-12-06: 대표 테마 Kokage Azure 기획 채택. 공개 이미지 컬러 #5195E1을 바탕으로 독자적인 Light/Dark 팔레트와 접근성·OLED·권리 준수 기준을 추가. 테마 구현 및 대비/성능 실측은 아직 미수행.
- 2026-12-06: 추가 갱신된 origin/main 618b561을 병합하고 AGENTS.md 및 마스터 계획을 재확인했다. 최신 기본 앱/테마 정책을 보존하되 최소 ISO 설치/부팅 검증을 우선하고 기능 범위를 확대하지 않는다. 문서 변경만 반영하므로 진행 중인 ISO 빌드는 중복 실행하지 않는다.
- 2026-12-06: 경량 CI 47579019470에서 오류 보고 trap의 지역 변수에 ShellCheck SC2154가 발생해 별도 종료 처리 함수로 정리했다. 경량 검사를 공통 check-source.sh로 통합하고 ISO 빌드의 첫 단계에도 적용하여 lint 실패 시 전체 빌드를 시작하지 않도록 했다. 해당 수정으로 이전 진행 빌드는 중복 실행 취소하고 새 커밋에서 재검증한다.
- 2026-12-06: [47579357662](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47579357662)의 빌드와 BIOS/UEFI Live readiness는 PASS(각 TCG 72/60초). user-setup 1.107 포함 확인. 설치는 TCG 900초 제한으로 FAIL이며, UEFI 콘솔에서 GRUB 설치와 late_command 완료 후 update-initramfs/remove-live-packages까지 진행한 것을 확인했다. 입력 대기 오류로 단정하지 않고 설치 예산을 1800초로 조정했다. 기존 KVM 장치가 있으면 기존 kvm 그룹 권한으로 사용하고, 없으면 TCG로 검증한다. Windows 도구나 장치 권한은 변경하지 않는다. SHA-256과 OS 레시피 동일성을 검사한 기존 ISO 재사용 워크플로로 재빌드 없이 설치를 재검증한다.
- 2026-12-06: 재사용 검증 47582267642에서 경량 검사/OS 레시피 동일성/고정 SHA-256은 PASS. 러너에 KVM 장치가 있었으나 `sudo -u runner -g kvm` 직접 전환은 비대화식 권한으로 허용되지 않아 설치 시작 전 FAIL. 허용된 root 명령으로 runuser를 호출해 일반 UID와 기존 kvm 그룹으로 실행하도록 수정했다. sudoers/장치 권한 변경 및 로컬 도구 설치는 하지 않는다.
- 2026-12-06: [재검증 47582573310](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47582573310)에서 BIOS/UEFI 모두 설치 및 ISO 없는 디스크 부팅 PASS. KVM, 2 vCPU/2048 MiB/새 12 GiB qcow2 각 1회. 설치 135/165초, 디스크 부팅 각 12초. ext4 루트/일반 tester 계정/커널 6.12.118+deb13-amd64를 실제 게스트 마커에서 확인했다. 루트 df 사용량은 BIOS 1,675,440,128 / UEFI 1,689,620,480 bytes(ESP·swap 등 별도 영역 제외). 실기기 성능으로 해석하지 않는다.
- 2026-12-06: Phase 1 최소 CLI ISO/CI 기준선 완료. ISO 소스 51a081b 및 검증 코드 2070391을 분리해 추적하며, 원본 SHA-256 c1b2a87b8711f2d24aea4f32ac61d2c7e058eb53bdfc3f38ce00fce2269cb0f7와 OS 레시피 동일성을 확인했다. 최종 fetch에서 main 618b561 이후 추가 변경이 없었고 PR은 충돌 없이 병합 가능했다. 상태/벤치마크/해결 문제/로드맵/설치 안내를 갱신했다. 대화형 로그인·설치 후 네트워크·Secure Boot·실기기·PSS/CPU/전력은 NOT TESTED. 다음은 LXQt 및 한국어 입력 기준선이며 테마/자체 앱은 이후다. PR 병합 또는 Release 배포는 수행하지 않았다.
- 2026-12-06: 사용자 승인에 따라 PR #1 최종 SHA c9459df, 최종 경량 CI, 원본 ISO/Live 검사 및 KVM 설치 재검증을 재검토했다. 검증 소스 동일성, read-only Actions 권한, CI 전용 ISO 복사본의 파티션/계정 경계, 토큰/개인 경로 부재를 확인하고 병합했다. 병합 main 6e9f19f에서 feat/phase2-minimal-lxqt 브랜치를 생성했다.
- 2026-12-06: Phase 2 LXQt/Openbox/X11, LightDM, PCManFM-Qt, 한국어 번역/Noto CJK/Fcitx5 Hangul, NetworkManager/nm-tray 및 PipeWire/WirePlumber 기준선을 구현했다. 추천 패키지는 계속 비활성화하고 필수 47개 패키지를 Debian 공식 색인에서 확인했다. ifupdown/ISC DHCP, 중복 입력기/오디오 서버 등은 배제한다. 기본 설정은 업스트림 drop-in/skel로 분리해 향후 Azure/Essentials 적용 경계를 마련했다.
- 2026-12-06: CI 전용 Qt 한글 입력 probe와 QMP 키 입력/화면 캡처, 일반 greeter 로그인, 가상 네트워크/오디오, Phase 1 동일 자원 비교 및 PSS/RAM/CPU/서비스 수 측정을 추가했다. 검사 코드/계정/자동 파티션은 일반 rootfs/ISO에서 제외하는 빌드 검사를 추가했다. 실제 빌드와 GUI 검증 결과는 아직 NOT TESTED이며 Actions에서 검증 후 갱신한다.
- 2026-12-06: 최초 Phase 2 실행 47587373170은 ISO 생성 전 ShellCheck에서 차단됐다. dpkg 형식 문자열/컴파일러 인수 배열/반복 변수/명시적 실패 분기와 측정 필터를 수정했다. 전체 빌드를 시작하기 전에 공통 경량 검사가 실행되는 경계가 정상 작동함을 확인했다.
- 2026-12-06: 47587587735에서 실제 ISO 빌드/CI 혼입 방지 검사 PASS. ISO 1,437,204,480 bytes(약 1.339 GiB), chroot 논리 크기 2,602,152,856 bytes. 패키지 비교에서 Phase 1의 :amd64 표기와 현재 Package 표기를 정규화해 잘못된 추가/제거 집계를 수정했다. 실제 패키지는 257→691개(+436/-2). nm-tray-l10n의 필수 의존성으로 Qt 5 번역 데이터가 포함되지만 Qt 5 실행 라이브러리/입력 프런트엔드는 없다. 그래픽/설치 검증은 진행 중이다.
- 2026-12-06: 같은 실행의 Phase 1 동일 자원 측정은 PASS(PSS 평균 30,980 KiB, CPU 약 0.0167%, 시스템/사용자 서비스 10/0). 두 Live 그래픽 검사는 입력 probe 완료 대기로 FAIL. 실제 스크린샷에서 LXQt/한국어 표시는 확인했으며, 실제 probe 준비 없이 준비 신호를 내보낼 수 있던 CI 경계를 수정했다. 실행 파일은 일반 실행 경로 /opt로 분리하고 세션 준비 대기, 사용자 로그/실패 화면, 명시적 실패 처리를 추가했다. MemTotal을 수집해 RAM 사용량을 계산하고 CPU 모델도 기록한다. OS 레시피/컴파일된 probe 소스 동일성 및 고정 SHA-256을 검사해 원본 ISO를 재사용한다.

- 2026-12-06: 47589563615 BIOS/UEFI 설치 원본 시리얼을 재확인했다. 두 환경 모두 C/English만 제공하는 Select a language 화면에서 입력 대기했으며 설치 시작 전 1800초가 소진됐다. Phase 2 CI가 ko_KR 설치 언어를 강제한 회귀로 판단하여 설치 preseed/커널 인수를 Phase 1의 en_US.UTF-8로 복원했다. 설치 완료 late_command에서 한국어 locale 생성/기본값을 설정하고 실제 한국어 LXQt/Fcitx5 검사는 그대로 유지한다. OS 레시피/패키지/제한 시간은 변경하지 않고 기존 ISO를 재사용한다. 실제 설치/로그인 재검증은 진행 예정이며 PR #2 병합 및 Phase 3은 보류한다.

- 2026-12-06: 수정 788bac8의 [원본 ISO 재사용 검증 47600548071](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47600548071) 전체 PASS. BIOS/UEFI 설치 141/144초, ISO 없이 디스크 부팅 후 실제 greeter 비밀번호 로그인과 UID 1000 한국어 LXQt/한글 입력/네트워크/가상 오디오 성공. 설치 루트 2,530,271,232/2,544,619,520 bytes, 유휴 RAM 423.04/413.59 MiB 및 PSS 344.93/343.46 MiB. 화면과 JSON을 재확인했고 한국어 실제 입력 문자열 일치도 검사했다. 실패 원인은 제한 시간이나 GUI 패키지 비용이 아닌 텍스트 설치기의 미지원 한국어 선택 대기였다. ISO/1800초 제한/데스크톱 패키지는 유지했다. 로컬 생성 fixture 4개(BIOS/UEFI × CLI/desktop) 언어 경계 검사 및 경량 CI PASS. 상태/벤치마크/문제를 갱신하며 PR #2는 초안으로 보존, 병합·Phase 3은 수행하지 않는다.

- 2026-12-06: PR #2 최종 2485304의 경량 검사, 원본 ISO/컴파일된 probe/테스트 소스 동일성, read-only Actions 권한 및 CI 전용 계정/preseed 분리 검사를 재확인하고 사용자 승인에 따라 병합했다(main 8b4a900). Phase 2 기준선 JSON과 Git 태그를 보존하고 feat/phase3-measured-optimization에서 Phase 3 시작. 첫 후보는 필수 패키지/서비스를 유지하면서 배터리·덮개 없는 새 세션의 LXQt 경고와 빈 quicklaunch 영역만 정리한다. 같은 러너에서 Phase 2/3 ISO의 BIOS/UEFI Live·설치·실제 로그인 회귀와 동일 측정 도우미를 순차 실행하도록 구성했다. 의존성/서비스/자동 시작, CPU/PSS/RAM, cpu_idle trace 및 interrupt/context-switch 대체 지표, 커널 이후 세션 준비/앱 창 생성 시간을 수집한다. 실측 전 개선 효과는 주장하지 않으며 VM 전력/실기기 지원은 별도다.

- 2026-12-06: Phase 3 [47602702682](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682) 전체 PASS. 후보 ISO를 한 번 빌드하고 Phase 2 원본과 같은 러너에서 BIOS/UEFI 각각 Live/설치/실제 그래픽 로그인/한국어 입력/네트워크/오디오 8프로필을 순차 검증했다. ISO 크기 1,437,204,480 bytes 및 패키지 691개/버전 동일. 배터리 미탑재 경고·첫 실행 안내와 빈 quicklaunch 영역 제거를 화면으로 확인했다. 후보 설치 RAM 413.10/416.54 MiB, PSS 340.22/340.21 MiB, 서비스 14/9 유지. 실제 CPU idle-exit 이벤트 3×10초 수집, overrun 0. PSS -4.04/-7.20 MiB 관측이나 RAM/CPU/wakeup/실행 시간의 작은 차이는 통계적 속도·전력 개선으로 주장하지 않는다. 의존성/서비스/자동 시작 분석 결과 안전한 패키지·서비스 제거 근거가 없어 필수 기능을 유지했다. 후속 AMD 실기기·전력 및 Azure의 분리 측정/복구 조건, 상태/벤치마크/요약 JSON/PR을 갱신한다. 추가 ISO 재빌드나 로컬 가상화 설치는 없었다.

- 2026-12-06: 사용자 합격 판정 후 PR #3 최종 d258de6의 경량 CI와 47602702682 실측 소스 동일성/보안 경계를 재확인하고 병합했다(main 46d0b4a). phase3-baseline 태그 보존 후 Phase 4A→Azure→최초 Alpha→실기기 전력 최적화 순서로 조정했다. Phase 4A 일회성 읽기 전용 진단 CLI를 구현했다. 식별자 수집·sysfs 전력 정책 쓰기·자동 권한 상승·네트워크 요청·상주 프로세스는 없고, µWh/µW/전류전압 환산/방전 구간/미지원·권한·개인 정보 제외·무변경 fixture 검사 PASS. 실제 Linux VM/기기 실행은 후속 빌드 검증 전까지 미검증이다.

- 2026-12-06: Azure Light/Dark를 기존 LXQt/Fusion 팔레트·Openbox·GTK3 정적 설정으로 구현했다. 마스터 팔레트의 가독성/링크/포커스 대비, 원본 SVG의 외부 참조 제외, Qt root INI 호환, 기존 Openbox 바인딩 보존 및 적용/정확 복구 fixture PASS. 독자적인 추상 SVG 배경/아이콘/창 장식/로그인과 명시적 Kokage 시작 버튼, 40px 패널, 한국어·벡터 HiDPI를 준비했다. 별도 상주 테마 엔진은 없고 전력 정책은 그대로다. 누락된 libfm-qt/liblxqt 번역 데이터만 추가한다. 실제 VM 전후/Light·Dark·1x·2x/GTK/로그인 검증은 후속 Actions에서 수행한다.

- 2026-12-06: Alpha 첫 실행 47608373220은 ISO 생성 전 소스 검사에서 차단됐다. 같은 커밋의 로컬 reusable iso.yml 호출을 외부 Action으로 판단한 검사기를 수정해 해당 고정 저장소 경로만 허용했다. 외부 Action SHA 고정, read-only 토큰 및 재사용 ISO 소스/해시 검사는 유지한다. 전체 빌드는 아직 수행하지 않았다.

- 2026-12-06: 진행 중 Alpha 빌드 47608565074를 대비 검사에서 발견한 Light ANSI 파랑 2.9:1 문제 때문에 완료 전에 취소했다. Light의 텍스트용 ANSI 색을 별도로 어둡게 조정하고 전경/ANSI1~7 대비 4.5 검사에 추가했다. 2x용 Openbox 14px 버튼/확대된 패딩·글꼴 및 선택형 --scale 설정을 추가했고 기본값은 강제 배율 없이 기존 동작을 유지한다. 테마 전환/복구와 HiDPI 설정 보존 fixture PASS. 실제 생성 완료 ISO는 아직 없으며 수정 후보를 한 단위로 빌드한다.

- 2026-12-06: 47609143500에서 Alpha ISO 빌드/계정·preseed 혼입 방지 PASS. ISO 1,437,204,480 bytes, SHA256 1903f4edcf5e86dee975eda474efd27210a2bc060e611c6cbaaf686c8c5cf618. 691→693개로 번역 데이터 libfm-qt-l10n/liblxqt-l10n만 추가됐고 기존 패키지 버전은 같다. 원본 ISO/컴파일 probe 소스 동일성+고정 해시로 동일 Alpha의 기본 외형/Dark/Light 분리 측정 및 Light greeter 실제 로그인 검사를 추가한다. 이것은 CI 복사본만 변경하며 제품 이미지 재빌드는 하지 않는다. 시작 메뉴 단축키는 업스트림 2.1.4의 Alt+F1을 사용해 실제 메뉴 화면을 수집한다.

- 2026-12-06: 61b8703 후보의 실제 1x/2x Light/Dark 화면·한글 입력·Qt/GTK 색/배율은 통과했다. 화면에서 시작 로고 누락을 발견하고 Debian 공식 파일 목록과 설치 manifest를 대조해 qt6-svg-plugins 및 librsvg2-common 누락을 확인했다. 남은 47609143500/47610057539 검사를 취소하고 필요한 로더만 추가한다. Qt QIcon/SVG 포맷과 GTK pixbuf의 실제 로고 렌더링을 합격 조건에 추가했다. 핵심 XDG 폴더 아이콘도 같은 원본 스타일로 맞췄고, 진단 보고서의 미지원 기능을 명시적 표와 간단한 터미널 요약으로 보강했다. 이미 확인한 이전 후보의 수치를 최종 결과로 사용하지 않는다.

- 2026-12-06: 47611203717의 모든 실제 VM 잡(build, BIOS/UEFI paired, Light/Dark 1x/2x)은 PASS, 마지막 보고서만 Phase 3 기준선에도 Azure 로고를 요구한 선택 오류로 FAIL이었다. 조건을 Azure에만 유지하도록 수정했고 저장된 아티팩트로 보고서만 재생성한다. 47612177987 순수 외형 비교 및 Light greeter BIOS/UEFI 로그인은 전체 PASS. Light hot-switch의 PCManFM PSS +약34MiB를 분리 확인하기 위해 같은 ISO를 로그인 전 Light 설정으로 측정하는 별도 CI를 추가한다. 제품/컴파일 probe 소스는 바뀌지 않으며 설치 회귀나 ISO 빌드는 반복하지 않는다.


## 2026-12-06 재개 점검: 기능 증거 보존 / 디자인 재설계

- Phase 4A: PASS (읽기 전용 Linux VM 및 fixture). 실제 AMD/Lenovo/배터리는 NOT TESTED, 전력 정책 변경 없음.
- 기존 Azure: 기능 PASS, 디자인 FAIL(총괄 검토). 단순 테마를 제품 완성으로 판단하지 않는다.
- 원본 47611203717은 모든 VM 잡 PASS, 보고서 범위 오류로 전체 FAIL이라는 이력을 유지한다. 수정된 보고서와 cold Light 검사는 47614761040 전체 PASS. 원본 ISO 재빌드·설치 반복 없음.
- Cold Light BIOS/UEFI RAM 437.13/422.37 MiB, PSS 342.88/343.10 MiB, 서비스 14/9. Hot-switch PSS 증가가 최초 로그인에서는 재현되지 않았다. 캐시 원인 확정은 아님; 로그인 전 구성과 전환 직후 측정을 구분한다.
- 기존 2x(1920×1200) Dark/Light RAM 522.14/526.37 MiB: 500 MiB 목표 FAIL. 1x와 다른 화면 조건이며, 같은 2x 기준선 비교 및 개선 필요.
- Phase 5A: 토큰·풍류 추상 로고 후보·여러 색상 아이콘과 비교 시트. Phase 5B: 상단 상태 표시줄/하단 중앙 앱 패널, 기본 위젯·인증·실제 부팅 UI와 화면 검증.
- 기능/디자인 상태를 분리하고 디자인 총괄 승인 전 PR #4 병합 및 Phase 6 진행 보류. 원본 기능 기준선 .ci/azure-functional-results.json, cold Light .ci/azure-cold-light.json 보존.
- VM 화면은 실제 결과로만 제출한다. 미구현·미검증 항목은 별도 표기한다. 상주 서비스 추가 금지, 실기기 전력 최적화는 Alpha 이후 별도.

- Phase 5A/5B 후보 01: 토큰 원본, 바람·수관 추상 로고 3안, 다색 24-grid 아이콘/선형 대안, 비교 시트, 두 패널, 작은 Qt Fusion 기반 네이티브 어댑터 및 실제 상태 이벤트만 쓰는 Plymouth를 구현했다. VM 디자인 총괄 승인은 미수행. SDK는 외부 빌더 전용이며 제품에 개발 도구를 넣지 않는다. 설치/잠금 및 같은 1x/2x 조건의 기존 ISO와 새 후보 비교를 한 번의 빌드 뒤 수행한다.

- 공식 패키지 파일/의존성 확인에서 Plymouth 문구·암호 표시용 plymouth-label이 core 패키지와 분리됨을 확인했다. 불완전한 47618452999 빌드는 완료 전에 취소하고 필수 런타임만 추가했다. Qt 경계 색도 토큰 원본에서 읽도록 정리하고 제품 SDK 혼입 방지를 강화했다. 원인 없는 동일 재실행이나 제한 시간 증가는 하지 않는다.

- 불필요한 ISO 재실행 방지를 위해 Phase 5 워크플로는 명시적인 .ci/phase5-request.json 변경에서만 push 실행하도록 조정했다. 재사용 시 고정 소스/해시/컴파일 probe 및 native 소스 동일성을 검사하고 visual/regression/installed 범위만 선택할 수 있다. 실행 중 47618784335는 취소·재시작하지 않는다. 이전 Alpha 증거 재검토도 명시적 요청으로 한정한다.

- 47618784335: 빌드/일반 ISO 혼입 방지/Light·Dark 1x·2x 입력·Qt·GTK·네트워크·오디오 PASS. RAM 후보 Dark/Light 1x 424.68/426.85MiB, 2x 494.13/494.10MiB로 목표 내. 원본 화면에서 무컴포지터 ARGB 검은 모서리·패널 우측 빈 공간·빈 즐겨찾기를 발견해 개선한다. 설치와 로그인 후 기능 마커는 모두 존재하지만 잠금 최종 잡은 FAIL: 실행기의 350ms 검색 갱신 전 Enter 전송으로 명령/설정 캡처가 한 단계씩 밀렸다. CI 입력 대기와 실제 설정 프로세스·seat 전환 검사를 보강하며 제한 시간은 늘리지 않는다.
- 기존 ISO 47620205914 initramfs 분석 PASS: 119183164→159684139 bytes, 글꼴 +1107966 bytes, 펌웨어 124715325→207748059 bytes, 모듈 32152031→38819724 bytes(해제 후 크기). NVIDIA GSP 펌웨어 등 조기 그래픽 초기화 자산 증가를 확인했다. ISO는 rootfs 안과 Live 부팅용 initrd를 함께 담는다. 호환성 검증 없이 그래픽 펌웨어를 제거하지 않고 1.415GiB 후보를 유지한다.
- 새 후보는 기존 698개 패키지·커널·initrd·설치기를 재사용하고 작은 네이티브 스타일과 정적 자산만 재컴파일/적용한다. SDK는 분리 복사한 일회용 루트에만 설치하고 대상 패키지 manifest 동일성과 CI 혼입 방지를 다시 검사한다. 새 전체 live-build 및 패키지 재해석은 하지 않는다.

- 재사용 처리 47622020065는 SDK 복사본의 Live 전용 file:/run/live/medium APT 색인 부재로 컴파일 전 중단됐다. SDK 전용 공식 서명 저장소 목록을 별도 지정하며 제품 APT 설정·패키지는 바꾸지 않는다. 이전 47621796848은 셸 정적 검사에서 차단되어 이미지 처리가 없었다. 네이티브 클리핑은 테마 재적용 시에도 즉시 갱신하도록 보완했다.

- 37563fb 네이티브 수정 이미지 47624296776 PASS(SHA256 973e4751e33b26a935c1523314802fdd211be4d8d0bb622278afb5b71733f071). 자동 폭 실제 화면은 후속 검증 전이며 설정 실행기 프로토콜 미해결로 전체 합격을 주장하지 않는다. 영문 IM 명시만으로 해결되지 않아 350ms 검색 대기라는 초기 원인 추정을 철회한다. 실제 Runner 2.1.2는 250ms 타이머이며 qtxdg-tools도 설치되어 있다. 한 VM에서 Enter 종류와 명시적 셸 경로 및 허용된 PATH/엔트리 정보만 대조하는 진단을 추가한다.
- 실제 2x 로그인에서 GdkPixbuf의 1x 확대에 따른 로고 흐림을 확인했다. 인증 코드를 변경하지 않고 GTK 공식 -gtk-scaled 배경과 원본 SVG의 80/160 크기 변형을 사용한다. 기본 이미지는 투명 자리표시자로 두며 사용자가 설정한 불투명 사진은 그대로 표시된다. 바뀌지 않은 네이티브 ELF를 재사용하고 정적 자산만 적용하며 모든 내부 내용 체크섬도 확인한다.

## 2026-12-06 Phase 5 최종 후보 동결 및 재개 지점

- 제품 소스 0c35051c1320c38280d44ecd3d2fde62cffd4856, 조립 검증 47627169220 PASS. 1,518,141,440 bytes, SHA-256 c5d11590444f921e9b533e24c850acc1043e36d1a2cb3a52dd598867978e46b0. 기존 ISO를 재사용하며 패키지 698개, 커널·설치 프로그램·initrd를 유지했다. 내부 파일 체크섬과 CI 계정/자동 설치 설정 배제 검사 PASS.
- 하단 패널 1px 회귀: LXQt의 setFixedSize 제한 때문에 setGeometry만으로 폭이 바뀌지 않았다. 작은 Qt 스타일 어댑터에서 명시적인 내용 맞춤 모드만 setFixedWidth로 제한을 갱신한다. 원본 LXQt 설정의 수동 폭은 보존한다. 실제 두 패널의 크기·중앙 정렬은 자원 측정이 끝난 뒤 X11에서 읽어 검증한다.
- CI 설정/잠금 실행 실패: PATH·0755·Exec 정상. IM 전환이나 고정 대기만으로 해결되지 않았다. 47627567423에서 검색 결과가 실제 선택 표시된 뒤 한 번의 keypad Enter로 실행하고 실제 프로세스를 확인하는 경로 PASS. 일반 Return과의 정확한 차이는 미확정이며 OS 패키지 누락이나 설치 실패로 오인하지 않는다.
- 최종 기존-후보 동일 조건 4쌍 및 BIOS/UEFI 설치 회귀 47628765663, 추가 Light 2x 실제 인증 47628765658 진행 중. ISO 재빌드 없음. 검증 소스 1fca94b. 기능/자원/디자인 승인 분리, 실제 로그인·잠금 해제·UEFI 종료까지 관찰한다.
- GTK 인증 로고는 1x/2x 벡터 원본과 gtk-scaled를 사용한다. 기존 사용자 사진은 정상 표시하며 투명 기본 아바타 뒤에 브랜드를 둔다. 새로운 인증 구현이나 상주 서비스는 추가하지 않았다.
- Phase 4A fixture와 Azure 대비/복구/생성 검사를 재확인해 PASS. 실제 AMD/Lenovo 전력·절전과 Secure Boot는 NOT TESTED. 디자인 승인 전 PR #4 병합 및 Phase 6 보류.

## 2026-12-06 잠금 인증 CI 수정

47628765658: 실제 UEFI 설치·ISO 없는 부팅·그래픽 로그인·설정 앱·한글·네트워크/오디오 PASS, 잠금 해제 FAIL. 원본 lock 화면은 Display output is not active, 뒤의 실패 화면은 tester가 이미 선택된 greeter의 비밀번호 불일치였다. CI가 잠금 전환 후 1초만 기다리고 계정명을 비밀번호 입력에 다시 제출했다. 일반 잠금 화면에서 계정은 이미 선택되어 있으므로 제어키로 DPMS를 깨우고 중앙 로고가 실제 렌더링된 원본 화면을 확인한 뒤 비밀번호만 입력하도록 수정했다. 인증 우회나 제품 정책 변경 없음. 47629796997은 같은 ISO로 추가 Light 2x 인증만 재검증한다. 기존 전체 검증의 완료된 화면/측정 결과는 재사용하며 전체 ISO 또는 성공한 쌍대 시각 검증을 반복하지 않는다.

## 2026-12-06 실제 HiDPI 화면의 추가 결함

47628765663의 네 가지 쌍대 기능 잡은 모두 PASS지만 실제 2x 메뉴 원본에서 위쪽 잘림을 발견했다. 기능 잡 성공을 디자인/화면 합격으로 사용하지 않는다. upstream은 sizeHint로 먼저 popup 위치를 정하므로 최종 QSS 크기와 실제 dock geometry에 맞춰 Show/Resize 이벤트 후 화면 안에 재배치한다. 보고서는 실제 메뉴 원본의 상단 중앙 상태 표시줄이 가려지지 않는지도 검사한다.

후보 0c35051의 Dark 2x RAM 505.28MiB로 500MiB 목표 FAIL, 동일 조건 기존 522.67MiB. 후보 PSS 401.66MiB, PCManFM-Qt 54,373KiB 및 Xorg 95,567KiB를 관측했다. idle Plymouthd는 없다. 원본 SVG는 유지하며 미리 렌더링한 배경만 2560x1600→1920x1200으로 낮춰 실제 2x 검증 해상도에 맞춘다. 이론상 단일 RGBA 원본은 약 6.84MiB 작아지지만 효과는 최종 실측 전 확정하지 않는다. 정교한 전력 설정, 패키지/서비스 제거, 커널·initrd 변경 없음. 1ebd33d의 기존 ISO 부분 조립으로 검증하며 성공한 이전 증거와 실패 수치를 보존한다.


## 2026-12-06 제품 개발 재개: Azure Preview 통합

- 사용자 지시에 따라 light-locker 추적 종료, 기존 중단/횟수 제한 해제. Debian i3lock PAM + xss-lock 이벤트 연동, 고정 upstream i3lock-color 시각 계층을 구현했다. 인증 소스/배포 PAM은 변경하지 않는다. 소스 고정/재배포 고지 및 업데이트 검토 책임은 native/locker-source.json에 기록한다.
- PR5 참조를 실제 토큰/로고/파도 배경/글꼴/도크에 통합. Pretendard Variable과 필요한 JetBrains Mono 두 weight만 OFL 고지와 해시로 포함한다. 기존 앱 재사용으로 편집기/사진/PDF/압축/브라우저를 구성하며 새 상주 앱은 만들지 않는다.
- 정적 검사와 빌드/VM 작업을 분리한다. 실사용 배포는 잠금·인증 및 설치 검증 통과 전 금지한다. 실제 검증 결과는 실행 후 갱신한다.

- 47646252487: ISO 빌드/배포 혼입 방지 및 Light/Dark 1x/2x 4쌍 PASS. BIOS 설치·실제 로그인·수동 잠금·잘못된 암호 거부·정상 암호·세션 복귀 PASS. 자동 잠금 단계는 FAIL: LXQt 2.1 IdlenessWatcher가 XScreenSaver timeout을 suspend하므로 xset timeout 단독 검증/기본값 가정이 부적절했다. 기존 LXQt idle action -2(잠금)로 10분 기본값을 연결하며 CI도 같은 정책의 시간만 단축한다. watcher를 끄거나 인증을 우회하지 않는다.
- 실제 화면의 로고/시계 겹침 및 창 버튼 미세 표시를 수정한다. XBM 데이터를 선언과 같은 줄에 쓴 것이 Xlib에서 거부되어 내장 버튼으로 대체됨을 Xlib 원본으로 확인했다. 데이터 개행과 실제 XReadBitmapFileData 정적 회귀를 추가한다. 기본 앱 번역/즐겨찾기/범주 아이콘과 Qt 컨트롤 크기도 함께 마무리한다. 아직 최종 ISO 검증 전이다.
- 배포 기본 LightDM 설정에 남은 Noto 글꼴을 Pretendard로 수정한다. CI가 글꼴까지 덮어써 제품 기본값 차이를 가렸으므로 CI의 font-name 덮어쓰기를 제거한다. 패키지·커널·initrd·native 실행 파일은 그대로인 자산 변경이므로 기존 refine 경로로 ISO를 재사용한다. 전체 live-build는 반복하지 않는다.
- 55d8007 실제 화면에서 늘어난 즐겨찾기 중 마지막 앱이 잘리는 것을 확인했다. QuickLaunch 최소 폭이 0이라 이전 3앱용 최소 도크 폭이 유지되던 문제다. 기존 네이티브 스타일에서 실제 패널 버튼의 크기를 합산한다. Firefox 창 캡처도 프로세스만이 아닌 기존 app-timing의 EWMH 창 관측을 재사용한다. 기존 ISO의 패키지·커널·initrd는 유지하고 작은 Qt 스타일만 재컴파일한다.
- 47649035033: 4개 visual 쌍 PASS, BIOS/UEFI 디스크 부팅·로그인 PASS. 새 비용 수집기가 upstream의 정상 raise-window 자식까지 포함한 복수 PID를 단일 /proc 경로로 읽어 exit 2로 중단했다. 이는 이번 잠금 인증의 판정 불가이며 새 OS 인증 실패로 확정하지 않는다. 부모 PID와 전체 PSS를 구분하고 선택 비용 수집 실패가 인증 절차를 막지 않게 수정한다. Light 2x 실화면의 작은 글꼴은 Qt 배율과 Xft DPI 차이로 확인했고 잠금 프로세스에만 XENVIRONMENT DPI를 지정한다. 인증 원본은 수정하지 않는다.
- 재사용 조립 47651843905 PASS(732개 패키지 동일, 커널/initrd/설치기 유지), SHA256 2b8b5a9d36c9861f004357bf4dc59a52124d57208a589e9446b3a11d9a0fb3fc. 47652666538의 visual 4쌍, 실제 5개 앱 창, BIOS/UEFI 및 Light2x 디스크 부팅·로그인·PAM 무결성·수동 잘못된/정상 암호·자동 잠금 PASS. 절전 복귀 FAIL: QMP wake 직후 아직 inactive인 화면에 암호를 전송했다. 커널 suspend_stats 성공 증가와 비활성 표면을 배제한 실제 화면 복원을 기다리도록 기존 코드만 수정한다. 제품 ISO/전체 visual은 반복하지 않고 설치 인증 범위만 같은 ISO로 검증한다.
- 47654915298에서도 커널 복귀 PASS이나 VirtIO GPU 표면이 중립 키 입력/화면 대기 후에도 inactive로 남았다. 단순 입력 타이밍 추정만으로 해결되지 않았으므로 제품 인증 결함이나 디자인 원인으로 단정하지 않는다. 표준 VGA 가상 장치로 기존 단일 BIOS 인증 워크플로를 먼저 사용해 장치 경로를 구분한다. ISO·PAM·잠금/유휴/절전 정책은 그대로이며 성공한 VirtIO visual 비교는 보존한다.
- 동일 ISO의 표준 VGA BIOS 47656321331 전체 PASS: Debian PAM 파일 무결성, 실제 수동 오인증/정상 인증, LXQt 자동 잠금, QMP 실제 sleep/wake, 커널 복귀·화면 복귀·복귀 후 인증/세션 화면을 모두 확인했다. VirtIO에 한정한 S3 그래픽 복귀 호환성 문제로 범위를 좁혔으며 해당 FAIL을 유지한다. 기존 Light2x UEFI 단일 워크플로로 같은 표준 VGA 구성과 종료까지 검증한다.
- UEFI Light2x 47657419290은 설치/디스크 부팅 PASS, CI 전용 greeter-display의 xrandr가 표준 VGA의 미노출 1920×1200 모드를 강제하여 로그인 전 FAIL했다. QEMU 8.2 공식 VGA/EDID 속성을 확인하고 2x 검증 장치에만 선호 해상도/VRAM32MiB를 명시한다. 배포 ISO/Xorg 설정은 변경하지 않는다. LightDM 실패도 즉시 보고하게 해 같은 설정 오류의 긴 대기를 줄인다.
- 실제 암호 오류 문구가 인증 원을 가로질러 짧은 한국어 상태와 14px 글꼴로 다듬었다. 기존 784ca8c ISO의 패키지/커널/initrd/두 native ELF를 그대로 쓰는 설정 갱신이며 전체 visual/패키지 빌드는 반복하지 않는다. 최종 설치 매트릭스는 BIOS Dark1x + UEFI Light2x 두 경로로 정리하고 네 가지 디자인/자원 비교는 기존 PASS 증거를 유지한다.
- 최종 d5af867 재사용 조립 47658440798 PASS, SHA256 3b742833ad734112897a95e2921f27161808a0eeff6e6a12ae281e0d5834a764. 47659245822 전체 PASS: 표준 VGA BIOS Dark1x / UEFI Light2x의 설치·디스크 부팅·실제 로그인·PAM 파일 무결성·잘못된/정상 암호·자동 잠금·실제 S3/wake·커널/화면 복귀·동일 세션 인증, UEFI 종료를 확인했다. 실제 새 오류 상태 문구/로그인/복귀/종료 화면도 검토했다. 설치 RAM 375.79/431.73MiB, PSS 319.93/358.27MiB.
- ISO 1,642,070,016 bytes/732패키지 및 정적 검사/일반 ISO CI 혼입 방지 PASS. 별도 인증 구현이나 정책 우회 없음. 소스·수치 요약은 .ci/preview-validation.json, 전체 원본은 실행 아티팩트와 로컬 결과에 보존한다. 원본 ISO도 로컬에 SHA 검증 후 보존했다. PR6은 Draft, 최종 디자인·실기기 전력/절전·Secure Boot·기본 앱 심화 기능은 후속이며 공개 Release나 실사용 승인은 하지 않았다.

- 47665255285: 소스 검사/외부 SDK 컴파일·번역은 통과했으나 live-build 설치 목록의 존재하지 않는 screengrab-l10n 때문에 ISO 생성 전 실패했다. 해당 번역은 별도 패키지를 가정하지 않으며 명시적 기본 앱의 apt-cache 사전 확인을 추가했다. GUI 연결 편집기는 nm-connection-editor 단독 패키지로 통합해 중복 nm-applet을 추가하지 않는다. 자유 형식 부팅 오류/복구 메시지는 그대로 보존하고 단독 서비스명만 친화적 상태로 분류한다.

- 원래 Preview manifest에 libvpx9만 있고 libavcodec/format이 없음을 확인했다. 일상 웹의 H.264/AAC와 로컬 동영상 재생을 위해 기존 mpv 및 공유 FFmpeg 런타임·Mesa VA 드라이버를 후속 배치로 통합한다. 브라우저·앱 엔진을 중복 개발하지 않고 실기기 가속·전력 효과는 주장하지 않는다. 현재 e6fb37c 검증은 그대로 보존하고 실제 결과를 확인한 후 이 패키지 변경과 필요한 수정을 묶어 검증한다.

- e6fb37c ISO 47666175080 빌드/혼입 검사 PASS (1,662,976,000 bytes, 775패키지, SHA256 5029260bd3c0d177f2c3b775a1a3b08dc69bad3a6c6ca490293daf0a796b4a00). 완료된 Dark1x/Light2x visual PASS. 대표 작업 결과가 없음을 확인했고 아티팩트 복원 후 xdotool/xclip 실행 비트를 복원하지 않은 CI 설치 오류를 수정했다. 실행되지 않은 기능 검사를 PASS로 해석하지 않으며 이후 결과 필드도 필수 확인한다. 기존 ISO의 단일 BIOS 프로필에서 먼저 실제 기능 흐름을 확인한다.

- 첫 화면에서 HiDPI 파일 창 하단이 잘리고 탭 닫기 아이콘이 오래된 비트맵으로 남음을 확인해 실제 작업 영역 기준 크기 제한과 평면 SVG를 적용한다. 긴 진단 메뉴명을 줄이고 계산기/캡처 즐겨찾기 및 공통 아이콘을 보완한다. no-compositor 모서리는 X Shape와 불투명 backing으로 개선한다.
- 첫 비교의 추가 user service는 BlueZ mpris-proxy(약 469KiB PSS)다. 어댑터 없는 환경에서 불필요하게 실행하지 않도록 stock unit의 하드웨어 조건을 추가하고 Control Center의 Bluetooth 진입 시 재평가한다. 또한 후보만 Control Center를 3회 실행한 뒤 유휴 측정을 한 조건 차이를 확인했다. 전후 모두 동일한 기존 두 앱 준비 절차를 유지하고 Control Center 실행 시간은 측정 뒤 분리한다. 첫 비교를 순수 추가 RAM 비용으로 해석하지 않는다.

- 기존 ISO 단일 BIOS 47669711022는 설치/로그인/한글/네트워크/오디오 PASS 이후 CI 도구 실행 사전 조건에서 중단됐다. /run이 noexec인 원본 로그를 확인했으며 chmod만으로는 해결되지 않는다. 기존 gui-probe와 동일한 /opt 실행 경로에 xdotool/xclip/라이브러리를 유지하고 /run에는 Python·셸·결과 데이터만 둔다. OS 잠금 기능 실패로 분류하지 않고 동일 ISO로 수정된 파일 전달 경로만 확인한다.

## 2026-12-07 — 올라운드 OS·그래픽 구조 정책 갱신

특정 노트북·자원 절대 제한·무컴포지터/LXQt 고정을 해제하고 기존 e6fb37c ISO·기준선·PR7 구현을 보존한다. 그래픽 후보의 실제 화면/비용은 같은 폐기용 디스크 기반에서 비교하며 후보별 전체 ISO를 만들지 않는다. Balanced/Performance/Eco/Lite는 하나의 선택 DE 안에서 시각 효과와 지원되는 전력 정책을 분리해 전환하는 구조로 통합한다. 현재 실제 앱 동작은 이미지 확대/회전/저장, 압축 왕복·경로 순회 canary, USB 마운트/재마운트/안전 제거 및 실제 Polkit 인증 창 통과 증거를 확보했다. 나머지 GUI 조작·시리얼 완전 프레임 수집은 수정 중이며 미실행/수집 예외를 OS 기능 합격으로 기록하지 않는다.

- 2026-12-07: 47682408982에서 e6 ISO를 한 번 설치한 뒤 같은 2vCPU/4GiB/BIOS/VGA/1280×800/Dark1x 조건의 일회용 overlay로 LXQt/Openbox, Picom, LXQt/KWin, 최소 Plasma를 비교 PASS. 최종 기반은 최소 Plasma/KWin X11로 선정했다. 네 후보의 전체 ISO 빌드는 하지 않았다. 실제 llvmpipe이며 물리 GPU/전력 주장은 하지 않는다. Plasma 메뉴 캡처는 desktop과 동일하여 NOT CAPTURED, 인증/S3는 이 비교 범위 밖이다.
- 선택 기반을 제품 패키지 목록에 통합하고 Azure 팔레트·Pretendard·아이콘 대비·상단 상태줄/하단 앱 패널과 표준 Breeze 위젯/장식/잠금 화면을 적용했다. PCManFM 파일 엔진과 작은 도구 모음/저장장치 어댑터, 기존 앱을 보존한다. LightDM 유지, Debian KScreenLocker/PAM으로 통합하며 i3lock-color/xss-lock의 중복 실행·별도 소스 빌드는 새 이미지에서 제외한다. 커스텀 인증을 만들지 않는다. 테마 변경은 패널·수동 효과·잠금 정책을 보존하고 백업/복구한다. 소스 IMPLEMENTED이며 실제 새 ISO 검증은 후속이다.
- 기존 e6 ISO를 로컬 SHA 검증 및 preview-lxqt-e6fb37c 태그로 보존했다. 47683095297 앱 결과의 8범주/서명 APT PASS와 3 GUI 입력 FAIL을 분리해 보존한다. 기존 EWMH 창 관찰기를 재사용해 실제 관리 창·문서 제목·대화상자 준비를 기다리고, 브랜드 픽셀에 의존한 실행기 선행 판정을 제거했다. PAM 거부/정상 인증, 같은 세션 LockedHint, 실제 kernel resume 증거는 그대로 요구한다.

- 47690050380은 ISO 생성 전 사전 검사에서 FAIL: 새 전체 목록 검사에 비해 outer debootstrap 빌더는 main만 조회하여 첫 non-free-firmware 항목을 찾지 못했다. 공식 trixie/updates/security의 main+non-free-firmware로 빌더 색인을 맞추고 실패 패키지/목록을 명시한다. 서명 검증은 유지하고 제품 루트 빌드 전의 조기 실패로 기록한다.

- 47690632788의 선택 Plasma 전체 빌드 PASS. ISO 1,968,111,616 bytes, SHA256 d2f56f9645a5bd709375fc4da20e1e32f0843c7010f941ae9dfccd775144f77e. CI 계정/설정 혼입 및 중복 DE/locker 검사 PASS. 빌드 성공을 인증/설치 PASS로 취급하지 않으며 동일 ISO의 첫 BIOS4GiB 설치·대표 앱·실제 PAM·자동 잠금·S3 검사를 별도 실행한다.

- 47692231933: BIOS 설치228초, 디스크 부팅·실제 로그인·Pretendard/Fcitx 한국어·Qt/GTK·네트워크/오디오·Debian PAM 패키지 무결성 PASS. RAM1125.13MiB/PSS1044.53MiB, 디스크약3.76GiB. 후속 FAIL은 USB 삽입 팝업이 CI 명령 입력을 가로챈 것과 KRunner 검색 완료 전 이전 앱 결과를 실행한 경로로 확인했다. 기능 스위트는 실행되지 않았고 잠금도 실제 시작되지 않아 인증은 NOT TESTED다. 제품/PAM을 바꾸지 않고 기존 인증된 user-check 세션에서 내부 스위트를 실행하고 stock CtrlAltL로 수동 잠금을 요청한다. 암호 입력은 계속 실제 잠금 UI/QMP를 거친다. 새로운 진단 프레임워크나 설치 제한 확대는 없다.

- 실제 Plasma 화면에서 상태줄 대비·24시간 시계·도구 모음·제어 센터를 확인했다. 기본 Kickoff 즐겨찾기는 위젯 생성 직후 KActivities로 이전되어 레이아웃의 늦은 설정이 적용되지 않았다. 업스트림 파일을 덮어쓰지 않고 표준 plasmoidsetupscripts 초기화 훅으로 기본5앱·간결한 목록을 지정한다. Light 첫 레이아웃은 실제 ColorScheme을 읽고, 파일 앱 StartupWMClass를 지정한다. 테마 전환 도구 실패 시에도 오류를 유지하며 이전 배경/패널 상태를 정확히 복구하도록 백업을 보완했다(실패 주입 및 복구 PASS). 기존6b ISO 패키지·커널·initrd·설치기·native ELF를 유지한 정적 자산 재조립으로 진행하며 실제 UI 및 인증 검사는 별개다.

- 47694438323: 실제13범주 중11범주 및 서명 APT 설치/실행/제거 PASS. 실제 KWin4모드 변경과 원본 설정 복구·잠금 정책 보존, H264/AAC 재생/일시정지, 화면 캡처PNG, Polkit 암호 인증 및 USB 왕복을 확인했다. 파일 F2는 단일 선택시 인라인 편집이라 새 대화상자를 기다린 CI 가정을 수정했다. KDE6.3 기본 잠금키는 공식 소스상 Meta+L이며 잘못 가정한 CtrlAltL을 수정했다. 잠금은 아직 NOT TESTED다. FeatherPad1.6.1 Loading::run이 BOM 뒤 한글 시작 UTF16을 비텍스트로 오판하는 실제 결함을 확인했다. 자체 인증/편집기 포크 대신 Debian KWrite로 기본 편집기를 대체하는 제품 수정을 진행하며 기존 성공기준선은 보존한다.
- ee987f0 정적 재조립47695101267 PASS. 모든1155패키지/커널/initrd/설치기와native ELF 그대로 재사용, CI혼입검사 PASS. ISO1966538752bytes SHA5375880fde5675b9430a35cc6000adf2d70a92b95cbc8bc0b6a6509ada9f7c46. 동일 ISO로 Light/Dark1x/2x 시각 검사를 진행한다.

- 한글 시작 UTF16 BOM을 거부한 FeatherPad 자동 판별 결함은 공식 V1.6.1 loading.cpp의 첫4~8바이트 NUL 추정에서 확인했다. 일반 비텍스트 보호를 끄거나 시험 파일에 ASCII를 덧붙여 우회하지 않는다. 새 기본 편집기는 Debian KWrite/KTextEditor로 통합하고 문서 내용 변환 없는 kokage-notes 진입점·MIME·제어 센터·메뉴를 연결한다. Debian kwrite가 kate 공통 구성요소를 의존하므로 두 런타임을 새로 만들지 않으며 사용자 메뉴에는 노트 편집기 하나를 노출한다. FeatherPad 성공 ISO/source는 기존 태그에 보존하고 새 이미지에는 중복 설치하지 않는다. 실제 UTF8/한글 시작 UTF16/미저장 경고 검증과 비용 측정은 새 패키지 이미지에서 진행한다.

- 고해상도 데스크톱의 배경 선명도를 위해 원본 벡터의 PNG를3840×2400으로 렌더링한다. 이전30MiB 제한 때문에 택한1920 고정 렌더링을 유지하지 않는다. 새 전체 이미지의 실제 비용을 측정하며 가짜 진행/부팅 지연이나 새 상주 과정은 추가하지 않는다. 벡터 디자인과 데스크톱 기반은 동일하다.

- 47696674405의 네 시각 잡은 기존 LXQt 기준선의 긴 settings-scene 셸 경로를 실행기가 아직 처리 중인 단계에서 활성화하여 settings FAIL로 끝났다. 한국어·Qt/GTK·네트워크/오디오·기본 앱 및 유휴 표본은 수집됐지만 fail-fast 루프 때문에 Plasma 후보는 시작되지 않았다. OS/테마 회귀로 단정하지 않는다. 긴 CI 전용 실행 스크립트를 제거하고 기준선은 검증된 짧은 lxqt-config 명령, Plasma는 기본 패널 네 번째 고정 앱의 표준 Meta+4 활성화를 사용한다. 어느 환경이 실패해도 두 원본을 수집하되 전체 실패 상태는 유지한다.
- Native47696876164/Source47696882127 PASS 후 KWrite 패키지 변경·4K 배경·구분된 Eco/Lite 효과를 묶어 필요한 전체 이미지 빌드 및 최종 기본 매트릭스를 실행한다. 임의 암호 우회나 파일 보호 해제는 없으며 한글 시작 UTF16 시험 원문도 그대로 유지한다.

- 47698073169: ae9da1a 통합 ISO 빌드·혼입 검사 PASS. SHA256 5e98c3e3f1b1455d59ffda7b5e776f49cf2432f8fe41731335cb984474040270, 1,979,711,488 bytes/1159패키지. 새 Plasma Live Light/Dark 1x/2x와 설정 창 모두 PASS. 전체 visual 두 FAIL은 보존 LXQt Firefox 창 감지에 한정됐다. BIOS/UEFI 설치·디스크 부팅·실제 LightDM 로그인, KWrite 한글 UTF8/UTF16 내용 저장, 네 프로필 전환·정확한 복원·잠금 정책 유지 PASS. 잠금 진입은 관측되지 않아 인증 NOT TESTED, 미해결 상태로 보존한다. BIOS 파일 첫 복사 준비와 UEFI 별도 /tmp 마운트 휴지통 경로 가정, ScreenGrab 파일 쓰기 완료·X11 창 소멸 경합을 CI에서 수정한다. 기존 ISO를 재사용해 BIOS 설치 범위만 확인하며 원래 실패·미검증 결과를 덮어쓰지 않는다. PDF 실제 확대값 및 UTF16 BOM 보존 검사를 보강하고 잠금 요청 화면/기존 실패 저널을 호스트 종료 전에 보존한다.

- 실제 Light/Dark 1x/2x 화면과 비용을 .ci/plasma-preview-validation.json에 보존했다. 메뉴 즐겨찾기는 새-applet 스크립트만으로 초기 KActivities 모델 가져오기 순서를 보장하지 못했다. KDE 6.3 공식 portOldFavorites가 읽는 /etc/xdg/kicker-extra-favoritesrc의 Prepend/IgnoreDefaults를 사용하고 경합하는 스크립트 설정을 제거한다. 기존 사용자 DB를 수정하지 않으며 실제 새 로그인 화면 확인은 후속 이미지에서 수행한다.

- KDE 공식 tasktools::windowUrlFromMetadata의 Mapping 규칙을 이용해 PCManFM 창을 Kokage Files 실행기에 연결하는 작은 설정을 추가한다. 자체 창 관리자/상주 프로세스 없이 도크 중복을 개선하며 실제 화면 확인 전 IMPLEMENTED로 유지한다. Control Center 시스템 모드 페이지도 기존 화면 수집 루프에 포함한다.

- 47701590424 기존 ISO BIOS 집중 검사: KWrite의 실제 UTF16 BOM 보존, PDF 검색 강조+실제110% 확대, 캡처 PNG 저장 및 나머지 12범주/서명 APT PASS. Files는 복사·이동 뒤 단일 F2 편집의 currentIndex가 비어 Return이 문서를 연 상태로 확인했다. Home으로 실제 항목을 선택하고 URI clipboard를 확인한 뒤 편집한다. 핵심 잠금 미관측 원인은 merged-/usr 별칭이었다: 실제 /lib/.../kscreenlocker_greet와 Azure 시계/배경 화면은 생성됐으나 /usr/lib/...만 허용한 pgrep이 누락했다. 두 경로만 허용하도록 수정하며 실제 오인증/정상 인증은 다음 검사까지 NOT TESTED다.
- 같은 원본 저널의 UPower 서비스 부재와 manifest 누락을 확인했다. 다양한 노트북의 Plasma/Solid 배터리 지원에 필요한 Debian stock upower를 명시하고 표준 D-Bus 질의를 검증한다. 자체 전력 데몬·강제 CPU 정책은 추가하지 않는다. 이 패키지 변경과 메뉴 기본값·파일 도크 매핑을 한 번의 필수 통합 빌드로 묶고 이미 PASS인 네 visual 쌍은 반복하지 않는다. BIOS/UEFI Live·설치·실제 PAM/자동 잠금/S3 및 앱 회귀를 새 이미지에서 검증한다.

- System Profiles 명시적 복원은 적용 후의 다른 설정 앱 변경을 덮어쓰지 않도록 적용 완료 바이트 스냅샷과 현재 파일을 비교한다. 후속 변경/구버전 복원 지점은 거부하고 현재 설정·백업을 보존한다. 즉시 실패 롤백과 중단된 적용 복구는 유지한다. 후속 사용자 변경 보존·정확한 원상 복구·실패/중단 복구·미지원 거부의 로컬 fixture PASS. 이 보완은 230967a 이미지와 구분하며 다음 재사용 조립 배치에서 적용한다.

- 47703326518의 230967a 통합 빌드 PASS. ISO1,979,711,488bytes, SHA256 bdb81b064c8bd5a06ef1fc86fa3a197fe4d64f47c8b491ef6b55b1cfd44bdfae,1161패키지. ae 대비 upower/libupower-glib3 두 패키지 488KiB Installed-Size 추가, 기존 버전 변경/제거0개. 일반 이미지 CI 혼입 방지 PASS. 뒤이어 작성한 85a2d64 복원 보호만 기존 패키지·커널·initrd·설치기·native ELF를 유지하는 재사용 조립으로 통합한다. 새 전체 패키지 빌드는 요청하지 않는다. BIOS/UEFI 실제 PAM/S3 결과는 진행 중이다.

- 47703326518: BIOS/UEFI Live·설치·실제 로그인과 13개 앱/시스템 기능 범주 모두 PASS. 실제 GUI 복사·이동·F2 한글 이름 변경·취소/덮어쓰기·휴지통/복원·권한/3000항목까지 통과했다. 잠금 인증은 FAIL: BIOS는 greeter 생성 직후 LockedHint 갱신 전 즉시 검사로 관측기 종료, UEFI는 실제 PAM 오인증 거부 PASS 후 Breeze의 3000ms 재입력 차단 중 2500ms에 다음 암호를 입력했다. 공식 plasma-desktop/Plasma6.3 LockScreenUi.qml의 graceLockTimer를 확인했다. 프로세스와 logind 상태를 제한된 준비 대기로 동기화하고, 오류 화면 보존 후 upstream 재입력 지연을 준수하며 일반 키 입력으로만 암호 필드를 초기화한다. PAM/잠금 정책은 변경하지 않는다.
- b435862 재사용 조립47705059746 PASS, ISO1,977,745,408bytes/SHA256 e78a9856c8ee261f5cce62411134c1a5ab2b8c68fe75c071c59a54ea38254908.1161패키지 manifest 바이트 동일/native ELF 재사용/일반 ISO 안전성 PASS. 해당 ISO로 두 설치 경로만 실제 인증·복원 보호를 검증하며 전체 빌드와 네 visual 검사는 반복하지 않는다.

- 47707076761/기존 b435 ISO: UEFI 실제 오인증/정상 인증·자동 잠금/해제·실제 kernel S3/화면 복귀/복귀 후 인증·종료 PASS. 두 환경의 실제 kwriteconfig6 후속 수정에 대한 복원 거부/설정 보존·정상 복원 PASS. 전체는 FAIL: X_QueryTree 창 소멸 경합으로 브라우저 수집 실패, BIOS 정상 인증 입력 미완료. X11 불완전 search는 결과를 버리고 기존 bounded app-ready 루프에서 재조회하며 기타 오류는 유지한다. 고정4초 대신 CI 세션에서만 upstream kscreenlocker_greet의 암호 값을 출력하지 않는 상태 로그를 활성화해 PAM 실패 완료 후 다음 프롬프트 준비를 기다린다. 실제 오류 화면/인증 결과 프레임과 기존 실패 저널을 보존한다. 제품/PAM/3초 재입력 차단은 변경하지 않고 같은 ISO의 BIOS만 확인한다.

- 최종47709135924 BIOS 전체 PASS: b435 기존 ISO로 실제 디스크 설치·로그인·13개 일상 기능·서명 APT·stock PAM 오인증/정상 인증·자동 잠금·실제 kernel S3/화면 복귀/재인증 및 KConfig 후속 사용자 변경 보호를 확인했다. KOKAGE_PASSWORD_RETRY_READY 뒤 정상 암호를 실제 키로 입력해 통과했으며 PAM 우회·가짜 진행·제품 지연 추가는 없다. 동일 ISO의 UEFI47707076761 실제 인증·자동·S3·화면·재인증·종료 PASS도 보존한다. 이 UEFI 잡 전체 FAIL(브라우저 X11 수집 경합)은 덮어쓰지 않는다. 이미 성공한 UEFI/네 visual/전체 패키지 빌드는 반복하지 않았다. 소스·ISO SHA·원본 결과 해시·측정은 .ci/plasma-preview-validation.json에 고정하고 로컬 원본/갤러리를 보존했다. 최종 디자인·실기기·main 병합·공개 Release 승인은 별도다.

## Plasma 제품 마감 — 기준선 채택 이후

Plasma/KWin을 고정 기준선으로 채택하고 AMD/Intel x86-64를 대상으로 한다. ARM·독립 벤치마크 프로그램은 제외한다. PR7 및 b435/LXQt 성공 ISO를 보존한 별도 브랜치에서 카드형 설정·네 모드 UI, native pcmanfm desktop ID 기반 도크 그룹화, 파일 도구 모음/여백, CPU/GPU/RAM/배터리/가속 감지와 추천을 구현한다. Lite는 미사용 GTK 전역 메뉴 중계기만 사용자 범위에서 중지/복원하며 기존 전역 메뉴와 사용자 서비스 재정의를 존중한다. 필수 인증·입력기·전원·포털 서비스와 하드웨어 정책은 유지한다. 로컬 후속 설정 보존·롤백·Lite 전환/복귀·전역 메뉴 보존 fixture PASS. 실제 UI/자원 효과는 아직 NOT TESTED다. 먼저 native 컴파일을 확인한 후 기존 ISO/동일 패키지 런타임에 ABI 검사를 거친 ELF만 재사용 조립한다.

- Native47718348767 PASS. 새 Control Center는 카드형 하드웨어/배터리/저장장치·아이콘 사이드바·2×2 모드 카드와 축약 상태를 제공한다. 파일 런처는 upstream desktop ID를 유지하고 안전 wrapper로 실행하며 기존 도크 ID만 백업 후 이전한다. Lite의 실제 자원 효과는 기존 CI 기능 루프에서 같은 세션의 Balanced/Lite를 각각 안정화10초+5표본으로 비교한다. 별도 벤치마크 앱은 만들지 않는다. 재사용 조립은 원본 패키지 manifest 동일성을 강제하고 새 두 native ELF만 격리 SDK에서 컴파일한 뒤 실제 배포 root의 ldd -r ABI 검사를 통과해야 한다. 이미지의 인증·커널·설치기는 유지한다.

## 2026-12-07 PR8 제품 마감 재사용 조립

57cb160 카드형 설정/Files identity/Lite 선택 서비스 변경과 4b06eff 재사용 SDK 빌드를 보존했다. Native 47718348767 및 refine47718743818 PASS. SDK에서만 개발 의존성을 설치했고 결과 root의 패키지 manifest는 b435와 byte-identical이며 native ldd -r도 PASS. 제품 1,977,810,944bytes. 전체 ISO 재빌드 없이 동일 이미지를 BIOS/UEFI 설치·실제 PAM·절전·앱과 Dark1x/Light2x의 기존 Plasma 대비 비교에 사용한다. 디자인 및 자원 효과는 실제 결과 전까지 NOT TESTED.

- 47719520739 Dark1x/Light2x 기존/후보 Live 비교 두 잡 PASS. 실제 Files 창 실행 중 도크 파일 아이콘 하나임을 확인했다. 실제 Light2x Control에서 투명 사이드바 스크롤 영역의 검은 배경/가로 스크롤, 일반 카드의 과한 파란 테두리를 발견해 수정한다. 중립 Azure 테두리, 명시적 사이드바 세로 트랙과 가로 스크롤 제거/짧은 탐색 이름, 배터리 페이지의 CPU/GPU 진단 분리, 사용자 화면의 ARM 개발 보류 문구 제거만 적용한다. 인증·프로필 백엔드·파일 작업 로직과 패키지는 변경하지 않는다. 설치/인증/프로필 효과는 현재 실행 완료 후 원본 그대로 기록한다.

- 47719520739 원본 보존: 두 설치·디스크 부팅·실제 로그인·PAM 오인증/정상 인증·자동 잠금·실제 S3/화면/재인증 PASS, UEFI 종료 PASS. BIOS는 다른12개 기능/서명 APT PASS이나 Lite 순환 복원 보호가 파일 변경을 감지해 FAIL. UEFI는 브라우저 기존 수집 경합 없이 control-updates까지 도달했지만 새 모드 비용 측정30초를 기존 앱240초 예산에 넣어 worker가 종료되어 전체 결과 누락 FAIL. 설치 예산은 유지하고 Plasma 수집기의 추가 측정30초만 guest270/host330에 명시적으로 반영한다. UI 조립47721230703은 base_run_id 문자열 형식 오류로 시작 전 FAIL; 숫자로 수정한47721531036 진행 중. BIOS 동일ISO의 실제 기대/관측 파일 차이를 기존 worker에 저장하는 최소 재현47721741403으로 복원 거부 원인을 확인한다. 보호/인증을 우회하지 않는다.

- 47721741403 기존4b ISO BIOS에서 복원 거부 재현: later-user-edit cleanup의 kwinrc 차이는 `[Compositing]/LastFailureTimestamp` 및 빈 그룹의 삭제뿐이며 kdeglobals 차이는 없다. KDE 공식 v6.3.6 compositor_x11.cpp의 PreInit 기록/PostInit 삭제와 일치한다(https://github.com/KDE/kwin/blob/v6.3.6/src/compositor_x11.cpp#L614). 전체 파일 보호가 런타임 기록을 사용자 선호로 오인한 제품 결함이다. 이 키만 비교에서 분리하고 복원/롤백 시 KWin 현재 값 또는 삭제 상태를 보존하여 오래된 crash guard를 되살리지 않는다. 모든 다른 바이트 변경 및 사용자 서비스 변경의 복원 거부는 유지한다. 실제 실패 파일 대입·timestamp 삭제/갱신·타 사용자 키 보호 fixture PASS. 네이티브 표시 이름과 배터리 안내 문구도 한 배치에 마감하고2b 이미지의 패키지/커널/설치기를 재사용한다. 수정 VM 검증은 아직 NOT TESTED.

- UI 수정 재사용 조립47721531036 및 실제 Dark1x/Light2x 비교47722726088 전체 PASS. 큰 검은 사이드바 스크롤 배경/가로 스크롤 해소와 중립 카드 테두리를 실제 원본으로 확인했다. 같은 잡의 기본 PSS 차이 Dark+0.27MiB/Light2x+11.21MiB, 서비스15/28 동일. KWin 런타임 기록 복원 수정/표시 문구를 포함한3abaece 재사용 조립47724018200 PASS. 다음은 그 정확한 ISO로 BIOS/UEFI 설치만 검사해 모드 복원·동일 세션 Lite 비용과 기존 인증·절전·앱을 확인한다. 이미 통과한 Live/시각 비교·전체 패키지 빌드는 반복하지 않는다.

- 최종47725023673 BIOS/UEFI 두 잡 모두 PASS. KWin 런타임 기록 오인 수정 후 네 모드/정확한 사용자 선호 복원·후속 사용자 변경 거부와 실제 선택 서비스 중지/복귀, 기존13개 기능/서명 APT 및 PAM·자동 잠금·실제 S3/화면/재인증 통과. 실제 Light/Dark 카드·스토리지·배터리 페이지와 단일 Files 도크, 로그인/잠금/부팅 원본을 검토·보존했다. Lite 사용자 PSS 순차이 -7.51MiB(BIOS)/-12.20MiB(UEFI), 사용자 서비스28→27. 전체 RAM 차이는 +0.22/-1.50MiB라 큰 RAM/전력 개선을 주장하지 않는다. 패키지·커널·설치기 유지, 최종 ISO 로컬SHA 일치. 실제 부팅 프레임에서 일부 내부 서비스명은 남아 있으므로 브랜드 마감 전체를 완료로 승인하지 않는다. main/Release/실기기 변경 없음.

## 개인용 Preview 디자인 마감 / PR9

사용자 승인 PR8/3abaece 기능 기준선을 보존한 feat/personal-preview-finish 브랜치에서 진행한다. 첨부 Light/Dark 원본은 JPEG 인코딩의 원본 바이트로 design/reference에 보존하고 해시 검사했다. 기존 도식 SVG/둥근 사각형 검은 선 아이콘은 불합격으로 분리했다. 원본 로고 실루엣·색면 폴더·짙은 터미널·기어·사진·음악 SVG를 제작해 원본 확대/16·24·32·48px/Light·Dark 비교 시트를 제품 적용 전에 제출했다(80beae6). 검토안은 원본 SVG 바이트를 그대로 복사하는 후처리로 개발 후보에 반영하며 최종 디자인 승인은 별도다. 이전 타일 앱 아이콘은 런타임에서 제거하고 나머지 시스템 아이콘은 기존 Breeze를 상속한다. Firefox ESR/Pretendard 유지.

Control Center의 명확한 사용 중/기기 추천 배지·선택 배경, 글자/간격·스크롤바, 표준 Breeze 작은 그림자/큰 버튼·제목 글꼴, 도크 간격 및 FrameSvg 활성 표시를 구현했다. LightDM 입력창·로고 종횡비·버튼 여백을 정리했다. 잠금은 stock QML의 clockShadow 표시 속성 네 개만 수정하고 PAM/인증/타이머/세션 코드는 유지한다. APT 업데이트 시 인식된 동일 표시 블록에만 재적용하고 알 수 없는 새 버전은 Debian 원본을 유지한다. 표시 외 바이트 보존·중복 적용·미지원 버전 fallback fixture PASS. Plymouth 일반 상태의 String 메서드 호출을 수정했고 실제 부팅/한국어 표시 검증은 후속이다. 디자인·보안 VM 검증 이전 상태는 IMPLEMENTED이며 native 컴파일부터 확인한다.

## 사용자 지시에 따른 Plasma 안전 보존 / LXQt+KWin 전환

Plasma 마감 후보 dad3bbd의 Native47731477392 및 Source47731482035 PASS. 원본 보존 fd1718f·SVG 비교80beae6·UI/자산dad3bbd와 이후 initrd 글꼴/부팅 UI 재사용 조립 지원 코드를 현재 Plasma 브랜치에 모두 보존한다. 후자의 initrd 변경은 소스만 작성됐고 Linux 빌드/VM 검증은 아직 NOT TESTED이며 새 Plasma ISO를 실행하지 않는다. 검증된3abaece ISO/태그·PR8 성공 및 원본 디자인 자산/이전 LXQt source·ISO는 그대로 유지한다.

최신 사용자 선택은 Debian13 LXQt+KWin+GPU 컴포지팅이다. 별도 브랜치에서 검증된 e6fb37c LXQt 패키지/세션/잠금 구성을 출발점으로 사용하고 최신 Files/Control/System Profiles/기본 앱·원본 기반 SVG를 결합한다. Plasma Workspace/중복 DE를 탑재하지 않는다. 본격 하드웨어 전력 정책과 추가 경량화는 실기기 평가 이후다. 권장 idle RAM600~800MiB는 절대 제한이 아니다. 기존 인증/PAM 및 사용자 데이터 보호, main/Release/실기기 파티션 변경 보류를 유지한다.

- Hiyori db4f726 읽기 전용 검토: SVG stroke의 bounding box 초과가 Aurorae 조각 경계를 어긋나게 하는 실제 캡처 이력, 단일 팔레트/별칭 구조, 창 회피 도크·배터리 유무에 따른 표시·관리 패널 범위 구분을 확인했다. 라이선스 미명시로 소스/그림을 복제하지 않는다. Debian native Breeze 장식으로 동일 SVG 경계 위험을 피하고 작은 그림자/큰 버튼을 적용한다. 현재 전환은 IMPLEMENTED, Linux 빌드/VM은 NOT TESTED.

- LXQt+KWin 첫 Native47733477456 PASS. Openbox 없는 새 홈에서도 테마 적용/복원, KWin GL probe 현재 값 보존 및 후속 사용자 설정 보호 fixture PASS. Plasma Workspace 재유입/중복 잠금 배제 이미지 검사를 추가했다. 기존 진단/Control에 on-demand GL·VA-API 디코드 API, zram 가상 크기와 실제 RAM 비용, NPU 장치 인식/추론 미검증 구분을 추가했다. 전원/압축 정책을 쓰지 않으며 새 상주 프로세스가 없다. 기존 서명 검증을 유지하고 SDK에서만 PE 서명을 목록화한다. 실제 Secure Boot 펌웨어 검증은 별도다.

- 패키지와 DE가 바뀌므로 재사용 조립의 패키지 동일성 조건에 맞지 않는다. 이 변경 배치에 한해 표준 Ubuntu 러너에서 전체 ISO를 한 번 빌드하고, 같은 이미지로 BIOS/UEFI 설치·13개 기능·실제 인증/자동 잠금/S3와 승인 PR8 ISO 대비 동일 조건 화면/자원을 확인한다. 아직 실행 전이며 결과를 성공으로 선기록하지 않는다.

- Preview USB/설치·업데이트·복구 안내와 i3lock-color 보안 유지보수 경로를 작성했다. 일반 ISO의 CI 계정/자동 파티션 설정 배제 및 실제 Secure Boot 신뢰 체인 미검증을 구분한다. 향후 자산/UI 수정에는 기존 재사용 조립을 사용할 수 있도록 Plasma 표시 보정만 세션 조건으로 분리했다. 이미 확인한 화면을 반복하지 않도록 기존 Actions의 Light/Dark·배율 조합 선택만 추가했다. 새 진단 프레임워크나 추가 실행은 생성하지 않았다.

- 최신 디자인 지시 반영: Claude 전담/“해 속의 그늘”, 로고·아이콘·색·글꼴 자산 동결 및 별도 교체 요청 대기. 추가 Light1x/Dark2x 디자인 비교 요청은 제출하지 않는다. 이미 실행 중이던47733866710/source3335a8c는 지시 이전의 임시 디자인·작은 그림자를 포함한 기준선이므로 원본 기능 검증/비교 이력으로만 보존하며 최종 디자인이나 새 정책 반영 ISO로 승인하지 않는다. 기존 자산 파일은 변경하지 않고 KWin 새 기본값/모드에서 blur/translucency/popup fade/shadow를 끄는 설정만 수정했다. 새 ISO 빌드를 이 지시만으로 실행하지 않는다.

- Hiyori의 데스크톱 배터리 표시 사례를 기존 하드웨어 감지에 반영했다. scope=Device인 무선 마우스/키보드 배터리를 노트북 배터리로 보지 않도록 첫 로그인 기본값과 모드 추천을 수정했다. scope=System/미노출 배터리와 기존 사용자 설정은 보존한다. 합성 fixture PASS, Linux Shell fixture는 Source 검사에서 확인한다. 디자인 자산·전원 쓰기 정책 변경과 ISO 재실행은 없다.

## 개인용 v1.0 RC 인수

PR #15의 검증 소스 edf1044, 인계 커밋 2db6c2f에서 feat/personal-v1-rc를 분기했다. GUI ISO SHA-256 702257a40530a77a39bb7701282bff234920b76b58d25cfdf04936c6c9516e86을 로컬에서 확인하고 원본 ISO와 6개 VM 자료 묶음을 보존했다. PR #16의 752a021은 패키지부터 다시 빌드한다. Control Center는 기존 GUI 슬롯으로 세션 사용자 권한의 명령을 호출한다. 기존 유휴 잠금은 유지하고 Debian lxqt-powermanagement에 명시적으로 선택한 화면 끄기·절전용 KIdleTime 이벤트만 추가했다. 소스 패치는 scripts/packaging/independent-idle.patch이며 Debian 업데이트가 나오면 해당 버전에 재적용·검증한다. 실기기 조작 전 단계다.

- RC `d3f403a` 전체 빌드에서 실제 파일시스템과 BIOS/UEFI 부팅 항목을 확인했다. VM에서 오디오 GUI 조작, 입력·전원 설정 왕복, 15초 화면 모드 복원, 캡처 모드 차단 및 150% 창 배치가 통과했다. 기본 앱 조회 실패를 패키지 명세에서 추적했다. Debian의 xdg-utils 및 libqtxdg 소스를 확인한 뒤 기존 설치된 qtxdg-mat로 조회하고 LXQt의 사용자별 MIME 설정을 한 번에 저장하도록 수정했다. 다음 후보에서 실제 기본 앱 쓰기·복원을 포함해 다시 확인한다.

- 최종 제품 커밋 6c2d9b5. 설치 검사에서 올바른 파일 선택 및 시험 중인 실제 창을 관찰하도록 고친 후 전체 빌드·설치 실행 47837845814의 BIOS/UEFI가 모두 통과했다. 동일 ISO의 설정 및 측정 실행 47840554688도 통과했다. 원본 결과와 해시를 개인용 로컬 ISO와 함께 보존했다. 다음 단계는 Live USB 실기기 확인이며 측정 전 전력 정책은 적용하지 않았다.

## 2026-12-08~09 · v1.0.2–1.0.4 실기기 개선 (Claude)

- 1.0.2: lxqt-panel CPU 루프 근본 수정(작업 그룹 숨김 → 고정 런처만 숨김). VM 60초: lxqt-panel 29.1s → 0.01s, Xorg 27s → 0.15s. 실기기 top: lxqt-panel 75.7% → 0.3%.
- 1.0.3: 패키지 실행 권한(0644 설치) 회귀 수정, 업데이트 상태 고착 해제, Print/Win+I, 캡처 복사·저장 설정, RAlt 한/영(xkb 옵션), 검정 터미널, Breeze 포인터, 해상도·주사율 설정(15초 확인·로그인 복원), 로그인 화면 DPI·시계, GRUB 한글 글꼴·진행 막대·15초·saved default.
- 1.0.4: 글자 상단 바(고정 파일·터미널·브라우저 + 열린 창, 같은 칸 폭), 사용자 이름 지정(top-bar-names.conf), 바탕화면 시계, 텍스트 사이드바, 파일 관리자 터미널·압축 도구.
- 게시: 1.0.2/1.0.3/1.0.4 서명 APT 안정 채널(사용자 승인). main 병합 없음.

## 2026-12-12 UI 개선 재개
- 사용자 요청: 설치한 Kokage OS를 업데이트 가능한 형태로 개선하고 탐색기와 내부 앱의 디자인 품질을 높인다.
- 1.0.11 맥북 기준 소스 0be095c를 보존하는 feat/desktop-ui-polish에서 작업. 기존 시각 개선 c3e4876의 공통 UI/설정/스타일 변경을 먼저 통합했다.
- 사이드바 제목·좁은 화면 전환, 카드 계층, 키보드 포커스 및 기본 Qt 목록/도구 모음 개선. 원본 디자인 토큰/SVG와 파일 작업 엔진은 유지한다.
- 상태 IMPLEMENTED, 현재 브랜치 네이티브 컴파일/화면/패키지 업데이트는 아직 NOT TESTED. APT 공개 배포 및 main 병합은 하지 않았다.
- 탐색기 전용 도구 모음/경로 입력 여백, 상태 표시줄 구분, 긴 탭 이름 가운데 말줄임·스크롤을 구현했다. 원본 모델/다중 선택/탭 닫기/단축키를 보존하는 Qt fixture와 Light/Dark 1x/2x 캡처 검사를 추가했다. 이 fixture는 실제 PCManFM 파일 I/O 또는 설치 검증을 대신하지 않는다.
- PR #23 및 네이티브 검사 48914216011 시작. 원격에 구현 커밋 3b3a98b/da449d9 보존. fixture의 QAction/QTabBar 헤더 의존성을 명시했다.
- UI 비용 비교 기준을 오래된 703b815 대신 이번 수정 직전 1.0.11 소스 0be095c로 맞췄다. 캡처는 실패 시에도 수집한다. 헤더 누락 수정 후 최신 커밋만 실행하도록 이전 검사는 concurrency로 취소했다.

- 최종 코드1d05c34: Native UI checks48914405051 전체 PASS(3m32s). source/컴파일/kit/Files fixture/샘플 격리/비용 비교 실행/전체 설정 캡처 성공. 중간 구버전 검사는 취소됐으며 실패와 혼동하지 않는다.
- 캡처·상세 로그 다운로드가403으로 차단돼 직접 이미지 검토와 수치 전사는 BLOCKED. 두 결과 서버 도메인의 네트워크 추가 초안 저장, 현재 환경 적용/게시 없음. 새 ISO/패키지 배포/설치한 맥북 변경은 하지 않았다. PR23과 업데이트 안내에 잔여 검증을 기록했다.

- 2026-12-12 캡처 검토: 첨부 ZIP의 82 PNG(설정78/Files fixture4)를 비교표 및 대표 원본으로 확인했다. 설정 테마/축소 메뉴는 관측 범위에서 확인. Files 다크의 밝은 목록/도구 모음과 2x의 다른 논리 작업영역을 발견하여 시각 FAIL/HiDPI 동일 조건 NOT TESTED로 정정했다. 검사 PASS 이력은 보존하되 시각 성공과 분리한다. 검토만 수행했으며 제품 코드/배포는 변경하지 않았다.

## GUI Polish Rev.1 개발지시서 — Phase A/B
- 첨부 지시서 수신. PR23 base0be095c/head e511b0f 및 draft/미배포 상태 재확인. docs/UI_POLISH_BASELINE_KO.md에 원본/생성경로·watcher·실제 앱 검증 계획을 고정했다.
- 기존 자동검사가 놓친 렌더 결함을 우선 실패시키고 실제 Debian PCManFM 및 동일 논리 HiDPI로 검증한다. 새 버전/정책/디자인 원본은 변경하지 않는다.
- PhaseB 검사 선행: viewport 빈영역/경로 입력/toolbar 여백의 geometry/DPR 기반5×5 ROI를 실제 토큰과 비교하고 역할별 팔레트를 JSON으로 기록한다. RGB 채널4/255 허용,25표본중24일치. 기존 코드에 먼저 실행하여 알려진 실패를 탐지하는지 확인한다(수정 전 기대 FAIL).
- 수정 전 검증48956816815(5b9e771): 강화 ROI 검사 exit10 FAIL. 앱 Window/Base는 다크 #0c1222/#131b2f인데 viewport/입력은 #ffffff, toolbar는 #efefef 및 고정 밝은 하위 팔레트였다.
- Files 전체 QSS를 제거하고 기존 QProxyStyle/네이티브 geometry로 대체했다. 사용자 stylesheet는 덮어쓰지 않는다. 같은1440×900 논리 작업영역의 Xvfb1x/2x 및960×640창을 검사하도록 수정했다. 수정 후 판정은 후속 실행 근거로 기록한다.
- 실제 Debian13 PCManFM/기본Qt앱 검사를 표준 Ubuntu Actions의 격리 컨테이너에 구성했다. QA 전용 LD_PRELOAD observer는 테스트 빌드에만 존재하며 배포 경로에 포함하지 않는다. 기존 kokage-azure 및 실제 watcher, 테스트 사용자 HOME/XDG, native 키 입력과 파일 바이트 검증을 사용한다.
- Debian 검사48957163759는 제품 컴파일/Qt6.8.2 kit PASS 후 QA staging 디렉터리에 kwin-session marker가 없어 준비 단계에서 종료됐다. 실제 앱 검사는 미실행. 기존 builder처럼 includes를 먼저 stage에 복사하도록 수정했다.
- QA staging 해소 후48957342375: 실제 앱 시작 전 SHA 기록에 필요한 git 패키지 누락으로 종료. 빌더 의존성에 추가하고 실패 시 manifest/프로세스 진단을 job log에도 남기도록 수정했다. 아직 실제 앱 PASS를 주장하지 않는다.
- 48957538927는 QA 사용자와 checkout 소유권 차이로 Git이 provenance 읽기를 거부했다. 전역 safe.directory를 바꾸지 않고 Actions의 검증된 GITHUB_SHA를 QA에 전달하여 해결했다. 테스트 프로필의 SHA 기록은 이 입력을 사용한다.
- 실제 PCManFM 실행48957754873: Light 목록 ROI는25/25일치. QHeaderView도 QAbstractItemView이므로 헤더를 목록 Base로 검사해 오탐했다. 헤더는 기존 painter의 surfaceSunken, 목록은 surface로 분류하고 둘 다 계속 검사한다(허용 오차/표본 수 변경 없음). 실제 Dark/파일 동작은 이 실행에서 미실행이다.
- 48957951085는 실제 PCManFM Light/Dark 및10회 전환 후 파일 작업의 xclip stdin 단계에서 타임아웃했다. clipboard 소유 데몬이 subprocess capture 파이프를 유지하는 테스트 호출 문제로 확인, 기존 검증기처럼 출력 파이프 없이 호출하도록 수정했다. 통과한 테마 하위 검사 상태를 즉시 기록하고 다크 새 프로세스 시작 검사도 추가한다.
- PhaseE 독립 준비: 기존1.0.11 아티팩트48899493535를 다운로드하고 원본패키지에 두 native ELF와 후보메타데이터만 overlay하는 후보 빌드/내용diff/격리 local설치·복구 검사를 추가했다. 공식 버전/서명APT/실기기는 변경하지 않는다. 실제앱 두 DPR 검사를 통과한 경우에만 실행된다. 현재 미실행.
- 같은 Debian SDK의 이전 패키지/후보 native를5회 교차 실행해 창 표시/PSS 표본을 보존하는 측정을 추가했다. 전체세션/에너지와 구분한다.
- 48958195775 실제 테마 검사 PASS 후 복사 결과 대기 FAIL: 테스트 navigate()가 경로를 CLIPBOARD에 넣어 파일 URI clipboard를 덮어쓴 것이 원인이다. 파일 엔진을 바꾸지 않고 주소 입력을 Qt IME commit event로 전달해 native 경로편집/Enter는 유지하며 clipboard를 보존한다. 한글 입력 이벤트와 실제 Fcitx 세션 검증은 구분한다.
- 실제 앱의1x/2x 시험에도 동일1440×900 논리 작업영역 및960×640 client area 단언을 추가했다. 각 PNG/상태JSON을 찾는 인덱스를 생성하며 Control Center의 sample-data 범위를 명시한다. 원본 이미지를 보정하지 않는다.
- 48958455072/4eaabdc: Debian13 실제 앱1x/2x 테마/파일바이트/충돌취소 및 두 Qt앱 실행·캡처 PASS. 로컬후보1.0.11+pr23.4eaabdc4bd4d 빌드/설치/복구/프로필바이트·표준설치플러그인ROI PASS. 5회교차측정에서 Control85.09→85.74ms/PSS40585→40879KiB, PCManFM215.08→217.92ms/PSS41210→39836KiB. 전체세션/전력 추론 없음.
- 실제클라이언트960×640 단언/캡처 인덱스와 설정700×520 시스템페이지의 Ctrl+End/마우스휠 접근검사를 후속후보에 추가했다. 기존토큰/버전/맥북정책은 그대로다. 새 캡처 다운로드는 productionresultssa10.blob.core.windows.net 정책으로 차단되어 직접 시각검토는 아직 BLOCKED.
- 48958958711은 명시적960×640 실제앱/파일 검사를 진행했지만 Control Center 키보드스크롤 assertion에서 실패했다. 여러 앱을 닫은 뒤 새 창을 명시적으로 활성화하지 않은 테스트였으므로 우선 원인 분리: native window ID/active window/focus를 기록하고 X11 windowactivate 후 키 입력을 보낸다. 제품 스크롤 결함으로 단정하거나 검사를 제거하지 않는다.
- 추가: 대표 Sakura Light/Dark 전환, 커스텀 팔레트가 기존 watcher에 의해 덮어써지지 않는 fixture 검사. 반복 검사는20회 전환=10왕복으로 계수를 명확히 했다.
- 48959251756에서 창활성/focus를 확인해도Ctrl+End는 이동하지 않았다. Qt6.8.2 공식 qabstractscrollarea.cpp1194~1260은 PageUp/PageDown/방향키만 처리하고 다른키는무시함을 확인했다. 필수요건은키보드하단접근이므로 지원키PageDown으로실제범위하단도달을 계속검사한다. 이전실패/원인과테스트가정을보존하며제품에임의단축키를추가하지않는다.
- 대표앱QTerminal stderr에서 ForegroundIntense/BackgroundIntense 누락 및blackfallback을확인했다. 원본디자인값은바꾸지않고canonical stage-design.py에서각기존normal역할색을intense역할에도명시한다. 후보패키지diff허용범위에해당Kokage terminal리소스만추가하고값동일성검사를넣었다. QA에는실제제품의Qt 한국어번역패키지도추가한다.
- 48959787775/9a88c94: 실제 Debian1x/2x에서20회테마전환/새다크프로세스/Sakura/파일무결성/충돌취소/두기본앱/설정PageDown하단·마우스휠 검사 PASS. 후보패키지 빌드/업그레이드 후 표준설치경로 fixture프로브가134로종료하여전체FAIL, 로그파일을job에도노출하도록보강한다. 설치·복구완료로보고하지않는다.
- 배경ROI 외 실제한글행의전경픽셀과4.5대비 검사를추가했다. 안티앨리어싱허용32/255,아이콘영역제외,최소8텍스트픽셀을명시한다. 실제PCManFM의Kokage액션단일등록으로스타일적용도단언한다. 이추가검사결과는후속실행으로확정한다.
- 48960294034: 실제앱의텍스트/배경/스타일중복/20전환/두테마계열/파일동작/작은설정접근 검사두DPR PASS. 설치프로브134의로그는libqxcb.so로딩후display:99에연결실패이며스타일로딩이전의QA X접속문제였다. 실제앱과같은비특권qa사용자/존재하는격리HOME/별도인증된Xvfb:147로통일하고X서버로그도보존한다. X인증비활성화나검사생략은하지않는다.
- 후보설정보존검사를두개의실제QA사용자프로필전체로확대했다. 실제테마/탐색기/Qt앱실행후남은설정·테스트파일의내용/모드/심볼릭링크를지문으로기록하고후보설치·복구후동일성을검사한다. 실사용HOME은대상이아니다. 후속실행전까지미검증으로유지한다.
- 최종P0상태보존검사: 서로다른두탭을열고현재탭의한글파일을선택한상태로20회테마전환을수행한다. 탭수/탭이름/현재탭/경로제목/선택행이동일한지각전환에서단언한다. 선택행의텍스트대비는실제selection역할을사용한다. 후속실행전까지미검증이다.
- 48961871737: 두탭상태검사는새탭index=1을가정했으나실제PCManFM은새탭을앞(index0)에삽입했다. 경로/탭이름은정상이었다. 새탭위치를강제하거나검사를빼지않고전환직전관측한current_tab을기준으로전환후동일성을검사한다. 기본앱의탭정책은변경하지않는다.
- 48962184256 실제두탭/현재탭/경로/선택행20전환과후보설치·복구프로필검사 PASS. 실제1.0.11 패키지를같은SDK에설치한before캡처도추가해원본/후보PCManFM을동일작업영역에서구분한다. baseline색상관측값은비교용으로그대로기록하며정상으로위장하지않는다. before두프로필과after두프로필의업데이트보존을함께검사한다.

- 48962858879 / 934adb3 최종 자동 검사 PASS(19:23~19:26 KST). 원본1.0.11 PCManFM before1x/2x 캡처와 후보 after1x/2x, 실제 프로필4개를 모두 보존했다. 원본은 초기Light/Dark Base가 맞지만 Light 복귀 snapshot의 #131b2f 잔존을 기록했다. 지속 시간은 미측정이며 후보20회 전환은 모두 PASS.
- 후보 local 설치/복구·표준 설치플러그인·프로필 지문 PASS. 같은SDK5표본 Control81.39→82.09ms/PSS40594→40820KiB, PCManFM210.07→208.96ms/PSS41286→39929KiB. 전체세션/전력 효과로 해석하지 않는다.
- 최종 artifact16612136314, ZIP SHA256 f2da47832b299a9620dbdcd86cacc9c66cc8699bca3ff3c6a9aea9a5a490d9f0. 다운로드1회 시도는 새 host productionresultssa6.blob.core.windows.net에서 exit1. 서명URL/토큰 기록 없음. 직접 시각승인은 BLOCKED, 이후 전수기능/설치VM/서명경로는 NOT TESTED로 보고한다.
- docs/UI_POLISH_REPORT_KO.md에 지시서17절 대응 전후/원인/T01~T32/성능/자료/다음게이트를 정리하고 관련상태 문서를 갱신한다. 미병합/미배포/draft 유지. 문서만 후행할 때 검증한 코드 SHA934adb3와 구분하며 불필요한 Linux 재빌드는 하지 않는다.

## 2026-12-12 · Lumen / Shizuku Preview

테마 2종과 배경 4종을 생성기에 연결했다. 개인화의 테마·배경·독 선택, 설정 복구, 별도 읽기 전용 파일 탐색기를 추가했다. 메인과 배포 채널은 유지한다.

fdbbf40의 Debian 컨테이너에서 패키지 설치·복원과 사용자 설정 보존을 확인했다. 최소 설치에서 SVG 폴더가 표시되지 않아 qt6-svg-plugins를 두 미리보기 패키지의 필수 의존성에 포함했다. 도구 및 원복 절차는 docs/COLLECTIONS_PREVIEW_KO.md에 기록했다.

수동 검토에서 PCManFM의 위치 목록에 직전 테마 글자가 남는 현상을 확인했다. fdbbf40의 같은 창 캡처를 다시 검사하면 1× 48장 중 16장, 2× 48장 중 24장이 새 위치 목록 글자 검사에서 기준에 못 미쳤다. 기존 파일 본문 검사는 이 영역을 보지 않았다. Fm::SidePane이 테마를 받을 때 하위 PlacesView가 이전 Kokage 색을 고정하지 않도록 하고, 앱 팔레트가 바뀐 직후 실제 위치 목록의 잉크 픽셀과 텍스트 역할을 검사한다.

## 2026-12-13 · Studio 독 폭 수정

사용자 설치 VM에서 2× 독이 물리 2px에 머물렀다. LXQt Panel 2.1.4에서 width=1, width-percent=false는 고정 1 논리 픽셀이다. 새 분리 설정은 중앙 정렬, 폭 40%로 지정한다. 원래 도구가 만든 1px 분리 설정만 다음 테마 적용 때 보정한다. 분리·클릭·해제를 실제 lxqt-panel과 임시 실행 항목으로 검사한다. [LXQt 패널 기하 계산](https://github.com/lxqt/lxqt-panel/blob/2.1.4/panel/lxqtpanel.cpp)

## 2026-12-27 · 팬 보조
팬 수동 고정 대신 기존 SMC 자동 제어의 하한만 선택적으로 올린다. 기존 CPU 제한은 유지한다. 런타임 복구 기록과 ExecStopPost, 절전 후 재시작, 패키지 제거·다운그레이드 처리를 추가했다. Git HTTPS 인증서 오류로 연결된 GitHub API와 원본 blob SHA를 이용했다.


## 2026-12-28 — A1502 Firefox 영상 최적화 (1.0.18)
- MacBookPro12,1 + 단일 Intel Iris 6100(8086:162b), VA-API H.264 VLD 확인 시에만 지원되지 않는 VP9 MediaSource와 AV1을 기본값으로 제한합니다. 최신 GPU, 다중 GPU, 탐지 실패, H.264 미확인 시 변경하지 않습니다.
- 잠금 없는 기본값만 사용: 기존 사용자값, 프로필·확장·정책·보안 및 CPU/팬 설정을 수정하지 않습니다. 부팅 시 1회 검사, 지속 프로세스 없음. `/etc/kokage/disable-firefox-video-optimization` 파일로 전체 기능을 끄고 재부팅하거나 Firefox about:config에서 사용자값으로 재정의할 수 있습니다. 패키지 롤백으로 관리 링크도 제거됩니다.
- Fixture 6개 PASS(로컬 Python 3.12). 실제 하드웨어 디코딩·온도·팬·프레임 손실·ISO/설치 용량 및 유휴 전력 비교는 NOT TESTED; update/CI 상태는 Actions에서 확인해야 합니다. 실기기에서 동일 스트림·해상도·전원 모드의 평균/최대 온도와 프레임 손실을 비교합니다.
