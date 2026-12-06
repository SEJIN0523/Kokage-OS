# 단일 승인 잠금 진단 — 실패 후 중단

[Actions 47638249836](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47638249836), attempt 1. 2026-12-06 19:43:34 KST 종료 FAIL. **허용 실행 1/1 소진, STOP.**

기존 제품 ISO 1ebd33d595435d9fab87ee3fd63681b9f5cf12bd / 빌드 47630441876 재사용. SHA-256 db100d39735f78662413a25145b217d9679ff2762f9dd4ffc97044c737143391 검사 PASS. 전체 ISO 빌드 없음. 진단 소스 11eeb81ce2c6710349c6ac78bcffd2c00f1a4977, Ubuntu24.04 단일 UEFI Light2x job. 원래 개발 브랜치/PR #4와 제품 정책은 변경하지 않았다.

| 검증 | 결과 |
|---|---|
| 디스크 설치 | PASS, 189초 |
| ISO 없는 디스크 부팅 | PASS, ext4 / Debian13.8 / 기본 커널6.12.118+deb13-amd64 |
| 초기 greeter 게스트 렌더링 | PASS 관측, 1920x1200 |
| 초기 QMP 화면 | NOT TESTED, 이미지0개 |
| 실제 그래픽 로그인 | NOT TESTED |
| 잠금 표시 / 실제 인증 | NOT TESTED, 실제 요청0회/암호 제출0회 |
| 진단 수집 | FAIL/incomplete, host900.15초 후 정리 |

초기 guest snapshot에서 tty7 / seat0 ActiveSession=c1, c1 Class=greeter/Type=x11/Active=yes/VTNr=7/Display=:0 일치, mapped LightDM 창, X DPMS On, Virtual-1 connected/enabled/CRTC0를 확인했다. 이 자료는 **잠금 전환 자료가 아니다**. 게스트 화면이 존재해도 동일 시점의 QMP 화면은 없어 호스트 표시 정상까지 증명하지 않는다.

guest summary의 EIO와 제어 marker 부재로 호스트가 로그인 입력을 시작하지 못했다. 소스 흐름상 장기간 열린 ttyS0 fd의 초기 준비 marker 쓰기가 유력한 실패 위치다. TTY hangup은 후보이나 정확한 syscall/발생 주체는 traceback 및 getty 추적 부재로 미확정이다. Linux6.12의 hung-up tty write가 EIO를 반환하는 것은 [업스트림 구현](https://github.com/torvalds/linux/blob/v6.12/drivers/tty/tty_io.c)에서 확인할 수 있지만 이것만으로 실제 트리거를 확정하지 않는다.

보조 UART 원본270269bytes에는 펌웨어 prefix340bytes가 있었다. 그 뒤 gzip EOF/CRC/ISIZE 검증 후 tar450560bytes의 일반 파일20개를 로컬 복구했다. 기대 guest SHA/length marker는 없으므로 원래 종단간 전송 검증 완료로 승격하지 않는다. 진단은 incomplete를 유지한다. 원본 로그와 화면 및 파일별 해시는 공개 Git에 넣지 않았다.

확인한 수집기 결함은 동일 fd에 의존한 실패/완료 알림, guest readiness 이후에만 수행되는 QMP 촬영, UART 프레이밍 부재, 전체 /var/log/Xorg.0.log 누락, 사용자 UI 준비 이전에 종료하는 진단 hook이다. one_lock_request=true는 의도 상한을 나타내는 고정 필드라 실제 호출 증거가 아니다. 기존 데스크톱 2x 검증도 이번 진단의 결과로 대체하지 않는다. 수집기를 작성하면서 채널 오류 내성과 독립 관측을 충분히 확보하지 못했다. 이번에는 수정·재실행하지 않고 중단한다.

기존 잠금 후 비활성 출력의 OS/가상 GPU/CI 원인 분류는 여전히 미확정이다. Phase3에는 잠금 왕복 검사가 없었고 디자인 변경이 원인이라는 결론은 없다. 기존 두 번의 수정 검증 실패 이력은 초기화하지 않는다. 이번 수집 실패를 새 OS 잠금 재현으로 세지 않는다.

후속 총괄 검토용 개선안은 단계별 결과 분리, Class/UID/Seat/VT/Display/mapped 창 기반 준비 판정, guest/QMP 독립 타임스탬프 촬영, 실제 PAM 인증과 원 session 복귀 대조, hangup 내성 및 프레이밍/해시를 갖춘 실패 전달, 전체 Xorg·CI service 오류 수집이다. 로고나 브랜드 색은 디자인 검사에만 사용한다. Active/LockedHint나 비검정 화면만으로 인증 성공을 인정하지 않는다. 계획 작성만 했고 실행 코드 수정 및 추가 Actions는 하지 않았다.

기존 성능 값과 실제 디자인 화면은 보존하며 새 성능 측정은 없다. 잠금·인증 유지, 강제 activate/unlock 우회 없음. PR #4 draft/미병합, Phase6 보류. **총괄 검토의 별도 지시 전 추가 Actions/재실행/VM/전체 ISO 빌드 금지.**
