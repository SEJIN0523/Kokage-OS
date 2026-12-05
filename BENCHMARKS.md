# Benchmarks

목표값을 실측으로 기록하지 않는다. 빌드 산출물과 설치/실기기 측정을 구분한다.

| 버전/커밋 | 환경 및 조건 | 항목 | 결과 | 검증 상태 | 로그 |
|---|---|---|---|---|---|
| 초기 | 미측정 | 전체 | — | NOT TESTED | — |
| 9acf77f | GitHub Ubuntu 24.04 + Debian 13 chroot, kernel 6.12.118-1 | ISO 크기 | 1,119,682,560 bytes (약 1.043 GiB) | PASS (빌드; Live readiness FAIL) | [47576845916](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47576845916) |
| 9acf77f | 같은 빌드 | squashfs / 빌드 chroot 논리 크기 | 693,993,472 / 1,670,775,635 bytes | PASS (설치 용량 아님) | 같은 실행 |

9acf77f ISO SHA-256: `50a200e3fc3ae3e942e65a558a65910e8371a5f04259b2b3ff8ead95064ea6c3`.
이 이미지는 Live 사용자 누락으로 부팅 준비 검증에 실패했으며 릴리스 이미지가 아니다.

빌드는 ISO 바이트, squashfs 바이트 및 빌드용 chroot의 `du -sb`를 기록한다.
chroot 크기는 **설치 용량이 아니다**. TCG VM 부팅 시간은 하드웨어 성능 측정이 아니다.
설치 크기, 유휴 available/PSS/CPU, 부팅 성능, 서비스 수, 배터리/전력은 아직 미측정이다.
