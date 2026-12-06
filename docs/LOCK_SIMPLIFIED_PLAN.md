# 잠금 검증 접근 재검토 — 기존 코드 재사용과 최소 비교 계획

작성·조회 기준: 2026-12-06 KST. **분석과 계획만 수행했다. 새 Actions·VM 실행·ISO 빌드·패키지 설치·검증 코드 개발은 없다.** 기존 디자인, Debian 13 기반, 제품 ISO와 성공/실패 증거를 유지한다. PR #4 병합과 Phase 6은 보류한다.

## 1. 권고 방향

우선 LightDM/light-locker를 유지하고, 성공했던 Phase 3 GUI·시리얼 경로에 작은 관측만 덧붙이는 방식을 권고한다. 실패한 별도 진단기의 클래스·세션 탐색 루프·ctypes X11 캡처·추가 UART·바이너리 tar 전송을 다음 검증의 필수 경로로 재사용하지 않는다. 이 코드는 실패 증거로 보존하되 확대 개발하지 않는다.

수집기의 통신 실패와 OS의 잠금 실패를 분리한다. 이번 EIO는 진단 수집 실패다. 기존 비활성 출력 문제의 원인은 미확정이며, Phase 3의 잠금 기능도 아직 정상 기준선으로 입증되지 않았다.

## 2. 기존 GUI 검증 코드에서 재사용할 부분

| 대상 | 확인한 동작 | 재사용 / 보정 계획 |
|---|---|---|
| Phase 3 `root-check.sh` | `echo/printf ... > /dev/ttyS0`로 메시지마다 장치를 열고 닫음. 잠금 검사 없음 | 짧은 줄 단위 출력 유지. 로컬 로그에도 먼저 기록하고 전송 오류만 분리 |
| `vm_checks.py`의 QMP | 기존 `key`, `chord`, `type_text`, `screenshot`; 시작 화면·GUI 입력·최종 실패 화면 촬영 | 같은 QMP 연결과 함수 유지. 새 QMP 하위 클래스나 병렬 통신 프레임워크 불필요 |
| Phase 3 GUI fixture | 한글 표시/입력과 GUI 세션 검증에 사용됨 | 양쪽 비교에는 동일한 검증된 fixture의 공통 기능 사용. 후보에만 있는 Azure 로고 검사 등을 Phase 3에 요구하지 않음 |
| 기존 일반 사용자 hook | 한글 입력, 테마/배율 및 세션 준비 수행 | 조기 종료로 이 준비 과정을 생략하지 않음. 실제 사용자 SID는 그 세션에서 얻음 |
| 현행 `wait_locked_greeter` | Azure 파랑 픽셀 면적에 의존하고 대기 중 pointer 입력 반복 | 인증 준비 판정에서는 재사용하지 않음. 색은 디자인 검사로 한정 |
| 현행 잠금 marker | 이름으로 고른 첫 세션의 Active no/yes만 판정 | 실제 X11 user SID·Class·Seat·VT를 확인. Active 변화만으로 잠금/인증 PASS 금지 |

Phase 3 source의 `root-check.sh`와 `vm_checks.py`에는 잠금 검사 구문이 없다. [Phase 3 셸 코드](https://github.com/SEJIN0523/Kokage-OS/blob/46d0b4a5389f02f48ef78ebc39162dde0b152142/scripts/ci/root-check.sh), [Phase 3 QMP 코드](https://github.com/SEJIN0523/Kokage-OS/blob/46d0b4a5389f02f48ef78ebc39162dde0b152142/scripts/vm_checks.py).

재사용은 기존 코드의 모든 판정을 신뢰한다는 뜻이 아니다. 현행 `logged_in=True`는 암호를 전송한 뒤 설정되는 플래그이며 인증 완료 증거로 부족하다. 후속 실제 user 세션/GUI 증거가 있어야 한다. 기존 shell도 `set -e` 때문에 marker 전송 오류가 검사 프로세스를 끝낼 수 있으므로, **전송 부분의 오류만** 다루어야 한다. 기능 검사 전체에 `|| true`를 붙이지 않는다.

## 3. 장기간 열린 ttyS0와 준비 신호 실패의 관계

실패한 진단기는 시작 시 `serial=open('/dev/ttyS0', 'w', buffering=1)`을 한 번 수행하고 모든 marker 및 최종 오류 알림에 같은 객체를 사용한다. DISK_BOOT 출력은 성공했고, 약 5.4초에는 greeter X 이미지와 준비 조건이 확보됐지만 이후 준비 marker는 없다. 약 5.5초 오류 snapshot 및 guest summary에는 EIO가 남았다. [진단 소스](https://github.com/SEJIN0523/Kokage-OS/blob/11eeb81ce2c6710349c6ac78bcffd2c00f1a4977/scripts/ci/lock-diag-guest.py).

upstream systemd v257의 serial-getty unit은 `TTYVHangup=yes`이며 Plymouth quit-wait 뒤에 시작하도록 되어 있다. 이 옵션은 이미 그 TTY를 열고 있는 클라이언트를 끊는다. Linux 6.12의 `hung_up_tty_write()`는 EIO를 반환한다. 따라서 **초기에 연 fd → getty 시작 시 hangup → 기존 fd로 다음 marker 출력 실패**는 코드와 증거에 부합하는 유력한 설명이다. 다만 게스트의 실제 serial-getty unit/drop-in, 시작 시각, traceback/syscall 기록이 없으므로 발생 주체까지 확정하지 않는다. [systemd v257 unit](https://raw.githubusercontent.com/systemd/systemd/v257/units/serial-getty%40.service.in), [TTYVHangup 의미](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#TTYVHangup=), [Linux TTY 구현](https://github.com/torvalds/linux/blob/v6.12/drivers/tty/tty_io.c).

승인 후 적용할 최소 변경안은 기존 shell과 같은 **이벤트마다 open/write/close**, 먼저 기존 로컬 로그에 기록, 전송 실패는 별도 오류로 표시하는 것이다. buffering/flush 설정만 바꾸어서는 hangup된 fd를 복구하지 못한다. getty/Plymouth를 끄거나 TTYVHangup을 해제해 증상을 숨기지 않는다. 무한 재전송·별도 채널·새 프로토콜은 만들지 않는다.

## 4. 게스트 신호와 QMP 촬영을 독립시키는 방법

두 가지 일만 기존 호스트 루프에서 관리한다.

- **게스트 경로:** 짧은 기존 marker, 해당 단계의 성공/실패, 필요한 최소 텍스트 상태. message마다 시리얼을 재개방한다.
- **호스트 경로:** QMP 연결 직후부터 호스트 monotonic 시각에 따라 원본 화면을 촬영한다. 게스트 marker 수신을 촬영 시작 조건으로 삼지 않는다. 부팅은 기존 촬영을 재사용하고, 잠금 명령을 보낸 호스트 시각을 기준으로 전/후 몇 장만 추가한다.

하나의 기존 QMP 클라이언트를 유지한다. 새 스레드·병렬 QMP 연결·subclass를 추가하지 않는다. 기존 중첩 대기 구간에서도 주기 촬영이 빠지지 않도록 같은 작은 촬영 호출을 사용하며, 실제 시각을 기록한다. QMP 응답의 기존 제한 시간을 유지하고 예외는 촬영 결과에 저장한다. 게스트가 신호를 못 보내도 QMP 자료는 남고, 촬영 한 장의 오류가 부팅/로그인 결과를 지우지 않는다.

관측은 잠금 직전과 직후의 실제 user/greeter SID, Class, Seat, VTNr, Active/LockedHint, `tty0/active`, seat ActiveSession, LightDM/Xorg PID 및 DISPLAY, LightDM 로그와 **실제 `/var/log/Xorg.0.log`, 추가 X 서버 로그**, CI service journal에 한정한다. 이미 있는 xrandr를 활용하고 DPMS 읽기는 사용 가능한 표준 명령이 있을 때만 한다. 명령 부재/권한 오류는 NOT AVAILABLE로 기록하며 새 ctypes 수집기를 작성하지 않는다. 원시 환경·cookie·비밀번호는 기록하지 않는다.

필수 잠금 결과와 선택 관측 오류를 분리한다.

| 상황 | 처리 |
|---|---|
| 부가 로그/DPMS 읽기 실패 | 수집 오류를 남기고 이미 정상인 기능 검사는 계속 |
| 시리얼 marker 실패 | QMP 촬영 계속, 앞 단계 결과 보존. 필요한 준비 상태를 입증하지 못하면 해당 잠금/인증 단계 BLOCKED |
| QMP 촬영 실패 | 별도 수집 오류. 키 입력 연결도 불확실하면 암호 전송 중단 |
| 잠금 명령/인증 자체 실패 | 기능 FAIL. optional 수집 오류로 바꾸어 숨기지 않음 |
| 준비 상태 불명/검정·비활성 화면 | 암호를 맹목적으로 보내지 않고 NOT TESTED/BLOCKED |

단순화한 1차 자료에는 독립적인 게스트 framebuffer가 없다. 그러므로 guest/QMP 렌더링 불일치의 최종 원인 분류는 여전히 제한된다. VT/seat 및 QMP만으로 가상 GPU 결함 확정을 하지 않는다. 구분에 추가 자료가 꼭 필요한 경우에만 총괄 검토에 올린다.

## 5. Phase 3와 현재 후보의 최소 비교 방법 — 미승인·미실행

**이 절은 후속 승인 대상 제안이며 실행 허가가 아니다.** BIOS 1x에서 현재 제품의 실패 이력이 있으므로, HiDPI·테마 전환을 추가하지 않는 BIOS/1280×800/1x 한 조건을 우선 제안한다. Phase 3와 현재 제품을 같은 Ubuntu runner job에서 순차 관측해 호스트 차이를 줄인다. 각각 한 잠금 왕복만 수행하고 반복/확장 matrix는 만들지 않는다. 두 제품을 비교해 차이가 나더라도 디자인 인과관계가 입증되는 것은 아니다.

| 고정 항목 | 제안 |
|---|---|
| VM | 같은 호스트/QEMU/KVM, BIOS, virtio-vga, 2 vCPU, 2048 MiB, 1280×800, 1x |
| Phase 3 ISO | source `2539daf55f03d54a32faa5575fe8afa1c86edccc`, run 47602702682, SHA `8bde91058377546c9f719ed8281865912c47aa7673529fc764021704406af4d7` |
| 현재 ISO | source `1ebd33d595435d9fab87ee3fd63681b9f5cf12bd`, run 47630441876, SHA `db100d39735f78662413a25145b217d9679ff2762f9dd4ffc97044c737143391` |
| 인증 | 동일 CI 전용 유암호 계정과 실제 PAM 인증. CI 복사본에만 적용 |
| 제품 상태 | 각 제품의 원래 테마/정책 유지. Phase 3에 Azure 덮어쓰기 금지 |
| 실행 | 기존 설치 디스크/스냅샷이 있으면 재사용. 없으면 승인 범위에 두 ISO의 최소 설치가 필요하다는 점을 명시. Live 자동 로그인 결과로 설치 후 잠금 결과를 대체하지 않음 |

조회 당시 두 ISO artifact는 만료 전이었다. Phase 3 ISO는 **12월 7일 12:30:17 KST**, 현재 ISO는 **12월 7일 18:01:41 KST** 만료 예정이었다. 메타데이터만 조회했고 이번에 대용량 ISO를 다운로드하지 않았다. 향후 만료됐으면 자동 재빌드하지 않고 비교 BLOCKED로 보고한다. 기존 ISO checksum 검증 전에는 동일 제품이라고 가정하지 않는다. [Phase 3 실행](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682), [현재 ISO 실행](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47630441876).

최소 절차:

1. 기존 방식으로 디스크 부팅/실제 로그인/공통 GUI 입력 성공을 확인하고 이 결과를 먼저 확정한다. 비교에는 동일한 기존 Phase 3 GUI fixture의 공통 검사를 사용하며, 제품별 디자인 자산 존재 여부는 잠금 판정에 넣지 않는다.
2. 실제 사용자 세션에서 동일한 `light-locker-command -l`을 한 번 요청한다. 복잡한 Runner 검색 선택이나 새 root 진단 프로그램 대신 기존 사용자 hook의 정상 세션 환경을 활용한다. 명령 경로 변경은 양쪽에 동일하게 적용하고, 과거 Runner 경로의 해결 증거와 구분한다.
3. 원본 QMP 화면과 최소 상태를 남긴다. greeter Class/Seat/VT/Display 및 화면 상태가 맞을 때만 잠긴 계정에 인증한다. 브랜드색·로고 면적 기준은 사용하지 않는다. 메타데이터나 비검정 이미지 하나만으로 보안 성공을 선언하지 않는다. 최종 화면 판독은 제출한 원본을 총괄이 검토한다.
4. 인증 화면이 입증되면 틀린 암호 1회가 거부돼 원래 세션을 계속 막는지 확인하고, 올바른 암호 1회 후 원래 SID/데스크톱으로 돌아오는지 확인한다. 재시도 루프와 강제 activate/unlock은 없다. 부정 암호 시험의 신뢰 가능한 증거가 없으면 보안 합격은 NOT TESTED로 남긴다.
5. `disk_boot`, `graphical_login`, `lock_request`, `lock_presentation`, `wrong_password_rejection`, `unlock_authentication`, `collection`을 따로 보고하고 종료한다. 처음 제품에서 수집기가 다시 깨지면 다음 제품 실행 전에 중단해 무의미한 비교를 막는다. 실제 OS 잠금 실패는 원본을 보존하며 다른 프로필로 확장하지 않는다.

| 관측 결과 | 해석 가능한 범위 |
|---|---|
| Phase 3 성공 / 후보 실패 | 같은 조건의 제품 차이는 관측. 디자인·Plymouth·CI 중 원인은 추가 검토 필요 |
| 둘 다 실패 | Phase 3에도 존재하거나 공통 검증/가상화 경로일 가능성. 디자인 회귀 단정 불가 |
| 둘 다 성공 | 해당 조건에서 미재현. 기존 BIOS/Light2x 실패 해결 선언 불가 |
| 수집 실패 / 조건 불일치 | 비교 불성립. 기능 PASS/FAIL로 추정하지 않음 |

성능 전체 측정, Light/Dark×1x/2x, BIOS/UEFI 전체 설치 회귀는 이 최소 비교에 묶지 않는다. 기존 성공 수치는 보존한다. 수집기 정상화/원인 판별 뒤 별도 승인 없이 추가 가설을 실행하지 않는다.

## 6. LightDM·light-locker의 알려진 문제와 유지보수 상태

**LightDM:** 조사 시 upstream 최신 release는 1.33.1이며 1.33.0의 사용자 전환 회귀를 수정했다고 명시한다. Debian trixie는 보안 업데이트된 1.32.0-6+deb13u1을 제공하며 현재/Phase 3 manifest도 이 버전이다. 따라서 프로젝트 전체를 미유지보수로 분류하거나 최신 upstream으로 무조건 교체할 근거가 없다. [upstream release](https://github.com/ubuntu/lightdm/releases/tag/1.33.1), [Debian stable 패키지](https://packages.debian.org/trixie/lightdm), [Debian 보안 추적](https://security-tracker.debian.org/tracker/source-package/lightdm).

**light-locker:** 공식 GitHub API에서 master 마지막 commit은 2019-09-05 `7587b539...`, 저장소 archived=false, 저장소 pushed_at은 2022-11-12였다. pushed_at을 최신 코드 수정일로 읽으면 안 된다. Debian stable에는 1.8.0-3+b1이 제공되고 Debian Xfce 팀이 패키징한다. upstream 개발 정체는 유지보수 위험이지만, 패키지 제공 사실과 전체 보안 지원 보장은 구분한다. [마지막 master commit](https://github.com/the-cavalry/light-locker/commit/7587b53954a4d1c41a76d178d5e11ebb59eba922), [Debian 패키지](https://packages.debian.org/trixie/light-locker).

| 알려진 기록 | 관련성 / 한계 |
|---|---|
| light-locker #146: systemd243 이후 두 번째 잠금에서 greeter 전환 실패, 이후 upstream 수정으로 닫힘 | VT/logind 통합의 과거 문제. 현재 systemd257에서 같은 원인이라는 근거 없음. [공식 이슈](https://github.com/the-cavalry/light-locker/issues/146) |
| LightDM #462 / Debian #1146329: 1.33.0에서 CanMultiSession 처리로 전환/잠금 실패, 1.33.1에서 수정 | 현재 1.32.0과 버전이 다름. 기존 로그에는 새 greeter 생성도 있으므로 동일 버그로 단정하거나 해당 패치부터 적용하지 않음. [공식 이슈](https://github.com/ubuntu/lightdm/issues/462), [Debian 버그](https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=1146329) |
| light-locker #156: LightDM과 함께 사용할 때 VT 전환 뒤 세션/Xorg 잔류 보고, 조회 시 open | 통합 경로의 검토 대상. 독립 보고이며 Kokage 결함 증명은 아님. [공식 이슈](https://github.com/the-cavalry/light-locker/issues/156) |

관련 이슈에서 소개된 locker kill/강제 unlock 방법은 이 계획에 사용하지 않는다. X11 잠금, DPMS 꺼짐, 세션 inactive, 실제 PAM 인증은 서로 다른 상태다. 이번 초기 DPMS On 기록으로 과거 잠금 뒤 상태를 추정하지 않는다.

## 7. 대체 잠금 프로그램 비교 — 설치·교체하지 않음

아래 크기는 Debian trixie amd64 페이지의 **개별 패키지 Installed Size 표기**다. 공유/추가 의존성을 합산한 설치 증가량이나 RAM/PSS 측정값이 아니다.

| 선택지 | 인증·통합 / 상주 구조 | 단독 설치 크기 표기 | 평가 |
|---|---|---|---|
| 현재 light-locker + LightDM | logind/LightDM greeter로 전환, 세션 locker 상주 | light-locker 698 kB | 로그인/잠금 디자인 재사용. 우선 유지하고 기준선부터 확인 |
| i3lock + xss-lock | PAM 사용 X11 locker + idle/suspend 이벤트 연결. xss-lock 상주, i3lock은 잠금 중 실행 | 78 + 60 kB | **교체 필요 시 우선 검토 후보.** LightDM greeter 전환 의존을 줄임. 한글/HiDPI·실제 idle/sleep 연동 검증은 필수 |
| xfce4-screensaver | PAM/GTK 기반 자체 잠금, 세션 screensaver 상주, Xfconf·Xfce 의존 | 1,411 kB | GTK·번역·사용자 UI 장점. LXQt에서 의존성과 중복 idle 관리 비용이 있어 차순위 |
| XSecureLock + xss-lock | 보안 분리 구조, 잠금 중 auth/helper | 279 + 60 kB | upstream이 2026-04-18 archive, Debian QA Group 패키지. 신규 기본 채택의 우선순위에서 제외 |

패키지·인증·의존성 출처: [i3lock](https://packages.debian.org/trixie/i3lock), [xss-lock](https://packages.debian.org/trixie/xss-lock), [xfce4-screensaver](https://packages.debian.org/trixie/xfce4-screensaver), [XSecureLock 패키지](https://packages.debian.org/trixie/xsecurelock), [archive 상태](https://github.com/google/xsecurelock).

i3lock upstream은 `xss-lock --transfer-sleep-lock -- i3lock --nofork` 사용을 권장한다. xss-lock은 locker 자체가 아니며, suspend 이전 잠금 완료의 inhibitor 전달과 idle 이벤트를 연결한다. `--no-install-recommends` 정책 때문에 필요한 xss-lock을 단순 recommends로 빠뜨려서는 안 된다. 동시에 기존 locker가 실행되지 않게 통합하고, LXQt 메뉴·단축키·idle·절전이 한 잠금 경로를 사용하도록 검토해야 한다. 앱의 화면 보호 억제 호환성과 xssproxy 등 추가 연결 프로그램 필요 여부도 비용에 포함한다. 기존 전력/DPMS 정책은 유지한다. [i3lock 공식 안내](https://github.com/i3/i3lock), [xss-lock 매뉴얼](https://manpages.debian.org/trixie/xss-lock/xss-lock.1.en.html).

유지보수 비교에서도 Debian stable 버전과 upstream을 구분한다. trixie i3lock은 2.15-2이며 upstream 2.16(2025-10-31)은 XKB 설정 변경 시 crash 수정 등을 포함한다. stable에 그 수정이 반영됐다고 추정하지 않으며 키보드 배치 변경 검증이 필요하다. xfce4-screensaver는 upstream 4.20.2(2026-03-02) 릴리스 활동이 있으나 trixie 패키지는 4.18.4-1이다. 최신 upstream의 기능/수정이 stable에 있다고 간주하지 않는다. [i3lock changelog](https://github.com/i3/i3lock/blob/main/CHANGELOG), [Xfce 릴리스 공지](https://mail.xfce.org/pipermail/xfce-announce/2026-March/001654.html).

실제 채택 조건은 부정 암호 거부/올바른 암호 인증, 무인증 원 세션 복귀 방지, 잠금 실패 처리, idle·suspend/resume, 한국어·배율·다중 화면, 앱 inhibition, 기존 인증 정책 유지 및 PSS/CPU/wakeup 비교다. 이번에는 이를 실행하지 않아 어떤 후보도 보안/성능 합격으로 표시하지 않는다. 일부 보안 tracker 개별 페이지를 열지 못했으므로 전체 미해결 보안 이슈가 없다는 결론도 내리지 않는다. 새 자체 잠금 UI나 인증 코드는 만들지 않는다.

## 8. 이번 산출물과 중단 상태

이번 변경은 이 계획서와 개발 기록뿐이다. 진단/제품/워크플로 소스를 수정하지 않았고, 설치·빌드·Actions·가설 재실행은 수행하지 않았다. 기존 디자인 갤러리, 실제 화면, 성능값, 실패 진단 원본 및 안정 main을 보존한다. 기존 잠금 문제 수정 검증의 연속 실패 2회 이력과 단일 진단 1/1 소진 상태도 유지한다.

다음 총괄 검토에서 정할 사항은 **단순화 계획의 수용 여부와 Phase 3/후보 비교의 별도 실행 범위**다. 이 계획 제출만으로 실행을 재개하지 않는다. PR #4 병합 및 Phase 6은 계속 보류한다.
