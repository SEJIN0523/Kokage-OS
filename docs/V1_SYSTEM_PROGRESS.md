# Kokage v1.0 — 시스템 · 통합 진행 기록 (체크포인트)

브랜치 `feat/v1-system` (기반: `feat/gui-v1-final` e95dde2, 그 기반 RC `feat/personal-v1-rc` 87e84e7).
담당: Claude (2026-12-08 사용자 지시 — Codex 대신 GUI 이후 기능 · 통합 · 검증 · ISO까지).
GUI 작업(작업 표시줄 모양 · 크기 · 테마 · 실시간 전환 · 캡처 · 화면 분할)은 `feat/gui-v1-final`에서 계속되며 이 브랜치는 그 파일들을 고치지 않는다.
main 병합 · 공개 배포 · 실제 디스크 변경은 사용자 승인 전 하지 않는다.

다음 세션은 이 문서의 **다음 작업**부터 이어간다.

## 상태

| # | 항목 | 우선 | 상태 | 근거 |
|---|---|---|---|---|
| 6 | 오른쪽 Alt 한/영 | P0 | IMPLEMENTED · 단위 검사 PASS | `etc/skel/.config/fcitx5/config`, `test-v1-system.py` |
| 12 | 온라인 업데이트 (`kokage-update`) | P0 | IMPLEMENTED · 단위 검사 PASS · VM NOT TESTED | 아래 절 |
| 1 | 작업 표시줄 설정 백엔드 (`kokage-taskbar`) | P0 | IMPLEMENTED · 단위 검사 PASS | 첫 패널만 줄 단위 수정, 고정 앱 그대로, lxqt-panel만 재시작 |
| 11 | USB 부팅 메뉴 · 설치 후 부팅 메뉴 | P0 | IMPLEMENTED · 단위 검사 PASS | `0210-kokage-boot-menu.hook.binary`, `etc/grub.d/35_kokage_other_efi`, `60-kokage-multiboot.cfg` |
| 14 | 트리플 부팅 설치 가이드 | P0 | 문서 완료 · 실기기 NOT TESTED | `docs/INSTALL_TRIPLE_BOOT_KO.md` |
| 9 | 충전 보호 (`kokage-battery`) | P1 | IMPLEMENTED · 단위 검사 PASS · GUI 스위치 | Lenovo 보존 모드 · 충전 한도, 부팅 재적용 |
| 10 | Wi-Fi (`kokage-network` 확장 + 설정 목록) | P1 | IMPLEMENTED · 단위 검사 PASS · GUI 목록 | 암호는 표준 입력으로만 |
| 13 | 통합 · 회귀 · ISO | P0 | 진행 중 | 아래 "빌드 기록" |

GUI 세션 담당(참고): 1 작업 표시줄 모양, 2 크기 · 아이콘, 3 테마, 4 실시간 전환, 5 배율(첫 로그인 기본값), 7 캡처, 8 화면 분할.
해상도 · 주사율 변경과 15초 되돌리기는 Codex의 `kokage-display set/revert`가 이미 있다(RC에서 PASS).

## 오른쪽 Alt 한/영

새 사용자 설정(`/etc/skel`)의 Fcitx5:
- 전환 키: `Hangul`(한/영 키), `Alt_R`, `Ctrl+Space`. 두 입력기(영어 · 한글) 사이만 오간다.
- `OverrideXkbOption=True`, `CustomXkbOption=korean:ralt_hangul,korean:rctrl_hanja` — 오른쪽 Alt가 X 키보드에서 한/영 키가 되고, 오른쪽 Ctrl은 한자 키다. Fcitx5가 배치를 다시 적용해도 유지된다.
- 이미 만든 계정(RC로 설치한 계정)에는 적용되지 않는다. v1 새 설치 대상.

## 온라인 업데이트 — `kokage-update`

Hiyori의 이미지 업데이트를 옮기지 않고 Debian · APT 구조 그대로 같은 경험을 만든다.

| 경험 | Kokage 구현 |
|---|---|
| 하루 한 번 자동 확인 | Debian `apt-daily.timer`가 목록만 새로 고침(`20kokage-periodic`, 자동 내려받기 · 설치 없음). 사용자 타이머 `kokage-update-notify.timer`(하루 1번, 끝나면 종료)가 새 업데이트 묶음마다 알림 1번 |
| 업데이트 확인 단추 | `kokage-update check` → Polkit `org.kokage.update.refresh`(활성 사용자 암호 없음) → `apt-get update` |
| 설치 | `kokage-update install` → Polkit `install`(관리자 인증, 잠시 유지) → 검사(중단된 dpkg · 배터리 30% · 저장 공간 · 지워지는 패키지 없음) → 일회성 root 단위 `kokage-update-job`으로 넘기고 바로 돌아옴. 창을 닫아도 계속됨 |
| 진행률 | `APT::Status-Fd`의 내려받기 · 설치 비율을 `/var/lib/kokage-update/state.json`에 기록. GUI가 1.5초마다 읽음 |
| 완료 알림 | 사용자 일회성 단위 `kokage-update-watch`가 작업 끝을 기다렸다가 알림 1번 |
| 다시 시작 필요 | 커널 · libc · systemd · KWin · Xorg · 펌웨어 · `kokage-*` 등이 바뀌면 `reboot_required` |
| 되돌리기 | 설치 직전에 바뀌는 패키지의 **현재 버전 .deb**를 받아 둠(`/var/lib/kokage-update/rollback`). 모두 받았을 때만 되돌리기 제공. `apt-get install --allow-downgrades`로 그 묶음을 다시 설치. 새 커널은 지우지 않음(부팅 메뉴에서 이전 커널 선택 가능). 한 번 되돌리면 다시 제공하지 않음 |
| 설정 파일 | `--force-confdef --force-confold` — 사용자가 바꾼 설정 파일은 유지 |
| 실패 | 내려받기 실패 = 시스템 그대로. 설치 중 실패 = `dpkg --configure -a`로 마무리 후 "다시 설치하면 이어서" 안내. 3시간 넘게 끝나지 않은 작업은 실패로 표시 |

버전 표시: 설치된 버전은 `/usr/share/kokage/release.json`(1.0.0, 채널 "개인 안정"). Kokage 저장소가 켜져 `kokage-release` 패키지가 더 새 버전을 내놓으면 그 버전을, 아니면 "업데이트 N개"를 최신으로 보인다(가짜 버전 번호를 만들지 않음).

**Kokage 자체 저장소(구성 요소 업데이트)** — 사용자 승인 필요(공개 호스팅 + 서명 키). 준비 상태: 업데이트 경로와 GUI는 저장소가 생기면 그대로 동작한다. 할 일: Kokage 파일을 `kokage-desktop` · `kokage-release` 패키지로 묶는 빌드, GitHub Pages 등 APT 저장소, 서명 키(GitHub 비밀값) — 사용자에게 승인 요청 후 진행.

파일: `usr/bin/kokage-update`, `usr/lib/kokage/{kokage_update.py,update_core.py,update-helper}`, `usr/share/polkit-1/actions/org.kokage.update.policy`, `usr/lib/systemd/user/kokage-update-notify.{service,timer}`, `etc/apt/apt.conf.d/20kokage-periodic`, `usr/share/kokage/{release,changelog}.json`, hook `0460-kokage-update.hook.chroot`, 패키지 목록 `v1-system.list.chroot`(pkexec, lxqt-policykit).

검증: `scripts/test-v1-system.py`(가짜 apt-get으로 계획 · 진행률 · 이전 버전 보관 · 설치 순서 · 설정 파일 유지 · 되돌리기 1회 · 실패 기록 · Polkit 고정 인수). 실제 VM 설치 · 실제 Debian 업데이트는 NOT TESTED.

## USB 부팅 메뉴 · 설치 후 부팅 메뉴

- Live USB(BIOS ISOLINUX · UEFI GRUB): "Live system (amd64)" → **Kokage OS - Try without installing**, 안전 그래픽 항목, "Start installer" → **Install Kokage OS**. 10초 대기(이전 3초 — 설치 항목을 고르기 전에 넘어감). GRUB 글꼴이 ASCII만 있어 영어 이름.
- 설치된 GRUB: `GRUB_DISABLE_OS_PROBER=false` + `os-prober`(Windows), `35_kokage_other_efi`가 다른 디스크 ESP의 `EFI/<이름>/shimx64.efi`를 찾아 "Hiyori OS / Fedora (other disk)" 체인로드 항목. 자기 ESP · Microsoft · BOOT · 이상한 이름은 건너뜀. 대기 5초.
- 이름: `/etc/kokage-release` "Kokage OS 1.0 (Debian 13) — LXQt + KWin", ISO 볼륨 `KOKAGE_1_0`.

## 충전 보호 · Wi-Fi

- `kokage-battery`: Lenovo `ideapad_acpi/conservation_mode`(약 80%, 기종에 따라 60%, 단계 선택 불가) 또는 `charge_control_end_threshold`(60/80/90/100). Polkit `org.kokage.battery`(활성 사용자 암호 없음) → `battery-helper`가 값 검사 후 기록, `/etc/kokage/battery.conf`에 저장, 일회성 `kokage-battery-restore.service`가 부팅 때 다시 적용. 지원 안 하면 "지원 안 함"만 보임.
- `kokage-network`: SSID 중복 제거, `saved` 표시, `scan`, `connect SSID --password-stdin`(암호는 0600 임시 파일 → `nmcli --passwd-file`, 명령줄 노출 없음, 끝나면 삭제), `disconnect`, `forget`.
- Control Center: 배터리 · 전원 페이지에 "배터리 보호" 카드, 네트워크 페이지에 Wi-Fi 목록(연결 · 끊기 · 삭제 · 암호 대화상자). 슬롯 추가 방식은 BACKENDS.md 5절.

## 빌드 기록

| 실행 | 커밋 | 내용 | 결과 |
|---|---|---|---|
| [essentials 47878303464](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47878303464) | 9d6f86a | 시스템 계층 빌드 | FAIL — shellcheck SC2018/2019(`35_kokage_other_efi`), 수정 |
| [native 47878902663](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47878902663) | e7c9450 | Control Center 빌드 · 예시 모드 격리(새 슬롯 포함, 실행 0건) | PASS (첫 시도는 Ubuntu 미러 내려받기 멈춤으로 취소 → 재실행) |
| [essentials 47878907557](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47878907557) | e7c9450 | 전체 빌드 + 설치 회귀 | 빌드 PASS(13분). BIOS 다크 1× **전체 PASS**. UEFI 라이트 2×: 설치 · 부팅 · 로그인 · 잠금 · 네트워크 · 소리 PASS, 설정 장면 · 기능 묶음 FAIL |
| [essentials 47885358056](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47885358056) | 같은 ISO 재사용 | UEFI만 다시 | 설정 장면 PASS(앞의 실패는 재현 안 됨). **v1 시스템 점검 `KOKAGE_V1_SYSTEM_PASS`**(실제 설치본: Polkit 3종 · 패키지 · 알림 타이머 · 배터리 재적용 · apt-daily · GRUB 35 항목 · 이름 · `kokage-update`/`kokage-battery` 상태 · 한/영). 기능 묶음 중 파일 작업 FAIL(충돌 대화상자를 Esc로 닫은 뒤 활성 창 없음 → 다음 키 입력이 갈 곳 없음). 나머지 기능 · 서명 APT PASS |
| [essentials 47917359035](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47917359035) | 같은 ISO | UEFI 다시 | **전체 PASS**(설치 · 부팅 · 로그인 · 잠금 · 기능 묶음 · 서명 APT · v1 시스템 점검). 앞의 파일 작업 실패는 재현 안 됨 — 창 포커스 경합으로 기록 |

후보 ISO(e7c9450, GUI v1 final e95dde2 + v1 시스템): SHA-256 `2cc811e898ea028fb0b60a3ee929f1b63280b399ee177eb5c00fc27d2094d083`. 같은 ISO로 BIOS 다크 1×(47878907557)와 UEFI 라이트 2×(47917359035) 설치 회귀 PASS. 아티팩트 보존 1일 — 실기기용으로 쓰려면 다시 빌드한다.
실제 설치본 화면에서 배터리 보호 카드(VM은 "지원 안 함"), Wi-Fi 카드, Kokage 업데이트 페이지(1.0.0 · 변경 내역)가 그려짐을 확인했다.

알려진 흔들림: UEFI 2× 기능 묶음이 3번 중 2번 실패(설정 장면 1번, 파일 충돌 대화상자 뒤 포커스 1번), 같은 ISO로 다시 돌리면 PASS. 원인 조사는 남은 일.

## 최종 설치용 ISO · 온라인 업데이트 (2026-12-08)

| 항목 | 결과 |
|---|---|
| 최종 ISO | 커밋 `eeef330`, [빌드 47933683781](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47933683781) 아티팩트 `kokage-iso-eeef330…`(2026-12-14 22:40 UTC 만료). SHA-256 `ff0dfa5c096eaeed70b6e36aba682f8a2a9a58678e7c248b358f6a310aa6c7ea` |
| 설치 회귀 | [47937430050](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47937430050) 같은 ISO로 BIOS 다크 1× · UEFI 라이트 2× **둘 다 전체 PASS**(설치 · 부팅 · 로그인 · 잠금 · 13개 기능 · 서명 APT · v1 시스템 점검) |
| 저장소 | `https://sejin0523.github.io/Kokage-OS/apt` — `kokage-desktop 1.0.0` 서명 게시, 공개 키 지문 `51DDB186A4C8B8BD640F70CC1D46B2E2E7E5FD1B`. 게시 직후 Debian 13 컨테이너가 실제 주소에서 서명 확인 · 후보 1.0.0 확인(PASS) |
| 버전 간 업데이트 | [47936953595](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47936953595) Debian 13 컨테이너, 실제 APT: 1.0.0 설치 → 변조 목록 거부 → 1.0.1 표시 · 변경 내역 → 설치 → 이전 버전 보관 → 되돌리기 → 같은 버전 재게시 거부 **PASS** |
| UEFI 흔들림 | 원인 2가지(대화상자 뒤 포커스 없음, 합성 타자 순서 뒤바뀜) — 시험 보완 후 PASS. 실기기 확인은 KNOWN_ISSUES |

설치본만 Kokage 저장소를 켠다(설치 마무리 단계 `installer_apt.add_kokage_repo`). 빌드 중과 Live 세션은 쓰지 않는다. 새 버전 내보내기: `docs/RELEASE_KO.md`.

## 검토 수정 ISO (2026-12-08, `fix/v1-review` 64f1f09, kokage-desktop 1.0.1)

| 실행 | 내용 | 결과 |
|---|---|---|
| [47957117601](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47957117601) | 소스 검사(shellcheck 포함) · 전체 빌드(native 포함) · 설치 회귀 | 소스 · 빌드 PASS. **BIOS 다크 1× 전체 PASS**. UEFI 라이트 2×: 설치 · 부팅 · 로그인 · 오인증 거부 · 자동 잠금 · 절전 복귀 · 종료 · 설정 장면 · v1 시스템 점검(설치본 1.0.1) PASS, 파일 시험 1항목 FAIL(충돌 대화상자 Esc 뒤 덮어쓰기됨 — 포커스 흔들림) |
| [47962059617](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47962059617) | 같은 ISO, UEFI만 | 설치 · 부팅 · 인증 · 잠금 · 절전 · 종료 · v1 점검 PASS. 파일 시험이 큰 폴더 단계에서 FAIL → 기능 묶음 시간 초과, 그 뒤 설정 장면도 FAIL |

ISO 아티팩트 `kokage-iso-64f1f09…`(2026-12-15 10:03 KST 만료), SHA-256 `ed717dd0a845b9dac91bc01c4356a7902404f3f66a10844cbb0e4d3c4a369c6e`. 판정: BIOS 전체 PASS, UEFI 2×는 파일 시험만 두 번 연속 다른 지점에서 실패(이전 브랜치에서도 4번 중 3번 같은 계열 흔들림). 파일 관리자 코드는 이번에 바뀌지 않았다. 원인 미확정 — 실기기 Live USB에서 파일 복사 · 이름 바꾸기 · 충돌 대화상자 취소 · 큰 폴더를 손으로 확인한다. 같은 원인 없이 회귀를 더 반복하지 않는다.

저장소 게시: [47965915936](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47965915936) — 1.0.1 → 1.0.2 가상 업데이트 · 되돌리기 검증 후 `kokage-desktop 1.0.1` 서명 게시, 실제 주소에서 Candidate 1.0.1 확인(PASS). 이후 수정은 `feat/v1-system`에서 1.0.2부터 `docs/RELEASE_KO.md` 순서로 내보낸다.

## 다음 작업

0. `fix/v1-review` 검토 수정(DEVELOPMENT_LOG 첫 절)을 반영해 ISO 재빌드 · BIOS/UEFI 설치 회귀 · 실제 Polkit 경로로 업데이트 설치 확인 → 그 ISO로 실기기 설치
1. 실기기 설치(`docs/INSTALL_TRIPLE_BOOT_KO.md`)와 결과 기록 → 그 뒤 main 병합 검토
2. `feat/gui-v1-final`에 새 커밋이 생기면 이 브랜치로 합침(GUI 세션 작업 보존)
3. 최종 후보: 전체 빌드 + BIOS/UEFI 설치 회귀 + 실제 세션 화면(gui-review) → SHA-256 · 문서
4. 사용자 승인 대기: Kokage 자체 APT 저장소(공개 호스팅 · 서명 키), main 병합, 실기기 설치

## 1.0.6 (2026-12-09) — Firefox 잡아 끌기 스크롤

- 사용자 요청: Hiyori OS에 만든 Firefox 확장(가운데 버튼을 누른 채 끌면 페이지를 잡아 움직임)을 Kokage에도. Hiyori 쪽 코드를 그대로 가져온 예외(사용자 지시).
- 원본: `config/includes.chroot/usr/share/kokage/firefox/grab-scroll/` (id `grab-scroll@kokage`). `build-in-debian.sh`가 `/usr/lib/firefox-esr/browser/extensions/grab-scroll@kokage.xpi`로 묶음. `defaults/pref/kokage.js`에 서명 요구 끔(ESR만 가능) · 프로그램 폴더 확장 자동 켜기. kokage-desktop에 실려 온라인 업데이트로 전달.
- 검증: Hiyori(Fedora Firefox 161)에서 같은 방식으로 확장이 켜지는 것 PASS. Kokage(Firefox ESR)는 사용자 지시로 VM 검증 생략 — NOT TESTED. ISO 빌드(scope build)와 게시 전 업데이트 시험(컨테이너)만.
- 처음엔 feat/v1-system에 1.0.3으로 올렸다가 실제 릴리스 선이 feat/firefox-layout(1.0.5 게시)임을 확인하고 되돌림(ff7b57c).

## 1.0.8에 함께 — 예전 Firefox 프로필에도 상단 빈 공간 줄이기 (2026-12-09)

- 실기기 보고: 1.0.5의 세로 탭 · 컴팩트 기본값이 Hiyori(새 프로필)에서는 들었지만 Kokage 노트북(예전부터 쓰던 프로필)에서는 안 보임. 기본값(defaults/pref)은 프로필에 같은 항목의 사용자 값이 있으면 짐.
- `usr/lib/kokage/firefox-layout-once` + `/etc/xdg/autostart/kokage-firefox-layout.desktop`: 로그인 때 한 번, Firefox가 꺼져 있으면 프로필 prefs.js의 해당 항목을 지우고 Kokage 값으로 다시 적음(이후 사용자가 바꾸면 그 선택 유지). Firefox가 켜져 있으면 다음 로그인 때 다시 시도. 표시: `~/.local/state/kokage/firefox-layout-v1`.
- 처음엔 feat/firefox-layout에서 1.0.7로 올렸으나 다른 작업선(fix/top-bar-migration)이 먼저 1.0.7을 게시해 거부됨 → 이 작업선의 1.0.8 준비분에 합침(버전 · 게시는 이 작업선의 1.0.8 릴리스를 따름).
- 검증: 가짜 프로필로 스크립트 단독 시험 PASS. 사용자 지시에 따라 VM 검증 생략 — NOT TESTED.
