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
| 1 | 작업 표시줄 설정 백엔드 (`kokage-taskbar`) | P0 | 다음 | BACKENDS.md 3절 |
| 11 | USB 부팅 메뉴 | P0 | 대기 | |
| 14 | 트리플 부팅 설치 가이드 | P0 | 대기 | |
| 9 | Lenovo 충전 보호 | P1 | 대기 | |
| 10 | Wi-Fi 설정 | P1 | 대기 | 기존 `kokage-network` 읽기 |
| 13 | 통합 · 회귀 · ISO | P0 | 대기 | gui-v1-final 합친 뒤 |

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

## 다음 작업

1. `kokage-taskbar` 백엔드 + 단위 검사
2. USB 부팅 메뉴(Live 메뉴 한국어 · 이름 · 실기기에서 불필요한 직렬 콘솔) 점검
3. 트리플 부팅 설치 가이드(`docs/INSTALL_TRIPLE_BOOT_KO.md`)
4. 충전 보호(`ideapad_acpi` conservation_mode, Polkit) · Wi-Fi 백엔드 보강
5. gui-v1-final 최신과 합친 뒤 전체 ISO 빌드 → 설치 회귀(기존 iso.yml/검증 워크플로 재사용)
