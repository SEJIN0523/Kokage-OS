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

- 2026-12-06: 기반을 Debian 13 Stable 기본 커널로 확정. Backports는 근거 기반 비교 실험으로 제한. OLED/Lenovo/AMD 전력 최적화 및 동일 기기 비교 기준 추가. Codex Cloud 연결 장애에 대응하여 로컬 소스 개발 + GitHub Actions 빌드 방식을 채택. 아직 실기기 결과 없음.
- 2026-12-06: origin/main 4c07dd7을 병합하고 AGENTS.md 및 마스터 계획을 다시 읽었다. Debian 13 Stable 기본 커널/공식 펌웨어 정책과 전력 실측 지침을 보존했다. 문서 충돌은 양쪽의 정책 및 개발 이력을 모두 유지해 해결했다. 정상 설치/부팅을 우선하며 Backports·디자인·자체 기능은 추가하지 않는다.
