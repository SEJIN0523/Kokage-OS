# Benchmarks

목표값을 실측으로 기록하지 않는다. 아래는 GitHub 표준 Ubuntu 24.04 러너의 빌드/VM 검증 결과이며 실제 노트북 성능·전력 결과가 아니다.

| 버전/커밋 | 환경 및 조건 | 항목 | 결과 | 검증 상태 | 로그 |
|---|---|---|---|---|---|
| 초기 | 미측정 | 전체 | — | NOT TESTED | — |
| 9acf77f | Debian 13 chroot, kernel 6.12.118-1 | ISO 크기 | 1,119,682,560 bytes | PASS(빌드); Live readiness FAIL | [47576845916](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47576845916) |
| 9acf77f | 같은 빌드 | squashfs / chroot 논리 크기 | 693,993,472 / 1,670,775,635 bytes | PASS(설치 용량 아님) | 같은 실행 |
| 51a081b | Debian 13 chroot, kernel 6.12.118-1, user-setup 1.107 | ISO 크기 | 1,119,682,560 bytes(약 1.043 GiB) | PASS | [47579357662](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47579357662) |
| 51a081b | 같은 빌드 | squashfs / chroot 논리 크기 | 694,190,080 / 1,671,734,999 bytes | PASS(설치 용량 아님) | 같은 실행 |
| 51a081b | QEMU TCG, 2 vCPU, 1536 MiB, 각 1회 | BIOS / UEFI Live 준비 확인 | 72.0 / 60.0 seconds | PASS(기능 확인 시간) | 같은 실행 |
| ISO 51a081b / 검사 2070391 | QEMU KVM, BIOS, 2 vCPU, 2048 MiB, 새 12 GiB qcow2, 1회 | 설치 / ISO 없는 부팅 | 135.0 / 12.0 seconds | PASS | [47582573310](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47582573310) |
| 같은 ISO/검사 | QEMU KVM, UEFI/OVMF, 같은 자원, 1회 | 설치 / ISO 없는 부팅 | 165.0 / 12.0 seconds | PASS | 같은 실행 |
| 같은 ISO/검사 | 설치된 BIOS / UEFI ext4 루트, 부팅 직후 df -B1 | 루트 파일시스템 사용량 | 1,675,440,128 / 1,689,620,480 bytes | PASS(ESP·swap 등 별도 영역 제외) | 같은 실행 |

51a081b ISO SHA-256: `c1b2a87b8711f2d24aea4f32ac61d2c7e058eb53bdfc3f38ce00fce2269cb0f7`.
재검증은 위 해시와 OS 레시피 동일성을 확인한 원본 ISO를 그대로 사용했다.
이전 9acf77f의 SHA-256은 `50a200e3fc3ae3e942e65a558a65910e8371a5f04259b2b3ff8ead95064ea6c3`이며 Live 사용자 누락으로 readiness에 실패했다.

user-setup 및 검사 보완 전후 ISO 바이트 차이는 0, squashfs는 +196,608 bytes, chroot 논리 크기는 +959,364 bytes다.
서로 다른 가속 방식의 시간을 OS 성능 개선으로 해석하지 않는다. VM 시간은 실제 부팅 10초 목표의 합격/불합격 판정에 사용하지 않는다.
chroot 크기는 설치 용량이 아니며, df 사용량 역시 전체 디스크 점유량이나 애플리케이션별 크기 측정이 아니다.
설치 측정은 CI 확인 스크립트/서비스를 포함한 테스트 디스크에서 수행했다.
Phase 1 당시 유휴 측정은 없었으며 아래 Phase 2 작업에서 같은 VM 자원으로 추가 측정했다. 실기기 전력·배터리 및 실제 부팅/앱 성능은 NOT TESTED.

## Phase 2 설치 회귀 해결 및 자원 비교

[검증 47600548071](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47600548071), ISO 소스 8d681b6 / 검사 788bac8. 원본 ISO를 재사용했다.
ISO 1,437,204,480 bytes(1.339 GiB), Phase 1 대비 +317,521,920 bytes. SHA-256 `be62f4bbf7b10ad346f3d7b812559840b54503bfc1d3242adb67c12848114dc2`.
패키지 257→691개(+436/-2), 추가 패키지 Installed-Size 합계 948,211 KiB. 이는 설치 파일시스템 증가량과 다르다.
가장 큰 추가 항목은 libllvm19 126,696 KiB, fonts-noto-cjk 91,217 KiB, kf6-breeze-icon-theme 59,719 KiB, mesa-libgallium 41,615 KiB다.

| 프로필 | RAM used MiB | PSS MiB | Available MiB | CPU % | 시스템/사용자 서비스 | 루트 사용 bytes |
|---|---:|---:|---:|---:|---|---:|
| baseline bios | 257.24 | 30.15 | 1716.35 | 0.033 | 10/0 | 16097280 |
| installed bios | 423.04 | 344.93 | 1550.53 | 0.000 | 14/9 | 2530271232 |
| installed uefi | 413.59 | 343.46 | 1553.96 | 0.000 | 14/9 | 2544619520 |
| live bios | 461.21 | 350.82 | 1512.38 | 0.000 | 14/9 | 24592384 |
| live uefi | 453.22 | 347.53 | 1514.33 | 0.067 | 14/9 | 24592384 |

KVM 2 vCPU/2048 MiB, BIOS 또는 OVMF UEFI,새 12 GiB qcow2, 각 프로필 1회 부팅. 60초 안정화 후 10초씩 3표본 평균.
RAM used=MemTotal-MemAvailable. PSS는 측정 도우미를 제외하며 RAM은 공통 테스트 환경을 포함한다.
baseline/Live BIOS는 AMD EPYC 7763, Live UEFI/설치 BIOS·UEFI는 Intel Xeon 6975P-C다. CPU 모델이 고정되지 않았으므로 CPU 차이를 순수 데스크톱 비용으로 해석하지 않는다. 0.000%는 짧은 표본의 관측값이다.
Live/baseline 루트 사용량은 overlay 사용량이며 설치 용량이 아니다. 설치 루트 df 사용량은 ESP/swap 제외, CI fixture 포함이다.
Phase 1 설치 루트 대비 Phase 2 BIOS +854,831,104 bytes, UEFI +854,999,040 bytes. 설치 크기는 각각 약 2.357/2.370 GiB다.
Phase 1 Live 재측정 대비 Phase 2 Live BIOS RAM +203.97 MiB/PSS +320.67 MiB, 시스템/사용자 서비스 +4/+9. 전력 개선을 뜻하지 않는다.
설치 BIOS/UEFI 141/144초. 설치 후 검사 127.9/123.9초에는 greeter 대기·비밀번호 로그인·입력/네트워크/오디오·유휴 안정화/측정이 포함되므로 부팅 시간으로 쓰지 않는다.
실제 그래픽 로그인 판정은 result-installed-*.json의 graphical_login=PASS 및 화면/마커를 근거로 한다. install-results.json의 기존 통합 interactive_login_network_hardware=NOT TESTED 필드는 세부 GUI 결과를 반영하지 않는 레거시 필드이며 실기기는 여전히 미검증이다.

## Phase 3 동일 러너 비교

PASS — [실행 47602702682](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682), ISO·검증 소스 `2539daf`. 전체 build/paired(bios)/paired(uefi)/report 성공.
Phase 2·3 각각 BIOS/UEFI Live 및 실제 설치·ISO 없는 부팅·비밀번호 로그인·한글 입력·네트워크/가상 오디오 모두 PASS(총 8 프로필).
후보 설치 BIOS/UEFI 141/144초. 경량 하드웨어 분기 테스트와 ShellCheck/Python 검사 PASS.

ISO 1,437,204,480 bytes(1.339 GiB)로 크기 차이 0, SHA-256 `8bde91058377546c9f719ed8281865912c47aa7673529fc764021704406af4d7`.
패키지 691개, 추가/제거/버전 변경 모두 0. CI 계정·preseed·측정 실행 파일 혼입 방지 PASS. ISO는 한 번만 빌드했다.

| 버전/모드 | 펌웨어 | RAM MiB | PSS MiB | CPU % | 게스트 idle-exit/s | 세션 준비 s | QTerminal ms | PCManFM ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| phase2/installed | bios | 420.73 | 344.27 | 0.000 | 33.40 | 13.37 | 62.06 | 57.03 |
| phase2/installed | uefi | 411.85 | 347.40 | 0.033 | 34.23 | 14.17 | 57.64 | 56.18 |
| phase2/live | bios | 443.83 | 353.28 | 0.050 | 32.53 | 14.53 | 56.92 | 54.42 |
| phase2/live | uefi | 454.22 | 350.89 | 0.017 | 31.23 | 13.99 | 57.08 | 51.93 |
| phase3/installed | bios | 413.10 | 340.22 | 0.017 | 33.00 | 12.56 | 55.85 | 52.89 |
| phase3/installed | uefi | 416.54 | 340.21 | 0.050 | 34.43 | 14.35 | 57.53 | 53.87 |
| phase3/live | bios | 447.17 | 349.84 | 0.033 | 30.87 | 14.69 | 64.34 | 52.60 |
| phase3/live | uefi | 451.46 | 348.86 | 0.000 | 30.57 | 14.01 | 61.93 | 54.91 |

두 펌웨어 잡 모두 Intel Xeon 6975P-C 노출. 펌웨어별 동일 러너/동일 CPU 모델을 확인했다.
서비스 수는 모든 프로필에서 시스템/사용자 14/9로 같다. 상주 서비스·앱을 추가하지 않았다.
Idle-exit는 2개 가상 CPU의 합계, 별도 3×10초 평균이며 모든 trace overrun/commit overrun은 0이다. 하드웨어 전력 측정이 아니다.
앱 값은 3회 관측 중앙값, 10ms 간격 EWMH 창 감시의 지표다. 첫 관측과 warm 실행을 포함하고 캐시를 강제 삭제하지 않았다.

설치된 후보 루트 df 사용량 BIOS/UEFI 2,530,267,136 / 2,544,558,080 bytes(ESP/swap 제외, CI fixture 포함).
커널+userspace의 systemd-analyze 값은 BIOS 3.410→3.233초, UEFI 3.269→3.247초. 실제 게스트 세션 준비와 다른 지표다.
호스트 VM 시작부터 greeter 관측은 BIOS 15.01→14.01초, UEFI 12.00→12.01초. 설치 후 전체 CI 172.9초에는 안정화/측정이 포함되어 부팅 시간이 아니다.

설치 PSS는 BIOS -4.04 MiB, UEFI -7.20 MiB로 관측됐다. RAM은 BIOS -7.62 MiB, UEFI +4.68 MiB이며 CPU 차이도 ±0.02%p 수준이다.
Wakeup/부팅/앱 시간은 방향이 섞이고 차이가 작다. 단일 부팅 쌍으로 속도·전력 개선을 확정하지 않는다.
이번에 유지하는 효과는 배터리 없는 새 세션의 불필요한 경고·첫 실행 알림 제거와 빈 패널 drop-target 정리다. 실제 전후 화면에서 확인했고 기능 회귀나 상주 비용 증가는 없었다.
패키지·서비스 제거 후보는 의존성·장치 호환성·잠금/권한/입력/볼륨 기능 비용을 검토했으나 현재 안전하게 제거할 근거가 부족해 유지했다. 효과 없는 공격적 경량화는 적용하지 않았다.

실제 실행 시스템 서비스는 cron, dbus, tty1/serial getty, LightDM, NetworkManager, polkit, journal/logind/udev, UDisks, UPower, user manager, wpa_supplicant다(CI 유닛 제외 14개).
cron은 유지보수, getty는 복구/진단, UPower는 전원 장치, 나머지는 인증/장치/입력/연결/볼륨 경계에 필요하다.
XDG autostart 선언은 CI 항목 제외 12개이며 LXQt 데스크톱/단축키/알림/패널/polkit/전원/runner, im-launch, light-locker, nm-tray, xdg-user-dirs 및 xscreensaver 선언이다.
im-launch 환경 검사와 xdg-user-dirs는 일회성 작업이다. xscreensaver 패키지/프로세스는 없으며 선언 존재를 중복 실행 서비스로 세지 않는다. 실제 잠금은 light-locker를 유지한다.
원본 서비스/자동 시작/의존성 그래프는 Actions 아티팩트, 재사용 가능한 요약 수치는 `.ci/phase3-results.json`에 보존한다.

상세 측정/복구/후속 조건은 [PHASE3_OPTIMIZATION.md](docs/PHASE3_OPTIMIZATION.md) 참조.


## 2026-12-06 재개 점검: 기능 증거 보존 / 디자인 재설계

- Phase 4A: PASS (읽기 전용 Linux VM 및 fixture). 실제 AMD/Lenovo/배터리는 NOT TESTED, 전력 정책 변경 없음.
- 기존 Azure: 기능 PASS, 디자인 FAIL(총괄 검토). 단순 테마를 제품 완성으로 판단하지 않는다.
- 원본 47611203717은 모든 VM 잡 PASS, 보고서 범위 오류로 전체 FAIL이라는 이력을 유지한다. 수정된 보고서와 cold Light 검사는 47614761040 전체 PASS. 원본 ISO 재빌드·설치 반복 없음.
- Cold Light BIOS/UEFI RAM 437.13/422.37 MiB, PSS 342.88/343.10 MiB, 서비스 14/9. Hot-switch PSS 증가가 최초 로그인에서는 재현되지 않았다. 캐시 원인 확정은 아님; 로그인 전 구성과 전환 직후 측정을 구분한다.
- 기존 2x(1920×1200) Dark/Light RAM 522.14/526.37 MiB: 500 MiB 목표 FAIL. 1x와 다른 화면 조건이며, 같은 2x 기준선 비교 및 개선 필요.
- Phase 5A: 토큰·풍류 추상 로고 후보·여러 색상 아이콘과 비교 시트. Phase 5B: 상단 상태 표시줄/하단 중앙 앱 패널, 기본 위젯·인증·실제 부팅 UI와 화면 검증.
- 기능/디자인 상태를 분리하고 디자인 총괄 승인 전 PR #4 병합 및 Phase 6 진행 보류. 원본 기능 기준선 .ci/azure-functional-results.json, cold Light .ci/azure-cold-light.json 보존.
- VM 화면은 실제 결과로만 제출한다. 미구현·미검증 항목은 별도 표기한다. 상주 서비스 추가 금지, 실기기 전력 최적화는 Alpha 이후 별도.

## 2026-12-06 단일 승인 진단 종료 — 실행 중단 유지

총괄 승인으로 기존 ISO를 재사용한 UEFI Light2x 진단 Actions [47638249836](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47638249836) 1회만 수행했다. attempt 1, 2026-12-06 19:43:34 KST 종료 FAIL. 승인 1/1 소진. 추가 실행/재실행/VM/ISO 빌드 금지, PR #4 draft/미병합 및 Phase 6 보류. 전체 ISO 빌드 0회. 원래 개발 브랜치·제품 소스·인증/전력 정책은 유지했다.

설치 189초 및 ext4 Debian 13.8 디스크 부팅 PASS. 초기 greeter guest X 화면 1920x1200, tty7 / seat0 / c1 일치, DPMS On, RandR connected를 복구했다. 그러나 guest EIO로 readiness/완료 marker가 전달되지 않아 호스트가 900초 상한까지 기다렸다. 실제 그래픽 로그인/잠금/인증 NOT TESTED, 잠금 요청 0회, 암호 제출 0회, QMP 이미지 0개, 진단 incomplete. 호스트의 one_lock_request=true 고정 필드는 호출 증거가 아니며 실제 횟수와 구분한다.

이번 실패는 수집기/제어 채널 실패이며 기존 비활성 출력 결함의 재현으로 분류하지 않는다. 장기간 열린 ttyS0 fd로 marker를 쓰는 경로가 유력하나 traceback/getty hangup 추적이 없어 정확한 syscall/트리거는 미확정이다. 보조 UART의 펌웨어 prefix 340 bytes 뒤 정상 gzip EOF/CRC를 확인하여 20개 파일을 로컬 복구했지만 기대 guest SHA marker가 없어 종단간 전송 완료로 처리하지 않았다. QMP 독립 촬영, 전체 Xorg 로그, 실패 전달 경로가 부족했던 진단 구현의 한계를 기록한다.

기존 잠금 결함의 OS/가상화/CI 분류는 여전히 미확정이다. Phase 3은 잠금 왕복 검사가 없어 디자인이 원인이라고 단정하지 않는다. 이전 동일 문제 수정 검증 2회 실패 카운터 유지. 잠금/인증 비활성화나 강제 activate/unlock 우회 없음. 이번 수집기 수정 후 재실행도 하지 않는다. 상세 공개 요약 docs/LOCK_ONCE_RESULT.md 참조. 원본 진단/화면은 로컬 출력물에만 보존한다.

## 2026-12-06 잠금 검증 단순화 검토 — 계획만 제출

이번에는 성능/설치/잠금 측정을 수행하지 않았다. 기존 값 보존. 대체 locker의 Installed Size는 개별 패키지 표기이며 의존성 순증가량/RAM/PSS/wakeup 실측이 아니다. 제안한 Phase3/후보 쌍대 비교도 미승인·미실행이다.

## 2026-12-06 BIOS/1x 비교 실행 종료 — 정적 검사 실패

단일 승인 Actions47643297404 attempt1은 ShellCheck SC2016/SC2009로 ISO 다운로드 전 FAIL. 두 VM/설치/잠금/암호 제출0회, 전체 OS 비교 NOT TESTED. 경고 두 구문은 로컬 수정하고 셸 구문/소스 위생만 확인했으며 ShellCheck/Linux 재검증 없음. 실행 승인1/1 소진, 추가 실행/ISO 빌드 금지. light-locker 유지·대체 우위 판단 자료 없음, 기존 구성/디자인/성능 보존, PR4/Phase6 보류. docs/LOCK_PAIR_RESULT.md 참조.
