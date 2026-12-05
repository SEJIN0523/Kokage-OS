# Project status

- Phase 0: PASS — 개발 규칙 및 마스터 계획 등록.
- 개발 환경: IMPLEMENTED — Windows 소스/Git 관리 + GitHub 표준 Ubuntu 러너 빌드/검증으로 전환.
- 기준 main: 4c07dd7 반영 완료. AGENTS.md/마스터 계획 재확인, Debian 13 Stable 기본 커널과 Backports 기본 비활성화 확정.
- Phase 1: IMPLEMENTED — 최소 Debian 13 amd64 ISO, 공식 텍스트 설치 프로그램, 경량 CI, Debian chroot 빌더, BIOS/UEFI Live 및 설치 후 부팅 검사.
- 경량 검사: PASS — 최초 push/PR 소스·셸 lint. binary hook 회귀 검사는 새 실행 예정.
- 최초 ISO 빌드: FAIL — [실행 47575676395](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47575676395), binary hook의 중복 경로를 수정했으며 재검증 예정.
- 설치/부팅: NOT TESTED — 수정된 Actions 실행으로 검증 예정.
- Phase 2: NOT TESTED — LXQt, 한국어 입력 및 VM 설치 검증은 아직 구현 전.
- 실기기/설치/전력/성능 수치는 아직 없음.
- 다음: 수정된 ISO를 재빌드하고 BIOS/UEFI Live·폐기용 디스크 설치·ISO 없이 부팅을 검증한다.
