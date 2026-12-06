# BIOS/1x 단일 비교 실행 결과 — 정적 검사 실패 후 중단

**승인된 Actions 1회는 소진됐으며 재실행하지 않았다. 실제 Phase 3/후보 비교는 시작되지 않았다.**

[Actions 47643297404](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47643297404), attempt 1, 실행 소스 `b2c43939d7634a3d10564e9635cbb19de185e08d`. 단일 표준 Ubuntu24.04 job이 2026-12-06 20:20:39–20:20:49 KST에 수행됐다. 정적 검사 단계에서 실패해 ISO 다운로드·설치·VM 부팅 단계가 모두 skipped됐다. VM 실행 0회, ISO 빌드 0회, 추가 Actions/재실행 0회다.

## 1. 실패 원인

`scripts/check-source.sh`의 ShellCheck가 다음 두 경고를 오류 종료로 처리했다.

| 위치 | 검사 결과 | 의미 |
|---|---|---|
| root-check.sh:8 | SC2016 | `sh -c`에 전달한 작은따옴표 안의 `$1`을 검사기가 지적. 실제 의도는 자식 셸에서의 확장이었지만 정적 검사 정책을 통과하지 못함 |
| root-check.sh:22 | SC2009 | `ps ... | grep ...` 대신 프로세스 선택 기능 사용 권고 |

둘 다 ShellCheck의 info 수준 지적이며, CI는 이를 포함한 비영(非零) 종료 코드를 거부한다. 셸 구문 오류나 OS 잠금 결함을 재현한 결과가 아니다. 로컬에서는 Python/셸 구문·소스 위생과 중단 계약만 확인했으며 동일 ShellCheck 검사는 실행하지 못했다. 이 차이를 사전에 해소하지 못한 CI 작성·검증 준비의 문제다. 이전 진단의 ttyS0 EIO가 다시 발생한 것으로 분류하지 않는다.

## 2. 결과 분리

| 검증 항목 | Phase 3 | 현재 후보 |
|---|---|---|
| 기존 ISO artifact 만료 여부 조회 | 유효 확인 | 유효 확인 |
| 이번 실행의 ISO 다운로드 / SHA 검증 | NOT TESTED | NOT TESTED |
| BIOS 디스크 설치 | NOT TESTED | NOT TESTED |
| 디스크 부팅 | NOT TESTED | NOT TESTED |
| 실제 그래픽 로그인 / 공통 GUI 입력 | NOT TESTED | NOT TESTED |
| 정상 잠금 / 인증 화면 표시 | NOT TESTED | NOT TESTED |
| 잘못된 암호 거부 | NOT TESTED | NOT TESTED |
| 올바른 암호 인증 | NOT TESTED | NOT TESTED |
| 원래 세션 복귀 | NOT TESTED | NOT TESTED |
| 게스트 상태·QMP 화면 수집 | NOT TESTED | NOT TESTED |

실제 잠금 요청·잘못된 암호 제출·올바른 암호 제출은 두 환경 모두 0회다. 첫 환경의 런타임 수집 실패 시 두 번째 환경을 중단하는 동작도 이번 Actions에서는 실행되지 않았다. 그 제어 흐름은 로컬 mock 계약 검사만 PASS다. 성공한 실제 비교로 대체하지 않는다.

전체 workflow 결과는 **FAIL**이다. 소스 인코딩·아티팩트 제외·Action 고정 검사 로그는 PASS지만 ShellCheck에서 종료됐다. workflow의 후속 제품 diff guard도 실행되지 않았으며, 해당 불변 조건은 로컬 Git diff로 확인했다.

## 3. 수행한 구현과 종료 후 수정

비교 구현은 별도 `fix/lock-pair-20261206` 브랜치에 보존했다. 기존 QMP 키 입력·촬영 함수 및 Phase 3 compiled GUI fixture를 재사용하고, 다음 항목을 CI 코드에 구현했다. 모두 **IMPLEMENTED / 실제 Linux 런타임 검증 전** 상태다.

- 메시지마다 ttyS0 재개방. 기존 serial-getty 시작 뒤 CI unit 실행.
- 게스트 marker와 독립된 QMP 촬영. 새 QMP 클래스·추가 UART·ctypes 캡처·tar 전송 없음.
- 같은 러너에서 Phase 3/후보의 BIOS1x 순차 비교. 첫 수집 실패 시 두 번째 호출 중단.
- 사용자 세션에서 잠금 요청 1회. 잘못된 암호의 tester PAM 거부 및 원 세션 inactive, 올바른 암호 인증 성공 및 원 SID 복귀를 따로 판정.
- 부팅·로그인·잠금·인증·증거 수집 결과 분리. 실제 판정 전까지 성공을 가정하지 않음.

실패 로그 확인 후, 경고를 유발한 두 구문만 로컬에서 수정했다.

1. 메시지를 stdin으로 전달하고 `timeout 3 sh -c 'cat > /dev/ttyS0'`로 쓰도록 변경했다. 메시지를 셸 코드에 삽입하지 않으며 매번 장치를 연다.
2. `ps -C Xorg,lightdm,light-locker,lxqt-session -o pid,uid,tty,comm`으로 프로세스를 직접 선택했다.

수정 후 기존 Git Bash의 셸 구문 검사, Python 소스 위생 검사, `git diff --check`는 통과했다. **ShellCheck 재검사 및 Linux/VM 검증은 수행하지 않았다.** 경고 전체 비활성화나 워크플로 판정 완화는 하지 않았다. 승인 한도를 지켜 수정본도 재실행하지 않았다.

## 4. light-locker 유지 / 대체 판단

새 비교 데이터가 없으므로 기존 light-locker의 정상 동작이나 i3lock+xss-lock의 우위를 판정할 근거가 없다. **현재 잠금 구성을 보존하고 교체를 적용하지 않는다.** 기존 OS 잠금 문제의 원인은 여전히 미확정이다. Phase 3에도 잠금 왕복 정상 기준선이 생기지 않았으며 디자인 변경이 원인이라는 결론도 없다.

i3lock+xss-lock은 이전 조사에서 정리한 대체 검토 후보로만 남긴다. 이번 실행으로 유지·교체의 실사용 안정성/보안/자원 비용을 승인하지 않는다. 잠금·암호 인증 비활성화, 강제 activate/unlock, 무암호 우회는 수행하지 않았다.

## 5. 원본 증거와 기존 성과 보존

실행에는 업로드할 VM 파일이 없어 GitHub artifact가 생성되지 않았다. 원본 증거는 Actions 전체 로그와 run/job JSON이다. 이를 변경 없이 로컬 산출물과 ZIP으로 보존했다. 새 VM 스크린샷은 존재하지 않으며 기존 화면을 이번 결과로 재사용해 제시하지 않는다.

- `lock-pair-actions.log`: GitHub CLI로 받은 전체 실행 로그
- `lock-pair-run.json`, `lock-pair-job.json`: GitHub API 원본 메타데이터
- `lock-pair-preflight-fix.patch`: 실행 소스 대비 로컬 수정 두 구문
- `lock-pair-facts.json`: 실행 횟수·환경별 미검증·중단 상태
- `lock-pair-evidence.zip`, `lock-pair-evidence.sha256`: 위 증거 묶음과 해시

기존 Phase 4A/디자인 개발 성과, 실제 화면 갤러리, 이전 성능값, 제품 소스 `1ebd33d`, 안정 main 및 PR #4를 보존했다. 새 성능 측정은 없다. 기존 잠금 수정 검증 실패 2회 이력은 유지하되 이번 CI 정적 검사 실패를 OS 잠금 재현 횟수에 더하지 않는다.

**최종 상태: STOP. 승인된 비교 실행 1/1 소진. 추가 Actions·VM·ISO 빌드·자동 반복 금지. PR #4 병합 및 Phase 6 보류.**
