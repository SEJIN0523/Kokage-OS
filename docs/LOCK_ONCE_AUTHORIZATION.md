# 승인된 진단 1회 — 2026-12-06

사용자는 분석 계획을 검토하고 기존 ISO로 실패 프로필 하나의 진단 Actions 1회만 허용했다. 성공/실패에 관계없이 끝나면 중단한다. 추가 Actions·재실행·ISO 빌드·가설별 반복은 금지한다. PR #4/Phase 6은 계속 보류한다. Phase 3에는 잠금 왕복 검사가 없었으며 디자인 변경이 원인이라고 단정하지 않는다.

전용 브랜치의 기존 수동 workflow 파일만 단일 수집 job으로 바꿨다. commit 메시지 `[skip ci]`로 push 기반 추가 검사를 막고, 수동 dispatch는 정확히 한 번만 수행한다. 원래 개발 브랜치/PR/미커밋 기록은 별도 worktree에 보존한다.

- 제품 ISO/커널/패키지/인증·전력 정책은 유지한다. 고정 ISO SHA 검증 후 CI 복사본에만 수집 파일을 넣는다.
- UEFI Light2x 한 번 설치/부팅 후 실제 UID1000에서 `light-locker-command -l` 한 번 호출한다. 기존 일회성 CI service/user hook으로 수집하고 새 제품 상주 service는 만들지 않는다.
- 이전 Runner 입력 경로 대신 동일 사용자의 실제 세션 bus를 사용하는 직접 CLI 호출이다. 진단의 계측 차이로 기록하며, 성공해도 이전 경로 전체가 해결됐다고 간주하지 않는다.
- 올바른 세션 ID/Class/Seat/VT/Display, greeter mapped 창과 X root image, DPMS, RandR/CRTC, LightDM/Xorg/커널 로그, QMP 상태/이벤트/default 및 명시 display 경로를 같은 전환에서 시간과 함께 수집한다.
- 제품 화면을 바꾸지 않고 게스트 원본을 전송하기 위해 CI VM에 두 번째 ISA UART만 추가한다. 잠금 상태 변경이나 DRM/DPMS 쓰기를 하지 않는다.
- 인증 준비는 브랜드 픽셀 대신 greeter class/session/VT/mapped 창으로 판단한다. QMP 비활성 대체 화면은 보존 원본의 RGB 해시로 분류한다. 로고·브랜드 색을 기준으로 하지 않는다.
- 원래 session inactive와 보안 잠금 증명을 혼동하지 않으며 `disk_boot`, `graphical_login`, `lock_presentation`, `authentication`, `diagnostic_complete`를 분리한다. 음성/네트워크/한글·성능은 이번 범위 밖이다.
- 올바른 greeter와 표시 상태가 확인된 경우에만 미리 선택된 CI 계정에 올바른 암호를 한 번 입력한다. 그렇지 않으면 인증 NOT TESTED로 남긴다. 강제 unlock/activate, 무암호 계정, locking/DPMS 전역 해제로 우회하지 않는다. 부정 암호 시험은 이번에 수행하지 않아 보안 전체 합격을 뜻하지 않는다.

로컬에서 Python 문법, 잘못된 VT/session/display를 거부하는 계약, 무손실 PNG, 소스 위생을 확인했다. Linux 런타임의 수집 실패도 그대로 기록하며 승인된 실행을 고쳐 재실행하지 않는다.
