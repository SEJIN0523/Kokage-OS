# Benchmarks

목표값을 실측으로 기록하지 않는다. 아래는 GitHub 표준 Ubuntu 24.04 러너의 빌드/VM 검증 결과이며 실제 노트북 성능·전력 결과가 아니다.

| 버전/커밋 | 환경 및 조건 | 항목 | 결과 | 검증 상태 | 로그 |
|---|---|---|---|---|---|
| 초기 | 미측정 | 전체 | — | NOT TESTED | — |
| 9acf77f | Debian 13 chroot, kernel 6.12.118-1 | ISO 크기 | 1,119,682,560 bytes | PASS(빌드); Live readiness FAIL | [47576845916](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47576845916) |
| 9acf77f | 같은 빌드 | squashfs / chroot 논리 크기 | 693,993,472 / 1,670,775,635 bytes | PASS(설치 용량 아님) | 같은 실행 |
| 51a081b | Debian 13 chroot, kernel 6.12.118-1, user-setup 1.107 | ISO 크기 | 1,119,682,560 bytes(약 1.043 GiB) | PASS | [47579357662](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47579357662) |
| 51a081b | 같은 빌드 | squashfs / chroot 논리 크기 | 694,190,080 / 1,671,734,999 bytes | PASS(설치 용량 아님) | 같은 실행 |
| 51a081b | QEMU TCG, 2 vCPU, 1536 MiB, 각 1회 | BIOS / UEFI Live 준비 확인 | 72.0 / 60.0 seconds | PASS(기능 확인 시간) | 같은 실행 |
| ISO 51a081b / 검사 2070391 | QEMU KVM, BIOS, 2 vCPU, 2048 MiB, 새 12 GiB qcow2, 1회 | 설치 / ISO 없는 부팅 | 135.0 / 12.0 seconds | PASS | [47582573310](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47582573310) |
| 같은 ISO/검사 | QEMU KVM, UEFI/OVMF, 같은 자원, 1회 | 설치 / ISO 없는 부팅 | 165.0 / 12.0 seconds | PASS | 같은 실행 |
| 같은 ISO/검사 | 설치된 BIOS / UEFI ext4 루트, 부팅 직후 df -B1 | 루트 파일시스템 사용량 | 1,675,440,128 / 1,689,620,480 bytes | PASS(ESP·swap 등 별도 영역 제외) | 같은 실행 |

51a081b ISO SHA-256: `c1b2a87b8711f2d24aea4f32ac61d2c7e058eb53bdfc3f38ce00fce2269cb0f7`.
재검증은 위 해시와 OS 레시피 동일성을 확인한 원본 ISO를 그대로 사용했다.
이전 9acf77f의 SHA-256은 `50a200e3fc3ae3e942e65a558a65910e8371a5f04259b2b3ff8ead95064ea6c3`이며 Live 사용자 누락으로 readiness에 실패했다.

user-setup 및 검사 보완 전후 ISO 바이트 차이는 0, squashfs는 +196,608 bytes, chroot 논리 크기는 +959,364 bytes다.
서로 다른 가속 방식의 시간을 OS 성능 개선으로 해석하지 않는다. VM 시간은 실제 부팅 10초 목표의 합격/불합격 판정에 사용하지 않는다.
chroot 크기는 설치 용량이 아니며, df 사용량 역시 전체 디스크 점유량이나 애플리케이션별 크기 측정이 아니다.
설치 측정은 CI 확인 스크립트/서비스를 포함한 테스트 디스크에서 수행했다.
유휴 available/PSS/CPU, 서비스 수, 전력·배터리, 실제 부팅 및 앱 실행 성능은 NOT TESTED.
