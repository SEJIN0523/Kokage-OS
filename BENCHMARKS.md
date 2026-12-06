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
Phase 1 당시 유휴 측정은 없었으며 아래 Phase 2 작업에서 같은 VM 자원으로 추가 측정했다. 실기기 전력·배터리 및 실제 부팅/앱 성능은 NOT TESTED.

## Phase 2 설치 회귀 해결 및 자원 비교

[검증 47600548071](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47600548071), ISO 소스 8d681b6 / 검사 788bac8. 원본 ISO를 재사용했다.
ISO 1,437,204,480 bytes(1.339 GiB), Phase 1 대비 +317,521,920 bytes. SHA-256 `be62f4bbf7b10ad346f3d7b812559840b54503bfc1d3242adb67c12848114dc2`.
패키지 257→691개(+436/-2), 추가 패키지 Installed-Size 합계 948,211 KiB. 이는 설치 파일시스템 증가량과 다르다.
가장 큰 추가 항목은 libllvm19 126,696 KiB, fonts-noto-cjk 91,217 KiB, kf6-breeze-icon-theme 59,719 KiB, mesa-libgallium 41,615 KiB다.

| 프로필 | RAM used MiB | PSS MiB | Available MiB | CPU % | 시스템/사용자 서비스 | 루트 사용 bytes |
|---|---:|---:|---:|---:|---|---:|
| baseline bios | 257.24 | 30.15 | 1716.35 | 0.033 | 10/0 | 16097280 |
| installed bios | 423.04 | 344.93 | 1550.53 | 0.000 | 14/9 | 2530271232 |
| installed uefi | 413.59 | 343.46 | 1553.96 | 0.000 | 14/9 | 2544619520 |
| live bios | 461.21 | 350.82 | 1512.38 | 0.000 | 14/9 | 24592384 |
| live uefi | 453.22 | 347.53 | 1514.33 | 0.067 | 14/9 | 24592384 |

KVM 2 vCPU/2048 MiB, BIOS 또는 OVMF UEFI,새 12 GiB qcow2, 각 프로필 1회 부팅. 60초 안정화 후 10초씩 3표본 평균.
RAM used=MemTotal-MemAvailable. PSS는 측정 도우미를 제외하며 RAM은 공통 테스트 환경을 포함한다.
baseline/Live BIOS는 AMD EPYC 7763, Live UEFI/설치 BIOS·UEFI는 Intel Xeon 6975P-C다. CPU 모델이 고정되지 않았으므로 CPU 차이를 순수 데스크톱 비용으로 해석하지 않는다. 0.000%는 짧은 표본의 관측값이다.
Live/baseline 루트 사용량은 overlay 사용량이며 설치 용량이 아니다. 설치 루트 df 사용량은 ESP/swap 제외, CI fixture 포함이다.
Phase 1 설치 루트 대비 Phase 2 BIOS +854,831,104 bytes, UEFI +854,999,040 bytes. 설치 크기는 각각 약 2.357/2.370 GiB다.
Phase 1 Live 재측정 대비 Phase 2 Live BIOS RAM +203.97 MiB/PSS +320.67 MiB, 시스템/사용자 서비스 +4/+9. 전력 개선을 뜻하지 않는다.
설치 BIOS/UEFI 141/144초. 설치 후 검사 127.9/123.9초에는 greeter 대기·비밀번호 로그인·입력/네트워크/오디오·유휴 안정화/측정이 포함되므로 부팅 시간으로 쓰지 않는다.
실제 그래픽 로그인 판정은 result-installed-*.json의 graphical_login=PASS 및 화면/마커를 근거로 한다. install-results.json의 기존 통합 interactive_login_network_hardware=NOT TESTED 필드는 세부 GUI 결과를 반영하지 않는 레거시 필드이며 실기기는 여전히 미검증이다.
