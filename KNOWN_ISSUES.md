# Known issues

| 항목 | 상태 | 재현/영향 | 다음 조치 |
|---|---|---|---|
| binary hook 상대 경로 오류 | PASS | 47575676395에서 FAIL, 47576845916 빌드 및 경량 회귀 검사에서 해결 | 해결됨 |
| Live 사용자 누락 | PASS | 47576845916에서 FAIL, user-setup 추가 후 47579357662의 BIOS/UEFI readiness PASS | 필수 패키지/빌드 검사 유지 |
| TCG 설치 900초 제한 | PASS | 47579357662에서 최종 정리 중 시간 초과. 동일 ISO의 KVM 재검증 47582573310에서 설치와 디스크 부팅 모두 PASS | 기존 KVM 우선, 미지원 시 1800초 TCG 예산. 확대된 TCG 설치 완료 자체는 NOT TESTED |
| CI 사용자/그룹 전환 명령 | PASS | 47582267642에서 sudo 직접 전환 실패. 허용된 root 명령의 runuser 호출로 해결 | sudoers/장치 권한 변경 없이 유지 |
| GUI/한국어 입력/대화형 로그인 | PASS | 47600548071 BIOS/UEFI 설치 후 실제 LightDM 로그인 및 한글 입력 | 실기기 검증은 별도 |
| 설치 후 네트워크/Secure Boot | 부분 PASS | 47600548071 가상 NIC 연결·게이트웨이·DNS PASS. Secure Boot NOT TESTED | Secure Boot/실기기 무선랜 별도 검사 |
| 실기기 지원·절전·전력 | NOT TESTED | 실제 노트북에서 미검증 | 사용자 승인 하에 별도 실기기 검증 |
| Debian 미러 시간에 따른 패키지 변경 | IMPLEMENTED | 같은 커밋이라도 업데이트로 해시가 달라질 수 있음 | manifest/빌더 버전 기록, 출시 시 snapshot 검토 |
| 개발 아티팩트 만료 | IMPLEMENTED | ISO 1일/로그 3일. 재사용 검증 입력은 기존 아티팩트가 필요 | 만료되면 전체 빌드 후 .ci/iso-validation.json 갱신 |
| 수동 workflow_dispatch 초기 등록 | IMPLEMENTED | main 등록 전 CLI 수동 실행 제한 | 초기 기능 브랜치 push로 검증. 병합 후 수동 실행 사용 |

Phase 1 검사 범위 안에서 현재 재현되는 설치/부팅 결함은 없다. 실기기 지원 또는 전체 데스크톱 안정성을 뜻하지 않는다.
기존 클라우드 연결 장애 및 Docker mount 권한 복구는 개발 경로에서 제외한다.
Windows에 WSL2/Docker/VM 또는 유료 서비스를 추가하지 않았다.

Phase 2 설치 회귀: 실행 47589563615의 BIOS/UEFI 시리얼에서 C/English만 제공하는 Select a language 입력 대기를 확인했다. CI의 ko_KR 설치 언어 강제가 원인이며 en_US로 복원한 뒤 한국어 OS 세션을 별도 검증한다. 네트워크/패키지 구성/디스크 용량 단계에 도달하기 전의 회귀다. 제한 시간 확대 및 패키지 제거는 수행하지 않는다.

설치 언어 회귀 해결: PASS — [47600548071](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47600548071) BIOS/UEFI 설치 및 실제 그래픽 로그인/한국어 입력 성공. 일반 ISO는 변경하지 않았다. 별도 진단 패치 확대는 필요하지 않아 적용하지 않았다. 일부 PCManFM 보조 문자열 번역 누락은 남아 있으며 본 설치 회귀 수정에 패키지 변경을 섞지 않았다.

Phase 3 VM 검증 PASS: [47602702682](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682). 배터리 없는 새 세션의 경고/첫 실행 알림과 빈 패널 영역 정리 확인. 기존 사용자 및 Battery/Lid 경로는 Linux fixture 회귀 검사 PASS, 실제 배터리/덮개 장치는 NOT TESTED. 이전 통합 결과 필드를 GUI/네트워크/오디오와 실기기 상태로 분리했다. CPU idle trace는 실제 수집됐으나 게스트 지표이며 하드웨어 전력·배터리 개선은 미검증이다. Secure Boot/실기기 Wi-Fi·오디오·절전 및 일부 PCManFM 보조 번역은 남아 있다.\n\n## Intel MacBook low-heat profile\n- The CPU profile is implemented for Apple Intel MacBooks exposing Intel P-state turbo control. Models using another scaling driver are left unchanged.\n- The 55% CPU performance cap is intentionally aggressive for heat reduction; responsiveness and temperatures have not been measured on physical MacBook hardware.\n- Fan control, GPU power, and browser codec selection are not changed. The current desktop package set does not include a browser, so codec policy awaits browser inclusion and hardware-decoding validation.
