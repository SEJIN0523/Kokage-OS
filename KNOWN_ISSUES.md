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

Phase 3 VM 검증 PASS: [47602702682](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682). 배터리 없는 새 세션의 경고/첫 실행 알림과 빈 패널 영역 정리 확인. 기존 사용자 및 Battery/Lid 경로는 Linux fixture 회귀 검사 PASS, 실제 배터리/덮개 장치는 NOT TESTED. 이전 통합 결과 필드를 GUI/네트워크/오디오와 실기기 상태로 분리했다. CPU idle trace는 실제 수집됐으나 게스트 지표이며 하드웨어 전력·배터리 개선은 미검증이다. Secure Boot/실기기 Wi-Fi·오디오·절전 및 일부 PCManFM 보조 번역은 남아 있다.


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

진단 통신 EIO와 기존 OS 잠금 결함은 별개다. 기존 lock marker/브랜드 픽셀/입력 전송 플래그는 인증 증거로 부족하다. Phase3 잠금은 NOT TESTED이며 동일 조건 비교 전 디자인 인과관계는 미확정이다. XSecureLock upstream archive, stable i3lock과 upstream 수정 차이도 대체 채택 전 확인해야 한다. 전체 보안 무결함/실측 자원 우위를 주장하지 않는다.

## 2026-12-06 BIOS/1x 비교 실행 종료 — 정적 검사 실패

단일 승인 Actions47643297404 attempt1은 ShellCheck SC2016/SC2009로 ISO 다운로드 전 FAIL. 두 VM/설치/잠금/암호 제출0회, 전체 OS 비교 NOT TESTED. 경고 두 구문은 로컬 수정하고 셸 구문/소스 위생만 확인했으며 ShellCheck/Linux 재검증 없음. 실행 승인1/1 소진, 추가 실행/ISO 빌드 금지. light-locker 유지·대체 우위 판단 자료 없음, 기존 구성/디자인/성능 보존, PR4/Phase6 보류. docs/LOCK_PAIR_RESULT.md 참조.
