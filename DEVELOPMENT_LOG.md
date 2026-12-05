# Development log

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
