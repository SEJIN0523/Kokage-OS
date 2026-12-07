# Kokage OS GUI v1 — Codex 인계 문서

목표: **개인 실사용 v1.0**. 공개 배포 · 상용화는 목적이 아니다. 이 문서 시점부터 GUI 기능 확장은 동결하고, Codex가 백엔드 완성 · 노트북 실기기 검증을 이어받는다. main 병합 · 공개 Release는 사용자 승인 전까지 하지 않는다.

## 1. 후보

| 항목 | 값 |
|---|---|
| 소스 | 브랜치 `feat/claude-gui`, PR #15 (기반: PR #10 `7cfab2b`) |
| 후보 ISO를 만든 커밋 | `edf1044177b94f0fe1ee330e933f4d04305f332c` |
| 만든 방법 | `gui-review.yml` refine: 검증된 `7cfab2b` ISO(Actions 47771755014)의 패키지 · 커널 · 설치기를 그대로 쓰고 rootfs의 GUI 파일과 native 바이너리, Plymouth 테마가 든 initrd만 다시 만듦 (`scripts/refine-existing-iso.sh`) |
| 후보 ISO 아티팩트 | 인계용 `kokage-gui-v1-candidate-edf1044177b94f0fe1ee330e933f4d04305f332c` — [Actions 47821544261](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47821544261), 1,931,280,725 bytes(zip), 2026-12-14 12:45 UTC 만료 |
| ISO SHA-256 | `702257a40530a77a39bb7701282bff234920b76b58d25cfdf04936c6c9516e86  kokage-amd64.iso` |
| native SHA-256 (rootfs 안) | `/usr/bin/kokage-control` `582a694d5aaf4178de4fcbd919cbf89ed55c19c3518fc4291f9dcf9ecc26acef` · `/usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so` `013da5c5aadc6dfac538ba06abf49d16cdbdc468a5a66e7cbb693c2864c2c6a1` |
| 보존된 이전 ISO | `7cfab2b`, `3582e99`, `703b815` 등 기존 검증 ISO와 PR #10은 건드리지 않았다 |

주의: 기반 `7cfab2b` ISO 아티팩트는 2026-12-08 07:37 UTC에 만료된다. 그 뒤에는 이 방식으로 다시 다듬을 수 없으므로, 다음 후보는 전체 빌드(`iso.yml` 등 기존 경로)로 만든다. 전체 빌드는 `scripts/build-in-debian.sh`가 스타일 플러그인을 `build-native-style.sh`로 빌드하도록 바뀌었다(UI Kit 링크).

## 2. 검증 결과

| 항목 | 상태 | 근거 |
|---|---|---|
| 소스 검사 (`check-source`, 디자인 · Azure · 잠금 검사) | PASS | Source checks, 로컬 |
| Ubuntu 러너 빌드 · 키트 검사 · 예시 모드 격리(백엔드 포함 30건 차단, 실행 0) · 캡처 | PASS | Native UI checks 47818057725 |
| Debian 13 SDK(Qt 6.8.2)에서 다시 빌드 + 키트 검사 · `ldd` | PASS | refine 로그 |
| 실제 LXQt + KWin 세션(두 번 반복: 47818057691, 47821544261), 1920×1200 · 100/125/150/200% · 다크 150% · 기본 ISO 비교: 런처 · Control Center 6쪽 · 키보드 포커스 · 파일 · 알림 · 한글 입력/후보 · 기본 앱 4개 · 세션 끝내기 · 잠금(틀린 암호 · 해제) · 로그인 · 부팅 · 종료 | PASS(시각 검토) | GUI review 47818057691 |
| 창 · 도크 겹침 (Control Center · 파일, 모든 배율) | PASS — 창 아래 끝이 도크 위 끝보다 위 | 3절 |
| Plymouth: 사람용 메시지가 상태 갱신에 가려지지 않음 | PASS (CI 시험 문구가 부팅 중 계속 보임) | 47818057691 부팅 프레임 |
| 실기기(Lenovo IdeaPad Slim 3 15AHP10) · 설치 회귀 · 절전 · 전력 | NOT TESTED | Codex |

## 3. 배율 · 창 크기 (1920×1200, QEMU)

| 배율 | 작업 공간(논리) | Control Center 창 (x, y, w, h) | 도크 (y, h) | 창 아래 끝 / 도크 위 끝 |
|---|---|---|---|---|
| 100% | 1920×1200 | 370, 211, 1180, 760 | 1148, 52 | 971 / 1148 |
| 125% | 1536×960 | 223, 114, 1475, 950 | 1135, 65 | 1064 / 1135 |
| 150% (권장) | 1280×800 | 75, 95, 1770, 1010 | 1122, 78 | 1105 / 1122 |
| 200% | 960×600 | 48, 130, 1824, 948 | 1096, 104 | 1078 / 1096 |

물리 픽셀 기준. 모든 배율에서 글자 잘림은 보이지 않았다. 200%에서는 Control Center가 넓은 화면용 두 열 대신 한 열로 바뀌고 스크롤로 내려 본다. 100%는 15.3형 화면에서 글자가 작으므로 150%를 권장값으로 둔다(디스플레이 페이지 안내).

## 4. 비용 — 기본 ISO(`7cfab2b`) 대 후보, 같은 러너 · 같은 장면, 100%

유휴 데스크톱(로그인 후 20초 + 30초 측정), 세션 사용자 기준.

| 측정 | 기본 | 후보 |
|---|---|---|
| CPU 사용 (30초, ‰) | 0 | 0 |
| 사용 메모리 (MemTotal − MemAvailable) | 661.7 MiB | 640.8 MiB |
| 세션 프로세스 PSS 합 | 349.5 MiB | 334.6 MiB |
| 세션 프로세스 수 | 22 | 22 |
| 전체 프로세스 수 | 122 | 130 (변동 121–133) |
| Control Center 표시까지 | 516 ms | 530 ms |
| Control Center PSS | 22.8 MiB | 17.7 MiB |

새 상주 프로세스는 없다(세션 프로세스 수 동일, CI 전용 직렬 포워더는 검토 이미지에만 있음). 전체 프로세스 수 차이는 단발성 시스템 작업의 시점 차이다. VM 수치이며 실기기 전력과 무관하다.

## 5. 이번에 바뀐 것 (GUI v1)

- Kokage UI Kit(Qt 6 Widgets, C++) — `native/kokage-ui/README.md`
- Control Center 12페이지 — `design/screens/control-center/README.md` 6절
- Kokage Qt 스타일 = UI Kit 그리기, 사용자 팔레트 대응
- 세션: KWin 제목줄, 위쪽 띠, 도크, 런처 QSS, 알림 위치, 파일 기본값, 세션 끝내기, 로그인 CSS, 잠금 표시기, Plymouth
- KWrite(Kokage 노트): 토큰에서 만든 편집기 테마 `Kokage Azure Light/Dark` + 창틀 색 구성 연결
- 예시 데이터 · 캡처 모드 격리(`--sandbox-check`)

## 6. Codex가 이어받을 일

1. **백엔드 4종** — GUI 연결은 끝났다. `native/kokage-control/BACKENDS.md` 3절의 `kokage-display` · `kokage-audio` · `kokage-input` · `kokage-power`를 만들어 PATH에 두면 해당 페이지에 실제 컨트롤이 나타난다. 없으면 기존 LXQt 도구 줄만 "직접 조절은 아직 연결되지 않았습니다"로 보인다(가짜 컨트롤 없음).
2. 나머지 규격: 네트워크 목록 · Bluetooth · 해상도 변경과 되돌리기 · 기본 앱 지정 · 업데이트 갱신 시각 · 계정(보안 검토 후).
3. 실기기 검증: 1920×1200 150%에서 Control Center · 파일 · 런처 · 잠금 · 절전 복귀 · 덮개 · 밝기 키 · 한글 입력.
4. 전체 ISO 빌드로 다음 후보 만들기(1절 주의).

## 7. 검증 도구

- `gui-review.yml`: `.ci/gui-review-request.json`을 바꿔 푸시하면 실행. `reuse_run_id`/`reuse_commit`을 넣으면 이미 다듬은 ISO로 장면만 다시 찍는다. 화면은 아티팩트 `gui-review-*`와 작업 로그의 `KOKAGE_SHOT` 줄(JPEG base64)에 있다. 지표는 `KOKAGE_METRIC`, 창 위치는 `KOKAGE_GEOM`.
- `native.yml`: 빌드 · 키트 검사 · 예시 모드 격리 · 페이지 캡처(라이트/다크 × 3크기).
- 로컬: `kokage-control --sample-data <폴더> --theme light|dark --size WxH --capture <폴더>`.

## 8. 수용한 제약

`KNOWN_ISSUES.md` 맨 위 두 절. 요약: fancymenu 구조(두 줄 항목 없음), i3lock-color(자물쇠 아이콘 · 배터리 없음), GTK greeter 배치 고정, lxqt-leave 타일 테두리, Plymouth 상태 줄은 모드 문구만(원문은 Esc, 사람용 메시지는 별도 줄).
