# Project status

- 기준 main: 618b561 반영 완료. AGENTS.md 및 KOKAGE_MASTER_PLAN.md 재확인. 2026-12-06 최종 fetch에서 추가 main 변경 없음.
- 개발 환경: PASS — Windows 로컬 소스/Git 관리, GitHub 표준 Ubuntu 24.04 러너의 Debian 13 chroot 빌드 및 QEMU 검증.
- Phase 1: PASS — Debian 13 Stable 기본 커널 기반 최소 amd64 CLI Live ISO, 공식 텍스트 설치 프로그램, CI 및 BIOS/UEFI 설치·부팅 기준선 확보.
- 커널: Debian 공식 linux-image-amd64 6.12.118-1. Backports 기본 비활성화, 공식 보안 업데이트 유지.
- 경량 검사: PASS — 소스 인코딩/이미지 제외, 셸 문법/ShellCheck, Python 컴파일, binary hook 디렉터리 회귀 검사.
- ISO 빌드/체크섬/부트 카탈로그: PASS — 소스 51a081b, [빌드 47579357662](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47579357662). ISO 1,119,682,560 bytes(약 1.043 GiB).
- Live readiness: PASS — 같은 ISO의 BIOS/UEFI TCG 부팅 및 Live 사용자 생성 확인.
- 설치 및 ISO 없는 디스크 부팅: PASS — 검증 코드 2070391, [재검증 47582573310](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47582573310). 새 12 GiB qcow2, BIOS/UEFI 각각 KVM. ext4 루트, tester 계정, 커널 6.12.118+deb13-amd64 확인.
- 검증 ISO의 SHA-256과 현재 OS 레시피가 원본 51a081b와 같은지 확인했다. 원본 실행의 TCG 900초 설치 제한 실패는 재검증 결과와 별도로 이력에 유지한다.
- 결과 및 변경은 [PR #1](https://github.com/SEJIN0523/Kokage-OS/pull/1)에 보존. PR 병합 및 Release 배포는 수행하지 않음.
- Phase 2: NOT TESTED — LXQt 데스크톱/한국어 입력/GUI 로그인 통합 전. CLI 설치 기초 검증은 Phase 1에서 완료.
- 대화형 로그인, 설치 후 네트워크 통신, Secure Boot, 실제 노트북 호환성·절전·전력·유휴 PSS/CPU는 NOT TESTED.
- 다음: LXQt 최소 데스크톱 및 한국어 입력 기준선을 추가하고 패키지·서비스·용량 증가와 설치/부팅 회귀를 비교한다. 테마와 자체 앱은 해당 기준선 이후 진행한다.
