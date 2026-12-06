# Known issues

| 항목 | 상태 | 재현/영향 | 다음 조치 |
|---|---|---|---|
| binary hook 상대 경로 오류 | PASS | 47575676395에서 FAIL, 47576845916 빌드 및 경량 회귀 검사에서 해결 | 해결됨 |
| Live 사용자 누락 | PASS | 47576845916에서 FAIL, user-setup 추가 후 47579357662의 BIOS/UEFI readiness PASS | 필수 패키지/빌드 검사 유지 |
| TCG 설치 900초 제한 | PASS | 47579357662에서 최종 정리 중 시간 초과. 동일 ISO의 KVM 재검증 47582573310에서 설치와 디스크 부팅 모두 PASS | 기존 KVM 우선, 미지원 시 1800초 TCG 예산. 확대된 TCG 설치 완료 자체는 NOT TESTED |
| CI 사용자/그룹 전환 명령 | PASS | 47582267642에서 sudo 직접 전환 실패. 허용된 root 명령의 runuser 호출로 해결 | sudoers/장치 권한 변경 없이 유지 |
| GUI/한국어 입력/대화형 로그인 | NOT TESTED | Phase 1은 CLI 및 계정 생성/권한 확인 범위 | Phase 2 데스크톱/입력/로그인 검증 |
| 설치 후 네트워크/Secure Boot | NOT TESTED | 설치 중 미러 접근과 별개로 운영 네트워크 검사는 없음. OVMF Secure Boot 검증도 없음 | 독립 검사 추가 |
| 실기기 지원·절전·전력 | NOT TESTED | 실제 노트북에서 미검증 | 사용자 승인 하에 별도 실기기 검증 |
| Debian 미러 시간에 따른 패키지 변경 | IMPLEMENTED | 같은 커밋이라도 업데이트로 해시가 달라질 수 있음 | manifest/빌더 버전 기록, 출시 시 snapshot 검토 |
| 개발 아티팩트 만료 | IMPLEMENTED | ISO 1일/로그 3일. 재사용 검증 입력은 기존 아티팩트가 필요 | 만료되면 전체 빌드 후 .ci/iso-validation.json 갱신 |
| 수동 workflow_dispatch 초기 등록 | IMPLEMENTED | main 등록 전 CLI 수동 실행 제한 | 초기 기능 브랜치 push로 검증. 병합 후 수동 실행 사용 |

Phase 1 검사 범위 안에서 현재 재현되는 설치/부팅 결함은 없다. 실기기 지원 또는 전체 데스크톱 안정성을 뜻하지 않는다.
기존 클라우드 연결 장애 및 Docker mount 권한 복구는 개발 경로에서 제외한다.
Windows에 WSL2/Docker/VM 또는 유료 서비스를 추가하지 않았다.
