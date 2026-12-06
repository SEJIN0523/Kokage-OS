# Project status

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

## 2026-12-06 단일 승인 진단 종료 — 실행 중단 유지

총괄 승인으로 기존 ISO를 재사용한 UEFI Light2x 진단 Actions [47638249836](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47638249836) 1회만 수행했다. attempt 1, 2026-12-06 19:43:34 KST 종료 FAIL. 승인 1/1 소진. 추가 실행/재실행/VM/ISO 빌드 금지, PR #4 draft/미병합 및 Phase 6 보류. 전체 ISO 빌드 0회. 원래 개발 브랜치·제품 소스·인증/전력 정책은 유지했다.

설치 189초 및 ext4 Debian 13.8 디스크 부팅 PASS. 초기 greeter guest X 화면 1920x1200, tty7 / seat0 / c1 일치, DPMS On, RandR connected를 복구했다. 그러나 guest EIO로 readiness/완료 marker가 전달되지 않아 호스트가 900초 상한까지 기다렸다. 실제 그래픽 로그인/잠금/인증 NOT TESTED, 잠금 요청 0회, 암호 제출 0회, QMP 이미지 0개, 진단 incomplete. 호스트의 one_lock_request=true 고정 필드는 호출 증거가 아니며 실제 횟수와 구분한다.

이번 실패는 수집기/제어 채널 실패이며 기존 비활성 출력 결함의 재현으로 분류하지 않는다. 장기간 열린 ttyS0 fd로 marker를 쓰는 경로가 유력하나 traceback/getty hangup 추적이 없어 정확한 syscall/트리거는 미확정이다. 보조 UART의 펌웨어 prefix 340 bytes 뒤 정상 gzip EOF/CRC를 확인하여 20개 파일을 로컬 복구했지만 기대 guest SHA marker가 없어 종단간 전송 완료로 처리하지 않았다. QMP 독립 촬영, 전체 Xorg 로그, 실패 전달 경로가 부족했던 진단 구현의 한계를 기록한다.

기존 잠금 결함의 OS/가상화/CI 분류는 여전히 미확정이다. Phase 3은 잠금 왕복 검사가 없어 디자인이 원인이라고 단정하지 않는다. 이전 동일 문제 수정 검증 2회 실패 카운터 유지. 잠금/인증 비활성화나 강제 activate/unlock 우회 없음. 이번 수집기 수정 후 재실행도 하지 않는다. 상세 공개 요약 docs/LOCK_ONCE_RESULT.md 참조. 원본 진단/화면은 로컬 출력물에만 보존한다.

## 2026-12-06 잠금 검증 단순화 검토 — 계획만 제출

분석/계획만 완료. 기존 GUI/QMP 및 메시지별 ttyS0 재개방 방식 재사용, 촬영 독립화, Phase3/후보 BIOS1x 최소 비교와 대체 locker 평가를 docs/LOCK_SIMPLIFIED_PLAN.md에 기록했다. 실행 승인은 없으며 STOP, PR4/Phase6 보류 유지.

## 2026-12-06 BIOS/1x 비교 실행 종료 — 정적 검사 실패

단일 승인 Actions47643297404 attempt1은 ShellCheck SC2016/SC2009로 ISO 다운로드 전 FAIL. 두 VM/설치/잠금/암호 제출0회, 전체 OS 비교 NOT TESTED. 경고 두 구문은 로컬 수정하고 셸 구문/소스 위생만 확인했으며 ShellCheck/Linux 재검증 없음. 실행 승인1/1 소진, 추가 실행/ISO 빌드 금지. light-locker 유지·대체 우위 판단 자료 없음, 기존 구성/디자인/성능 보존, PR4/Phase6 보류. docs/LOCK_PAIR_RESULT.md 참조.
