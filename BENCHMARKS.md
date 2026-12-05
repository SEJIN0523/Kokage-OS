# Benchmarks

목표값을 실측으로 기록하지 않는다. 아직 실행 결과 없음.

| 버전/커밋 | 환경 및 조건 | 항목 | 결과 | 검증 상태 | 로그 |
|---|---|---|---|---|---|
| 초기 | 미측정 | 전체 | — | NOT TESTED | — |
| Phase 1 구현 | GitHub Ubuntu 24.04 + Debian 13 chroot 예정 | ISO/압축 rootfs/전개 rootfs 크기 | — | NOT TESTED | Actions 최초 실행 후 연결 |

빌드는 ISO 바이트, squashfs 바이트 및 빌드용 chroot의 `du -sb`를 기록한다.
chroot 크기는 **설치 용량이 아니다**. TCG VM 부팅 시간은 하드웨어 성능 측정이 아니다.
설치 크기, 유휴 available/PSS/CPU, 부팅 성능, 서비스 수, 배터리/전력은 아직 미측정이다.
