## 2026-12-27 · Kokage 1.0.17 배포 완료

- [PR #25](https://github.com/SEJIN0523/Kokage-OS/pull/25) · [빌드](https://github.com/SEJIN0523/Kokage-OS/actions/runs/52025573787) · [서명 및 실서버 확인](https://github.com/SEJIN0523/Kokage-OS/actions/runs/52027792534)
- PASS. 개인 안정 APT에서 kokage-desktop 1.0.17 설치 후보 확인. 게시된 InRelease 서명, Packages 해시 및 빌드 패키지 SHA-256 일치. 기본 Apple 자동 유지. 설치 후 설정 → 배터리 · 전원 → MacBook 팬 제어에서 선택.
- PASS. Qt 빌드, 모의 센서 10개 시험, 1.0.15에서 1.0.17로 설치 후 복귀, 서명 시험 저장소에서 모의 후속 버전과 롤백. 이전 1.0.16 파일 누락 없음.
- NOT TESTED. MacBookPro12,1 실기기 RPM·온도·절전 복귀 및 설치. 이번 빌드에서 전체 BIOS/UEFI VM 회귀는 실행하지 않았다. [검증과 복구](docs/MACBOOK_LOW_HEAT.md).

## 2026-12-25 · Kokage 1.0.16 보안 강화

- PASS: ISO 빌드, BIOS·UEFI Live와 설치본의 방화벽·AppArmor·보안 업데이트 타이머, 로그인·잠금·절전 복귀. UEFI 2× 설치 회귀 전체. [실행](https://github.com/SEJIN0523/Kokage-OS/actions/runs/51751310108)
- PASS: 부팅된 Debian 13 컨테이너에서 1.0.15 → 1.0.16 → 1.0.15 → 1.0.16. 서명 시험 저장소에서 온라인 업데이트와 되돌리기.
- PASS: BIOS 1× 설치 회귀 13개 기능. 첫 실행에서는 설정 앱 시험의 창 조회 경합으로 1개 항목 FAIL이었고, 시험 수정 후 같은 ISO로 통과했다. [재검증](https://github.com/SEJIN0523/Kokage-OS/actions/runs/51755931243)
- NOT TESTED: 실기기(Lenovo · MacBook)의 업데이트, Wi-Fi·테더링·VPN, 배터리 영향, Secure Boot.
- 배포: 2026-12-25 사용자 승인으로 PR #24를 병합하고 서명 APT에 1.0.16을 게시했다. [배포 실행](https://github.com/SEJIN0523/Kokage-OS/actions/runs/51760499419) · SHA-256 `6a9593aa22cbaeaf083720e9d51cba9790ab6ad80f8f20ec81db0282a39f596d`. main 병합은 실기기 확인 이후로 보류한다.

## 2026-12-13 · Kokage 1.0.15 Studio Ink 검토 후보

설정 → 개인화 → Studio 꾸미기에서 확정 디자인 Ink를 적용한다. 선택을 저장한 프로필은 그 선택을 다시 연다. 배경 체크를 끄면 현재 이미지와 배경 연동 방식을 유지한다. 설치 VM의 Shizuku 다크 1×와 Lumen 라이트 2×에서 시작 메뉴·기본 탐색기·하단 독을 적용 전후로 비교했다. 이 빌드는 로컬 검토용이다. [기반 Studio CI](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49032742121).

## 2026-12-13 · Studio 단색 아이콘 시험판

설정 → 개인화 → Studio 꾸미기에서 현재 테마, Shizuku 또는 Lumen과 모드, 아이콘을 선택해 ‘한 번에 적용’을 누른다. 배경은 체크했을 때만 테마를 따라간다. 직전 Studio 적용 이후 별도 수정이 없으면 ‘직전 적용 취소’로 복원할 수 있다. [Debian 13 실행 결과](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49032742121). 디자인 선택 전 검토용 빌드이며 공식 업데이트는 1.0.14를 유지한다.

## 2026-12-13 · Kokage 1.0.14

상단 작업 표시줄을 글자 중심으로 복원했다. 설정 → 업데이트 → Kokage 업데이트에서 ‘업데이트 확인’과 ‘1.0.14 설치’를 누르고 설치 후 다시 시작한다. 하단 독, 고정 앱, 사용자 테마와 배경은 유지한다. [빌드·LXQt 화면 검사](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49008495185) · [서명 배포](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49009392211).

## 2026-12-13 · Kokage 1.0.13

기본 파일 관리자와 데스크톱 공통 화면에 디자인을 적용했다. [사용법과 범위](docs/COLLECTIONS_PREVIEW_KO.md) · [빌드](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49005624920) · [서명 배포](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49006334193). 상단 패널과 사용자 배경을 그대로 유지한다. 다음 작업은 설치된 KWin 세션에서 창 제목줄, 독의 전환과 추가 모니터 배치를 확인하는 것이다. main과 PR #23은 변경하지 않았다.

## 2026-12-13 · 1.0.12 데스크톱 업데이트

[설정과 파일 사용법](docs/COLLECTIONS_PREVIEW_KO.md) · [빌드](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49001367802) · [서명 배포](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49002141383). 1.0.11의 저발열 프로필과 기존 파일 연결을 유지한다. 다음 단계는 MacBook에서 사용자가 선택한 테마와 패널의 실제 사용성 확인이다. PR #23과 main은 변경하지 않았다.

## 2026-12-12 PR #23 설치 VM 최종 검증

- 설치형 Kokage VM에서 업데이트 GUI의 인증 취소·암호 거부·정상 설치·인증 롤백을 확인했다. 실제 즐겨찾기, 휴지통 복원과 5,001개 파일 목록을 검증했다.
- 같은 VM의 세션 PSS는 433.96 → 432.22 MiB, 게스트 유휴 CPU 중앙값은 0.075 → 0.025%였다. [T01~T32와 측정 조건](docs/UI_POLISH_REPORT_KO.md)
- 검토용 패키지 소스 `293f5d27ba25`. PR #23은 `feat/macbook-low-heat-1.0.11`을 기준으로 draft다. 병합과 공개 배포는 오너 승인 대기다.


- 기준: 맥북 1.0.11 소스 `0be095c`, 브랜치 `feat/desktop-ui-polish`, [PR #23](https://github.com/SEJIN0523/Kokage-OS/pull/23).
- IMPLEMENTED: 탐색기 전용 도구 모음·경로·탭·상태 표시줄 정돈, 기본 Qt 앱의 목록/헤더·선택 표현, 공통 카드/설정 사이드바·좁은 화면 대응. 기존 디자인 원본·파일 작업 엔진·개인 설정 유지.
- PASS: [Native UI checks 48914405051](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48914405051), 소스 `1d05c34`. 전체 소스 검사, 네이티브 스타일/설정/도구 컴파일, 공통 키트 회귀, Files Qt fixture Light/Dark 1x/2x, 샘플 모드 시스템 명령 금지, 1.0.11 기준 비용 비교 실행, 설정 페이지 3개 창 크기×Light/Dark 캡처. 3분 32초 종료.
- 시각 검토 완료: 사용자 첨부 ZIP 82장으로 확인. 설정 화면의 카드/테마/축소 메뉴는 캡처 범위에서 확인했으나 **Files 다크 fixture는 FAIL**(목록·도구 모음이 밝게 남음). 2x fixture의 논리 작업영역도 달라 동일 조건 비교 아님. [검토 기록](docs/UI_CAPTURE_REVIEW_KO.md). 네트워크 다운로드와 비용 수치 전사는 여전히 BLOCKED. 자동 검사 PASS를 다크 시각 PASS로 해석하지 않는다.
- NOT TESTED: 이 후보의 실제 PCManFM 파일 I/O·새 ISO/설치·APT 버전 간 업데이트·맥북 시각/성능/전력. fixture는 실제 앱/실기기 검증이 아니다.
- 배포: 기존 `kokage-desktop` 패키지 경로로 전달 가능한 소스. 새 버전 패키지 빌드·업데이트 검증·서명 APT 게시 전이므로 설치한 OS에는 아직 반영되지 않았다. main 병합/공개 Release/실기기 변경 없음.
- 상세: [업데이트 경로와 검증 구분](docs/UI_POLISH_UPDATE_KO.md).

---

# Project status

## 1.0.10 키보드 개선 후보 (2026-12-12)

1.0.9 실기기: 단축키 마커 두 개가 있는데 Alt+F4가 누락됐음. 마커 백업 후 재로그인하여 복구 (PASS), hid_apple fnmode=2 및 오른쪽 Command → Hangul 직접 변환을 사용자가 확인(PASS, 임시 변경). 정식 설정 UI/저장/복구와 누락 단축키 검증을 구현. 단위 fixture와 1.0 계열 단위 회귀 PASS. 새 설치본/온라인 업데이트 및 물리 재부팅 검증은 별도 상태로 확인.

## Security Hardening 1.0 통합 후보 (2026-12-08)

`feat/security-hardening-1.0`의 Debian 보안 업데이트, IPv4·IPv6 방화벽, 요청형 ClamAV·무결성 진단과 Control Center 보안 페이지를 구현했습니다. 빌드 커밋 `476f8c2a66150083cc498729f1ad08abac6dde44`, 후보 패키지 `1.0.1+security3`, ISO SHA-256 `eacdb611a0433cff24840dabd3642b63a6c4d6b2cba9c3b79b12d93445b00b87`입니다. `artifacts/security-1.0-candidate/`에 ISO, SHA-256과 검증 기록을 내려받았고 ISO 해시를 확인했습니다. 기존 v1.0.1 검토 ISO는 `artifacts/baseline-v1.0.1/`에 보존했습니다. Actions의 ISO 아티팩트는 2026-12-15 13:31:29 KST까지 보관됩니다. [ISO 빌드·통합 검증](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47985689393)

| 시험 | 결과 |
| --- | --- |
| BIOS 다크 100%, UEFI 라이트 200% | 둘 다 Live, 설치, ISO 없이 부팅, 로그인, 오인증 거부, 잠금·절전, 네트워크·오디오, 앱 기능 13개 및 서명 APT PASS |
| 설치본 보안 단위 및 AppArmor | 양쪽에서 기본 drop 체인, APT·ClamAV 타이머, Debian 기본 단위의 중복 실행 방지, AppArmor 시험 프로필 로드·차단 PASS |
| 네트워크 및 자동 업데이트 | IPv4/IPv6 기본 차단·예외·복원 및 타 방화벽 테이블 보존 PASS. 서명 `trixie-security` 전용 실제 자동 적용과 변조 색인 거부 PASS |
| Debian 공식 ClamAV | 정의 다운로드, EICAR, 정상 파일, 정의 없음·권한 오류, 취소 후 프로세스 미잔존 PASS. 엔진 최신 권장 버전 차이와 약 964 MiB 피크를 기록 |
| 비공개 Store 연동 | Debian 13 APT·권한·네트워크·잠금 및 공통 APT 정책 거부, Fedora 44 Flatpak PASS. 실제 데스크톱에서 Store의 보안 페이지 이동은 NOT TESTED |
| 물리 장치·Secure Boot | NOT TESTED |

사용 RAM 증가량 `27.28 MiB`로 목표 20 MiB를 넘겼습니다. Debian 기본 종료 보조 서비스를 유지했습니다. [사용·복구 안내](docs/SECURITY_HARDENING_KO.md) · [자원 실측](BENCHMARKS.md) · [공식 정의 검증](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47985689569)

## v1.0.1 검토 수정 후보 (2026-12-08, `fix/v1-review` 64f1f09)

전체 검토에서 찾은 결함(업데이트 설치 · 되돌리기 요청이 스스로 막힘, 큰 업데이트 교착, Wi-Fi 실패 프로필, 공유 ESP의 Hiyori, 충전 보호 재적용)을 고치고 `feat/gui-v1-final` 마지막 커밋 5개를 합쳤다. [47957117601](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47957117601): 빌드 PASS, BIOS 1× 전체 PASS, UEFI 2× 파일 시험만 FAIL(재실행 47962059617에서도 파일 시험 FAIL, 나머지 PASS). ISO SHA-256 `ed717dd0a845b9dac91bc01c4356a7902404f3f66a10844cbb0e4d3c4a369c6e`. 실기기 NOT TESTED. 상세: `docs/V1_SYSTEM_PROGRESS.md`.

## v1.0 최종 설치용 ISO (2026-12-08, `feat/v1-system` eeef330)

SHA-256 `ff0dfa5c096eaeed70b6e36aba682f8a2a9a58678e7c248b358f6a310aa6c7ea`. BIOS 1× · UEFI 2× 설치 회귀 전체 PASS(47937430050). 서명된 Kokage APT 저장소(GitHub Pages)에 `kokage-desktop 1.0.0` 게시, 실제 버전 간 업데이트 · 되돌리기 PASS(47936953595). 실기기 NOT TESTED, main 병합은 실기기 검증 뒤.

## v1.0 시스템 · 통합 (2026-12-08, `feat/v1-system`, Claude)

GUI v1 final(e95dde2) 위에 오른쪽 Alt 한/영, APT 기반 온라인 업데이트(`kokage-update`: 확인 · 설치 · 되돌리기 · 알림), 작업 표시줄 설정 백엔드, Live USB 부팅 메뉴 · 설치 후 GRUB의 Windows/Hiyori 항목, 충전 보호(`kokage-battery`), Wi-Fi 목록 · 암호 연결을 더했다. 후보 ISO e7c9450 SHA-256 `2cc811e898ea028fb0b60a3ee929f1b63280b399ee177eb5c00fc27d2094d083` — BIOS 1×와 UEFI 2× 설치 회귀 PASS, 실제 설치본에서 v1 시스템 점검 PASS. 실기기 NOT TESTED. 상세 · 다음 작업: `docs/V1_SYSTEM_PROGRESS.md`, 설치: `docs/INSTALL_TRIPLE_BOOT_KO.md`.

## 최종 GUI 개편 — 실기기 피드백 · 테마 패밀리 · 업데이트 화면 (2026-12-08, `feat/gui-v1-final`)

SSD 설치 전 마지막 대규모 GUI 변경. PR #16 RC 소스(`87e84e7`)에서 분기해 Codex 백엔드를 보존했다. 인계: `docs/HANDOFF_GUI_FINAL.md`.

- **하단 단일 작업 표시줄 — IMPLEMENTED · PASS(실제 세션)**: 위 띠 + 도크를 48px 전체 너비 하나로. 고정 앱이 실행되면 고정 아이콘에 실행 · 활성 표시를 하고 작업 단추를 숨겨 중복이 없다(실제 세션 확인).
- **크기 · 비율 — IMPLEMENTED**: 글자 14px · 컨트롤 36 · 행 40 · 제목줄 단추 보통 · 터미널 11pt, 앱 아이콘 28 · 트레이 20, 앱 타일 글리프 확대. 첫 로그인 기본 배율은 패널 dpi로(15.3형 1920×1200 → 150%, NOT TESTED 실기기).
- **실시간 테마 · 테마 패밀리 7종(라이트 · 다크) — IMPLEMENTED**: Azure · 사쿠라 · 숲 · 안개 · 노을 · 모노 · 히요리 헤리티지, 대비 규칙 14조합 PASS, 새 설치 기본 Azure 라이트.
- **Kokage 캡처 · 화면 분할 — IMPLEMENTED · PASS(실제 세션)**: 영역 캡처 · 자동 저장 · 클립보드, Win+Z 2/4분할 배치.
- **개인화 · 업데이트 화면 — IMPLEMENTED**: 테마 미리보기 · 즉시 적용 · 복원. `kokage-taskbar` · `kokage-update` 백엔드 슬롯(백엔드 없으면 읽기 전용 · 연결 안 됨 표시).
- 비용: 세션 프로세스 22 → 22, 세션 PSS 334.0 → 327.1 MiB, 유휴 CPU 0 → 0 (`BENCHMARKS.md`).
- 실기기 · 설치 회귀 · 전력: NOT TESTED (Codex, 시스템 백엔드는 `feat/v1-system`).

## 개인 실사용 v1.0 RC · 6c2d9b5

Claude GUI v1을 보존한 전체 빌드에서 BIOS 및 UEFI Live, 디스크 설치·부팅, 실제 로그인, 수동·자동 잠금, 암호 거부와 인증, 절전 복귀, 13개 실사용 기능 및 서명된 APT 설치·제거가 두 환경 모두 통과했다. Control Center의 네 백엔드, 기본 앱 변경 및 복원, 해상도 15초 자동 복원과 150% 창 배치도 통과했다.

- ISO 1,771,438,080바이트. SHA-256 `31267dea7f98f78b4c775acf4a492b58c0008e8ad8dc72446b124ddc0818587d`. Windows에서 받은 파일과 빌드값이 일치한다. [개인용 빌드 및 설치 검증](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47837845814) · [설정 및 성능 검증](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47840554688)
- 실기기 단계는 Lenovo의 Live USB 확인부터 시작한다. OLED 밝기, 무선 연결, 마이크, 덮개, 충전 한계, 실제 전력, Secure Boot는 현장에서 확인한다. 디스크 변경은 별도 승인이 필요하다. [설치 및 측정 절차](docs/PERSONAL_RC_INSTALL_KO.md) · [성능 비교](BENCHMARKS.md)


## GUI v1 마감 — 개인 실사용 후보 (2026-12-07)

GUI 기능 확장을 동결했다. 인계 문서: `docs/HANDOFF_GUI_V1.md`. KWrite 라이트/다크 연동, 1920×1200 4개 배율 검증(겹침 없음), Control Center 백엔드 슬롯(가짜 컨트롤 없음), 기본 앱 시각 결함, Plymouth 메시지 보존, 기본 ISO 대비 비용 비교를 마쳤다. 다음: Codex 백엔드 4종 · 실기기 검증. main 병합 · 공개 Release 보류.

## GUI 구현 2단계 — 스타일 통일과 실제 세션 확인 (2026-12-07, `feat/claude-gui`)

- **Kokage Qt 스타일 = UI Kit 그리기 — IMPLEMENTED**: LXQt + KWin 세션의 모든 Qt 앱(PCManFM-Qt, LXQt 도구, KWrite, QTerminal 등) 표준 컨트롤을 UI Kit 그리기 함수로 그린다. 사용자 정의 팔레트도 같은 역할로 옮긴다.
- **실제 세션 검증 — PASS(시각 검토)**: `gui-review.yml`이 검증된 `7cfab2b` ISO를 현재 소스로 다듬어(패키지 · 커널 · 설치기 재사용) QEMU에서 런처 · Control Center 6쪽 · 키보드 포커스 · 파일 · 알림 · 한글 입력/후보 · 앱 · 세션 끝내기 · 잠금(틀린 암호 · 해제) · 로그인 · 부팅/종료 화면을 라이트 1× · 다크 2×로 캡처했다. 잠금 해제와 화면 전환이 모두 끝까지 진행됐다.
- **세션 마감 — IMPLEMENTED**: KWin 제목줄(작은 단추 · 왼쪽 제목 · 핀 없음), 위쪽 띠(코카게 칩 · 날짜 시계), 도크 섬(다크 대비), 런처 QSS, 알림 위치, 파일 기본값(경로 단추 · 자세히 보기 · 열), 세션 끝내기 카드, 로그인 카드 CSS, 잠금 표시기, Plymouth 상태 문구(부팅 "시스템을 준비하는 중" · 종료 "안전하게 종료하는 중", 실제 VM 확인 47807971834).
- **예시 데이터 · 캡처 격리 — PASS**: 모든 시스템 명령을 실행 전에 막고 `--sandbox-check`로 CI에서 확인.
- 백엔드 연결 규격: `native/kokage-control/BACKENDS.md` (Codex).
- 실기기 · 설치 회귀 · 전력은 NOT TESTED(이번 범위 밖). VM 화면은 실기기 결과가 아니다.

## GUI 구현 — Claude Code 전담 (2026-12-07, `feat/claude-gui`)

역할 변경: 실제 GUI 구현과 시각 품질은 Claude Code가 맡는다. PR #10 `7cfab2b`에서 분기한 독립 브랜치이며 PR #10과 검증된 ISO는 건드리지 않는다. PR #14(v4) 디자인을 함께 반영했다.

- **Kokage UI Kit 확장 — IMPLEMENTED**: 토큰에서 의미 색 · 반경 · 크기를 생성(`generate-ui-header.py`), 시안의 선 아이콘 60종을 경로 데이터로 생성(`generate-ui-icons.py`). `kit.h`에 단추 · 스위치 · 분할 단추 · 드롭다운 · 슬라이더 · 탭 · 진행 · 태그 · 알림 · 카드 · 설정 줄 · 통계 · 속성 목록 · 상태 화면 · 권한 · 사이드바 · 페이지 머리 · 페이지를 추가했다. moc · QtSvg · 상주 서비스 없음.
- **Control Center 재구성 — IMPLEMENTED**: v4 정보 구조 12페이지(시스템 정보·진단 탭, 시스템 모드, 배터리·전원, 네트워크·Bluetooth, 디스플레이·배율, 소리, 입력 장치, 내 컴퓨터, 개인화, 기본 앱, 계정, 업데이트). 기존 수집기 · `kokage-profile` · `kokage-azure` · UDisks2 동작과 안전 검사를 그대로 사용한다. 새 동작: 배율 선택이 기존 `kokage-azure --scale`을 호출, 업데이트 수를 `apt list --upgradable`(읽기 전용)로 표시, 계정 페이지의 암호 변경은 QTerminal의 `passwd`(PAM)를 연다. 창은 작업 영역(스트럿 제외) 안에 맞춰 연다. 폭 760 미만이면 사이드바가 아이콘만 남는다.
- **검증**: 로컬 Qt 6.8.2(offscreen) 빌드 · 키트 검사 PASS, 예시 데이터로 라이트/다크 × 1230×694 · 912×530 · 700×520 전 페이지 캡처를 시안과 비교했다. **실제 LXQt/KWin 세션 · VM · 실기기 실행은 NOT TESTED** — Codex 통합 검증 대상.

## 디자인 v2 Preview 검증 결과

`3582e99` ISO(1,946,484,736 bytes) SHA-256 `60084d576f1c262c3e162c9df81488aaa425c34f80d37f803a080b4308473397`. v1의 설치기·커널·패키지를 재사용하고 Live initrd의 글꼴 설정을 갱신했다. BIOS Dark 1×, UEFI Light 2× 설치와 그래픽 로그인, 오답 거부·정상 인증, 유휴 잠금·절전 왕복, 양쪽 13개 앱 기능, 서명된 APT 갱신·설치·실행·제거 검사를 통과했다. 실제 QMP 화면과 CPU·메모리 원본은 [Actions 47742101441](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47742101441)에 있다. Light 2×에서는 도크가 설정 창 아래쪽과 일부 겹쳐 시각 검토 대상으로 남아 있다. 실기기·최종 디자인 승인 대기.

## 디자인 시스템 v2 통합

PR #10에서 디자인 원본 PR #11 `d103acbf7ec9e57ef62eebda72fe2c91d66bda59`와 PR #12 `f87fe4b12b52515a2b1817728ed296c37c46d947`를 사용한다. 앱용 토큰으로 Qt 팔레트와 공통 치수를 생성한다. Control Center가 정보 카드, 반응형 사이드바, 제목 체계 및 F6 영역 이동을 사용한다. Debian 패키지의 정적 Pretendard와 중복되지 않도록 기존 OFL Variable 원본을 유지한다. 비교 기준은 703b815 ISO다.

## 2026-12-07 · LXQt/KWin 및 디자인 v1 통합

PR #11 d103acb의 원본 토큰과 SVG를 PR #10에 도입했다. 정적 Qt Widgets 라이브러리의 첫 소비자는 Control Center다. 세부 컴포넌트는 후속 디자인 명세와 실제 화면 검토를 거친다.
기존 빌드 47733866710(3335a8c)의 LXQt 세션 2.1.1-1, KWin 6.3.6-1+deb13u1, BIOS/UEFI Live 화면 검증 통과. 설치 회귀 작업은 둘 다 실패했다. BIOS에서 디스크 부팅·그래픽 로그인·잘못된 암호 거부·정상 인증은 통과했으나 자동 잠금과 파일·캡처·APT 검사가 실패했다. 원본 ISO와 로그는 비교용으로 보존한다.

현재 목표: 다양한 시스템용 올라운드 데스크톱 OS. 자원 절대 제한·특정 노트북·무컴포지터/DE 고정 정책을 해제했다. 최소 Plasma+KWin을 채택하고 추가 DE 비교를 종료했다. 검증된 Preview를 보존하며 제품 UI와 System Profiles를 개선한다. 상세 정책은 AGENTS.md와 마스터 계획의 최신 절을 따른다.

현재 기본 편집기: 한글 시작 UTF16 BOM의 실제 자동 판별 결함으로 새 후보는 Debian KWrite/KTextEditor를 선택했다. 자체 포크 대신 표준 업데이트를 따르며 사용자 메뉴에 편집기 하나만 노출한다. 소스/네이티브 컴파일 PASS(82896bc), 47698073169 BIOS/UEFI에서 실제 UTF8·한글 시작 UTF16 내용 저장·미저장 취소 PASS. BOM 유지 강화 검사는 후속이다. 기존 6b 이미지 대비 패키지 순증 4개/33.38MiB Installed-Size이며 별도 편집기 포크·서비스는 없다. 기존 FeatherPad ISO/source는 보존한다.

현재 작업(2026-12-07): 47682408982의 기존 ISO 재사용/동일 러너 네 구성 비교 PASS. 다음 Preview 기반은 최소 Plasma+KWin X11로 선택했다. 유휴 RAM 약 1075MiB라는 실측 비용을 받아들이고 업스트림 패널·검색·설정·효과를 재사용한다. Azure 색상/아이콘/레이아웃, PCManFM-Qt의 작은 Breeze 어댑터, Control Center의 표준 KDE 설정 연결, 수동 System Profiles는 IMPLEMENTED. 하나의 DE만 탑재하며 LightDM과 Debian 기본 KScreenLocker/PAM을 사용한다. 이전 i3lock-color/xss-lock 소스와 성공 ISO는 보존하고 새 이미지에는 중복 탑재하지 않는다. 47698073169에서 새 단일 DE ISO 빌드/혼입 방지, BIOS/UEFI 설치·디스크 부팅·LightDM 실제 로그인, 한글/Fcitx5/네트워크/오디오와 후보의 Light/Dark 1x/2x PASS. 네 모드 전환·정확한 복원·잠금 정책 보존 및 다수 일상 앱 실제 작업 PASS. 이후 기능 수정·실제 PAM 오인증 증거와 현재 설치 검사 상태는 아래 최신 통합 상태 및 .ci/plasma-preview-validation.json을 따른다. 기존 실패 원본과 성공 증거는 모두 보존한다.

e6fb37c LXQt ISO(47666175080)와 SHA256은 로컬 보존 및 태그 `preview-lxqt-e6fb37c`로 고정했다. 47683095297의 심화 앱 검사는 8개 범주와 서명 APT 설치/실행/제거 PASS, 파일 이름 변경·UTF16 편집·화면 저장 입력 드라이버 및 후속 설정 장면 FAIL이었다. 이전 인증 성공을 취소하거나 새 테스트를 PASS로 해석하지 않는다. 새 통합 후보에서 실제 창/대화상자 준비를 기다리도록 기존 GUI 코드를 수정한다.

## 최신 통합 상태 — 2026-12-07

230967a 빌드47703326518과 설정 복원 보호 재사용 조립 b435862/47705059746 PASS. b435 ISO 1,977,745,408bytes/1161패키지, SHA256 e78a9856c8ee261f5cce62411134c1a5ab2b8c68fe75c071c59a54ea38254908을 로컬에서도 확인했다. 패키지·커널·initrd·설치기·native ELF는 230 기준선과 동일하다.

최종 BIOS 47709135924 전체 PASS: 실제 설치·디스크 부팅·LightDM 로그인, 13개 일상 기능 범주·서명 APT 실제 설치/실행/제거, KScreenLocker PAM 오인증 거부/정상 인증·자동 잠금/해제·실제 S3/화면 복귀/복귀 후 인증을 확인했다. 같은 b435 ISO의 UEFI 47707076761도 인증·자동 잠금·실제 S3/화면/복귀 후 인증·종료 PASS다. 단 UEFI 전체 잡은 브라우저 X11 수집 경합으로 FAIL이므로 그대로 보존하며 전체 매트릭스가 모두 green이라고 표기하지 않는다. 이전230 UEFI의 실제 브라우저 작업 PASS와 수정 후 b435 BIOS의 전범주 PASS를 함께 보존한다. 두 환경에서 실제 KConfig 후속 수정의 복원 거부·설정 보존·정상 복원도 PASS. PAM과 보안 지연은 변경하지 않았다.

실제 메뉴 다섯 즐겨찾기와 모드 설정 페이지는 확인했다. 파일 창의 도크 아이콘 중복은 기존 매핑으로 해결되지 않아 추가 마감이 필요하다. 최종 디자인·다기종 실기기·실사용 승인, main 병합·공개 Release는 보류 상태다.

## 현재 Preview 개발 상태 — 2026-12-06

- 최종 제품 소스 d5af867, [재사용 조립 47658440798 PASS](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47658440798). ISO 1,642,070,016 bytes, 732패키지. SHA256 `3b742833ad734112897a95e2921f27161808a0eeff6e6a12ae281e0d5834a764`. 784ca8c에서 한국어 인증 상태 문구/글꼴 크기만 다듬었고 패키지·커널·initrd·설치기·native ELF 유지 및 CI 설정 배제 PASS.
- light-locker 제거, xss-lock + 고정 i3lock-color로 교체. LightDM과 Debian i3lock PAM 파일 유지. 상시 잠금 이벤트 수신기 하나이며 별도 인증·상주 테마 서비스를 만들지 않았다.
- [최종 47659245822 전체 PASS](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47659245822): 표준 VGA BIOS Dark1x(1280×800) / UEFI Light2x(1920×1200) 설치·디스크 부팅·실제 로그인·Debian PAM 패키지 무결성·잘못된/정상 암호·원래 세션 복귀·LXQt 자동 잠금·실제 절전과 복귀·화면 복원·복귀 후 인증 PASS. UEFI 종료 PASS. 일반 ISO에 테스트 계정/자동 설치 설정은 없다.
- VirtIO의 커널 복귀 후 화면 비활성은 47654915298에서 남았고, 동일 ISO의 표준 VGA에서는 해결됐다. 해당 가상 GPU S3 호환성 제한은 유지한다. 2x VGA의 선호 해상도/VRAM32MiB는 CI 장치 설정이며 제품 정책에 넣지 않았다. 성공한 visual 비교나 전체 패키지 빌드는 반복하지 않았다.
- PR5 선택 참조의 로고·물결 배경·Pretendard·JetBrains Mono·다색 아이콘·창 버튼·도크/메뉴를 통합했다. Light/Dark 1x/2x 실제 화면·한글/Fcitx5·Qt/GTK·네트워크/오디오 4쌍 PASS. 디자인 총괄 승인은 별도다.
- 기존 앱을 재사용한 FeatherPad/LXImage-Qt/qpdfview/LXQt Archiver/Firefox ESR 및 번역 통합, 실제 GUI 창 생성 PASS. 자체 제작 앱으로 표기하지 않는다. 문서 편집/저장·압축 파일 안전성 등 심화 기능 검증은 후속이다.
- Live 유휴 RAM Dark/Light 1x 405.07/404.15MiB, 2x 473.11/468.59MiB. 최종 표준 VGA 설치 RAM BIOS1x 375.79 / UEFI2x 431.73MiB, 설치 사용량 약 2.81~2.83GiB. 조건과 비교는 BENCHMARKS.md, 고정 출처와 요약은 .ci/preview-validation.json 참조.
- [PR #6](https://github.com/SEJIN0523/Kokage-OS/pull/6)에 보존한다. PR 병합·Release 배포 없음. 실제 AMD/Lenovo 전력·배터리·절전 및 Secure Boot는 NOT TESTED.

## 이전 단계 검증 이력

아래는 당시 기준의 이력이다. 개발 중단·실행 횟수 제한·독립 앱 통합 보류는 최신 사용자 지시와 AGENTS.md의 현재 운영 규칙을 따른다.

- 기준 main: Phase 2 병합 8b4a900. 최신 fetch에서 추가 main 변경 없음. AGENTS.md 및 KOKAGE_MASTER_PLAN.md 재확인.
- 개발 환경: PASS — Windows 로컬 소스/Git 관리, GitHub 표준 Ubuntu 24.04 러너의 Debian 13 chroot 빌드 및 QEMU 검증.
- Phase 1: PASS — Debian 13 Stable 기본 커널 기반 최소 amd64 CLI Live ISO, 공식 텍스트 설치 프로그램, CI 및 BIOS/UEFI 설치·부팅 기준선 확보.
- 커널: Debian 공식 linux-image-amd64 6.12.118-1. Backports 기본 비활성화, 공식 보안 업데이트 유지.
- 경량 검사: PASS — 소스 인코딩/이미지 제외, 셸 문법/ShellCheck, Python 컴파일, binary hook 디렉터리 회귀 검사.
- ISO 빌드/체크섬/부트 카탈로그: PASS — 소스 51a081b, [빌드 47579357662](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47579357662). ISO 1,119,682,560 bytes(약 1.043 GiB).
- Live readiness: PASS — 같은 ISO의 BIOS/UEFI TCG 부팅 및 Live 사용자 생성 확인.
- 설치 및 ISO 없는 디스크 부팅: PASS — 검증 코드 2070391, [재검증 47582573310](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47582573310). 새 12 GiB qcow2, BIOS/UEFI 각각 KVM. ext4 루트, tester 계정, 커널 6.12.118+deb13-amd64 확인.
- 검증 ISO의 SHA-256과 현재 OS 레시피가 원본 51a081b와 같은지 확인했다. 원본 실행의 TCG 900초 설치 제한 실패는 재검증 결과와 별도로 이력에 유지한다.
- [PR #1](https://github.com/SEJIN0523/Kokage-OS/pull/1) 최종 검토 후 병합 완료(main 6e9f19f). Release 배포는 수행하지 않음.
- Phase 2 설치 회귀: PASS — CI 설치 언어를 en_US.UTF-8로 복원하고 설치 후 한국어 locale을 설정했다. [기존 ISO 재검증 47600548071](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47600548071) 전체 성공.
- ISO 소스 8d681b6 / 검사 788bac8: BIOS/UEFI Live, 새 12 GiB 디스크 설치, ISO 없는 부팅, LightDM 계정명·비밀번호 로그인, 한국어 LXQt/Fcitx5 실제 입력, 가상 네트워크/오디오 PASS.
- 설치 시간 BIOS/UEFI 141/144초. 설치 후 유휴 RAM 423.04/413.59 MiB, PSS 344.93/343.46 MiB. 자세한 조건은 BENCHMARKS.md 참조.
- CI 계정/자동 설치 설정은 CI 복사본에만 삽입하며 원본 배포 ISO 혼입 검사 PASS. ISO 재빌드·패키지 제거·시간 제한 증가는 수행하지 않았다.
- PR #2 최종 검토 후 병합 완료(main 8b4a900). Phase 2 기준선 .ci/phase2-baseline.json 및 phase2-baseline 태그 보존. Phase 3 VM 측정/UX 개선 및 쌍대 회귀 PASS — 실행 47602702682.
- Secure Boot, 실기기 Wi-Fi/오디오/절전/전력은 NOT TESTED. 일부 파일 관리자 보조 문자열 번역과 실기기 검증은 남아 있다.

- Phase 3 결과: ISO 1.339 GiB/691패키지 유지, 후보 설치 RAM BIOS/UEFI 413.10/416.54 MiB, PSS 340.22/340.21 MiB. 실제 게스트 idle-exit 수집/overrun 0. 패키지·서비스는 안전한 제거 근거가 없어 유지하고 경고/빈 패널 영역만 정리했다. [상세 결과](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682).
- PR #3에서 결과 검토 가능. Phase 4 AMD 노트북 전력·실기기 및 Phase 5 Azure는 미착수, 측정 조건/복구/승인 경계를 문서화했다.


## 2026-12-06 재개 점검: 기능 증거 보존 / 디자인 재설계

- Phase 4A: PASS (읽기 전용 Linux VM 및 fixture). 실제 AMD/Lenovo/배터리는 NOT TESTED, 전력 정책 변경 없음.
- 기존 Azure: 기능 PASS, 디자인 FAIL(총괄 검토). 단순 테마를 제품 완성으로 판단하지 않는다.
- 원본 47611203717은 모든 VM 잡 PASS, 보고서 범위 오류로 전체 FAIL이라는 이력을 유지한다. 수정된 보고서와 cold Light 검사는 47614761040 전체 PASS. 원본 ISO 재빌드·설치 반복 없음.
- Cold Light BIOS/UEFI RAM 437.13/422.37 MiB, PSS 342.88/343.10 MiB, 서비스 14/9. Hot-switch PSS 증가가 최초 로그인에서는 재현되지 않았다. 캐시 원인 확정은 아님; 로그인 전 구성과 전환 직후 측정을 구분한다.
- 기존 2x(1920×1200) Dark/Light RAM 522.14/526.37 MiB: 500 MiB 목표 FAIL. 1x와 다른 화면 조건이며, 같은 2x 기준선 비교 및 개선 필요.
- Phase 5A: 토큰·풍류 추상 로고 후보·여러 색상 아이콘과 비교 시트. Phase 5B: 상단 상태 표시줄/하단 중앙 앱 패널, 기본 위젯·인증·실제 부팅 UI와 화면 검증.
- 기능/디자인 상태를 분리하고 디자인 총괄 승인 전 PR #4 병합 및 Phase 6 진행 보류. 원본 기능 기준선 .ci/azure-functional-results.json, cold Light .ci/azure-cold-light.json 보존.
- VM 화면은 실제 결과로만 제출한다. 미구현·미검증 항목은 별도 표기한다. 상주 서비스 추가 금지, 실기기 전력 최적화는 Alpha 이후 별도.


2026-12-06 후속 사용자 지시: PR6 Preview 기준선을 보존하며 Phase5 마감과 Phase6A Files·6B 기본 앱·6C Control Center를 진행한다. Firefox ESR 확정, PCManFM-Qt/libfm-qt 재사용 우선, 최종 디자인·실기기 승인은 별도이며 main 병합·공개 Release·실기기 파티션 변경은 하지 않는다.

## PR8 제품 개선 검증 중

4b06eff 재사용 조립 [47718743818](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47718743818) PASS. 카드형 Control Center·단일 Files desktop ID·선택적 Lite 메뉴 중계기 절감을 구현했다. 원본 b435 대비 1161패키지 및 커널/initrd/설치기 유지, 실제 root의 native ELF 런타임 검사와 CI 설정/계정 배제 PASS. ISO 1,977,810,944bytes, SHA256 `defaa14f7f1f59ad59322147b763da304c5d14a08f140398fa388590403f12d3`. 실제 UI·Lite 자원 효과·새 이미지 인증 회귀는 아직 NOT TESTED이며 기존 ISO를 그대로 재사용하는 두 설치/두 동일 조건 비교 잡에서 확인한다. main 병합/Release 없음.

## PR8 제품 마감 최종 검증 — 2026-12-07

3abaece/재사용 조립47724018200 및 설치47725023673 전체 PASS. ISO1,977,810,944bytes,1161패키지 manifest 동일, SHA256 `29ebc1fe4e370e445a6989448d63843906383f82c8988976040ef3271d0e69d1`은 로컬에서도 확인했다. 두 경로의 설치·디스크 부팅·실제 로그인·13개 기능 범주(파일/문서/이미지/PDF/압축/터미널/Firefox/계산·캡처/네 모드/설정/미디어/USB/소프트웨어)·서명 APT 설치/실행/제거, stock PAM 오인증 거부/정상 인증·자동 잠금/해제·실제 S3/화면/재인증 PASS. UEFI 종료 PASS. 이전 UEFI 브라우저 수집 경합과 앱 수집 예산 누락은 최종 실행에서 해소됐다. 사용자 설정 복원/후속 변경 보호 및 KWin 현재 GL probe 기록 보존도 PASS.

파일 런처 단일 ID/기존 패널 백업 이전, Files 도구 모음·여백, 아이콘 사이드바와 시스템/배터리/저장장치 카드, 2×2 모드 카드/명확한 설명, CPU/GPU/RAM/배터리/합성 지원 감지·추천을 구현했다. 실제 Light/Dark 1x/2x의 대표 두 조건 및 설치 화면에서 확인했다. 기존 전역 메뉴·사용자 서비스 재정의를 유지하며 Lite는 미사용 메뉴 중계기 한 프로세스만 줄인다. Eco는 효과/움직임 절제이며 하드웨어 전원 정책을 강제로 바꾸지 않는다. 새 상주 서비스/벤치마크 앱/DE는 추가하지 않았다.

기존 LXQt/b435 성공 소스·ISO·태그와 최초 실패 원본을 보존하고 PR8은 PR7 기반 Draft다. PR4→PR6→PR7→PR8과 별도 PR5 디자인 규격을 유지한다. 안정 main46d0b4a 병합/공개 Release/실기기 파티션 변경 없음. 최종 디자인·다기종 실기기·실사용 승인은 별도이며, 부팅 일부 내부 서비스명 노출·Light 잠금 시계 그림자·사이드바 스크롤 끝단의 작은 표시가 디자인 잔여 항목이다. VirtIO S3 및 실기기/Secure Boot 미검증은 유지한다. 원본 화면/성능은 로컬 outputs/plasma-polish-review와 .ci/plasma-polish-validation.json에 고정했다.

## 최초 실사용 Preview 최종 마감 진행

총괄이 PR8 기능 및47725023673 성공을 새 Preview 기준선으로 채택했다. 기준선 태그/ISO/소스와13개 기능·stock PAM/자동 잠금/S3/APT 성공을 보존한다. PR9에서 원본 첨부 이미지를 최우선으로 한 SVG 검토안·창/패널/카드/로그인/잠금/부팅 마감과 실사용 안내를 진행한다. 원본 확대 비교 시트를 먼저 제출했고 개발 후보 SVG도 원본 바이트 그대로 복사한다. 대규모 구조 변경/추가 기능/하드웨어 전력 정책/추가 경량화는 하지 않는다. 최종 디자인·사용자 설치 결정, main 병합/공개 Release는 별도 승인 전 보류다.

## 최신 전환 정책 — LXQt + KWin / Hiyori 참고

최신 사용자 지시는 Debian13 LXQt+KWin+GPU 합성을 개발 기준으로 삼는다. Plasma 단계는 PR9/2e9f91e 및 검증된 PR8 ISO로 보존하며 이번 별도 브랜치에서는 Plasma Workspace를 설치하지 않는다. 검증된 e6fb37c LXQt 세션·잠금과 현재 Files/Control/Profiles/기본 앱·원본 Azure SVG를 결합한다. 기존 PAM/i3lock-color+xss-lock/LightDM을 유지한다. RAM600~800MiB는 권장 목표이며 디자인·안정성을 희생하는 절대 제한이 아니다.

Hiyori는 읽기 전용 참고다. 고정 커밋 db4f726960f0bb6095bb13b74ef757ffd303fd03의 README/현황/이력/장식·아이콘·테마·패널·진단·전원 소스를 확인했다. 명시적 라이선스가 없어 코드/자산을 복사하지 않고 구현 원리만 참고한다. Fedora/Plasma 위젯·전원 쓰기 정책을 가져오지 않는다. Azure 원본/Pretendard/Firefox ESR 및 기존 성공·실패 증거를 보존한다. main/Release/실기기 파티션 변경은 승인 전 보류다.

## 최우선 디자인 운영 지시 — Claude 전담 / 자산 동결

사용자가 디자인을 Claude 전담으로 정하고 최종 로고 개념을 **“해 속의 그늘”**로 확정했다. 로고 SVG·색/글꼴 값·테마는 design/에 추후 제공된다. 해당 값으로 교체하는 **별도 사용자 요청 전까지** 로고·아이콘·색·글꼴 값을 새로 제작하거나 변경하지 않는다. 현재 다른 시안의 임시 자산은 삭제/재해석하지 않고 현 상태로 보존하되 새 위치·제품 화면으로 확대 적용하거나 최종안으로 홍보하지 않는다. 이름만 보고 로고를 임의 제작하지 않는다.

흐림·투명·그림자 효과를 활성화하지 않는다. LXQt+KWin의 새 기본값에서 blur/translucency/popup fade를 끄고 Breeze ShadowSize=0으로 설정한다. 시스템 모드도 이를 다시 켜지 않는다. 기존 PAM·설치·기능·사용자 설정 보호와 Hiyori 읽기 전용 참고는 유지한다. 새 자산이 저장소에 올라와도 자동 적용하지 않고 교체 요청을 기다린다.

## 2026-12-12 · Lumen / Shizuku Preview

별도 평가 브랜치에 Lumen과 Shizuku를 추가했다. 기본 테마와 PCManFM-Qt를 유지한다. Debian 13의 Qt 6 검증을 별도 작업으로 구성했다.

## 2026-12-13 · VM 후속

사용자 보고에서 기존 1.0.11로 롤백했고 미리보기 패키지도 제거했다. 독 폭 수정 후보는 실험 브랜치에만 적용한다. 실제 LXQt + KWin 설치 VM에서 재시험 전까지 배포를 보류한다.
