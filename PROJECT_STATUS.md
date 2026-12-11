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
- PR #3에서 결과 검토 가능. Phase 4 AMD 노트북 전력·실기기 및 Phase 5 Azure는 미착수, 측정 조건/복구/승인 경계를 문서화했다.\n\n- 2026-12-12: Intel MacBook low-heat CPU profile added on a feature branch. It detects Apple MacBook DMI identity, disables Turbo Boost, caps Intel P-state max_perf_pct at 55 where exposed, and reapplies at boot/resume. The default profile is scoped to Apple MacBooks; balanced mode is reversible. Physical MacBook behavior, temperatures, fan response, battery impact, and ISO build remain NOT TESTED.
