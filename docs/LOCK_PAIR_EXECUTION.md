# 승인된 단일 BIOS/1x 비교

2026-12-06 총괄이 6b58330의 계획을 승인하고 실제 비교 1회만 허용했다. 기존 중단 규칙에 대한 이번 범위의 예외다. 단일 Ubuntu24.04 job에서 Phase3 2539daf / 후보1ebd33d ISO를 각각 BIOS/1280x800/1x/2CPU/2048MiB로 한 번씩 설치·부팅·잠금 관측한다. 양 ISO와 원래 Phase3 compiled GUI fixture는 만료 전임을 API로 확인했다. 전체 ISO 빌드는 없다.

기존 QMP 키 입력/스크린샷 함수를 재사용한다. 호스트 촬영은 게스트 marker와 독립적으로 시작한다. Phase3 GUI 입력 바이너리와 셸 공통 흐름을 재사용하고 marker는 매번 ttyS0 open/write/close로 보낸다. CI unit은 기존 serial-getty 시작 뒤에 배치해 초기 hangup 경합을 줄인다. getty/TTYVHangup/Plymouth/잠금/인증 정책을 끄지 않는다.

기존 480회 대기 대신 초기 GUI 대기120회, 호스트 설치 후 관측300초로 제한했다. 설치 제한1800초는 기존과 같다. 각각 새 폐기용12GiB 디스크를 사용하며 일반 배포 ISO·제품 소스·패키지·디자인은 유지한다. 기존 설치 디스크는 임시 디렉터리에서 삭제되어 재사용 가능한 사본이 없다. 동일 원본 ISO의 CI preseed 복사본만 만든다.

별도 진단 클래스, ctypes X 캡처, 추가 UART, 바이너리 tar 전송은 사용하지 않는다. 기존 base64 증거 방식으로 작은 텍스트 로그만 보낸다. 파일당 마지막8192bytes이며 전체 로그 보존으로 과장하지 않는다. 정확한 시각과 원본 QMP 화면은 별도 파일로 남긴다. 상태/시리얼 오류와 기능 결과를 분리한다.

첫 비교의 collection != PASS면 후보 환경은 실행하지 않는다. 수집 성공 시 실제 잠금 실패도 비교 자료이므로 후보를 한 번 관측한다. 정상 잠금 요청은 사용자 세션에서1회, 잘못된 암호1회 및 올바른 암호1회만 허용한다. greeter SID/Class/Seat/VT 일치와 QMP 표시 상태를 확인해야 입력한다. 틀린 암호 거부는 PAM lightdm:auth의 tester 실패와 원 세션 inactive, 올바른 암호는 추가 LightDM 인증 성공과 원 SID 복귀를 함께 요구한다. 비검정 화면/Active/LockedHint 하나로 인증 성공을 인정하지 않는다.

root/user hook의 CI-only 기록과 촬영을 위한2초 witness는 제품에 넣지 않는다. 세션 강제 활성화/unlock, 무암호 로그인, 자동 wake 반복은 없다. 제출 화면은 실제 프레임이며 브랜드 색/로고 픽셀은 인증 준비 판정에 쓰지 않는다. 독립 guest framebuffer가 없어 가상 GPU 내부 원인 확정은 이 관측의 범위 밖이다.

단일 실행이 끝나면 성공/실패에 관계없이 STOP. 자동 반복·추가 프로필·전체 ISO 빌드 금지, PR4/Phase6 보류. 로컬 Python 구문/소스 위생/셸 구문과 첫 수집 실패 시 후보 호출0회인 mock 계약을 확인한다. Linux 정적 검사와 실제 검증은 허용된 그 Actions 안에서 수행한다. 정적 검사가 실패해도 재실행하지 않는다.
