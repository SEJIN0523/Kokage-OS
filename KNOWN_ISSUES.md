# Known issues

| 항목 | 상태 | 재현/영향 | 다음 조치 |
|---|---|---|---|
| binary hook 상대 경로 오류 | PASS | 47575676395에서 FAIL, 47576845916 전체 빌드 및 경량 회귀 검사에서 해결 확인 | 해결됨 |
| Live 사용자 누락 | PASS | 47576845916에서 FAIL, user-setup 추가 후 47579357662의 BIOS/UEFI readiness PASS | 해결됨 |
| TCG 설치 시간 제한 | IMPLEMENTED | 47579357662에서 900초 제한. UEFI는 GRUB 및 late_command 후 최종 정리 중 종료 | 동일 ISO를 1800초 예산 및 가능한 기존 KVM으로 재검증 |
| 공식 설치 프로그램/펌웨어 부팅 | NOT TESTED | 새 설치 포함 ISO 및 BIOS/UEFI 설치 CI 구현 | Actions에서 실제 빌드·설치·디스크 부팅 확인 |
| GUI/한국어 입력 없음 | NOT TESTED | Phase 1은 CLI Live 기준선 | 설치/부팅 기준선 확보 후 Phase 2 |
| 실기기 지원·절전·전력 | NOT TESTED | 실제 노트북에서 아직 미검증 | 사용자 승인 하에 별도 실기기 검증 |
| Debian 미러 시간에 따른 패키지 변경 | IMPLEMENTED | 같은 커밋이라도 업데이트로 해시가 달라질 수 있음 | manifest/빌더 버전 기록, 출시 시 snapshot 검토 |
| 수동 workflow_dispatch 초기 등록 | IMPLEMENTED | main에 워크플로가 없으면 CLI 수동 실행 제한 | 초기 기능 브랜치의 빌드 파일 push 트리거로 검증 |

기존 클라우드 연결 장애 및 Docker mount 권한 복구는 개발 경로에서 제외한다.
Windows에 WSL2/Docker/VM 또는 유료 서비스를 추가하지 않는다.
