# Benchmarks

## 2026-12-25 · 1.0.16 보안 강화 병합 후보

BIOS 다크 1× 설치본, KVM 2 vCPU · 4 GiB, 첫 표본: 사용 RAM 651.5 MiB, 프로세스 PSS 511.3 MiB, 시스템 서비스 15 · 사용자 서비스 7, 루트 사용량 3,463 MiB. [실행](https://github.com/SEJIN0523/Kokage-OS/actions/runs/51751310108). 1.0.15는 ISO가 없어 같은 조건의 기준값이 없다. 보안 구성 자체의 비용은 아래 1.0.1 비교(+27.28 MiB)를 참고한다. 실기기 전력은 미측정이다.

## 2026-12-13 · Studio 단색 아이콘 시험판

시험 패키지는 21,948,968바이트로 1.0.14보다 +17,816바이트다. [Debian 13 실행 결과](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49032742121)에서 Qt 6이 세 아이콘 세트별 대표 앱 6개, 폴더 2개, 작업 2개를 24·48 논리 픽셀에 1×·2×로 불러온 결과가 SVG 직접 렌더링과 일치했다. Shizuku 다크 1×, Lumen 라이트 2×의 실행 캡처는 B2 Ink다. 전체 세션 유휴 메모리와 전력은 측정하지 않았다.

## 2026-12-13 · Kokage 1.0.14

[Debian 13 LXQt 패널](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49008495185)에서 1440×900과 2880×1800의 상단 바 높이는 각각 34px과 68px이다. 두 배율에서 짧은 앱 이름 옆의 아이콘이 사라지고 글자를 클릭해 실행할 수 있었다. 시계 영역은 패널과 같은 바탕에 글자가 표시됐다. 분리 독은 각각 576×62px과 1152×124px로 아이콘 클릭과 단일 패널 복구에 성공했다. 배포 패키지는 21,931,152바이트로 1.0.13 대비 -1,248바이트다. 상주 서비스 추가는 없으며 전체 세션 자원과 소비 전력은 미측정이다.

## 2026-12-13 · 1.0.13

[Debian 13 · Xvfb/Openbox](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49005624920). 각 칸은 표본 수 / 창 표시 시간 중앙값(ms) / 앱 PSS 중앙값(MiB) 순서다. 성능 비교 기준은 CI의 1.0.11이며 실제 업그레이드 경로는 1.0.12 → 1.0.13이다. 전체 시스템 유휴 성능, ISO 크기, MacBook 소비전력은 미측정이다.

| 앱 | 1.0.11 | 1.0.13 |
|---|---|---|
| control | 5 / 109.4 / 39.8 | 5 / 117.5 / 41.7 |
| pcmanfm | 5 / 918.2 / 40.6 | 5 / 916.5 / 42.3 |

## 2026-12-13 · 1.0.12

[Debian 13 컨테이너 측정](https://github.com/SEJIN0523/Kokage-OS/actions/runs/49001367802). 각 칸은 표본 수 / 창 표시 시간 중앙값(ms) / 앱 PSS 중앙값(MiB)이다. 실제 MacBook의 유휴 세션 전체 메모리는 측정하지 않았다.

| 앱 | 1.0.11 | 1.0.12 |
|---|---|---|
| control | 5 / 130.5 / 39.7 | 5 / 132.6 / 40.9 |
| pcmanfm | 5 / 927.3 / 40.5 | 5 / 913.8 / 39.3 |

## PR #23 설치 VM 전체 세션 유휴 (2026-12-12)

QEMU/WHPX에서 동일 디스크와 4 vCPU·8 GiB·1920×1080@1× 조건을 사용했다. 각 버전의 디스크 부팅 후 LXQt/KWin X11에 로그인하고 25초 안정화 뒤 10초씩 5회 측정했다. PSS와 vCPU 사용률은 각각 중앙값이다.

| 지표 | 1.0.11 | 후보 |
| --- | ---: | ---: |
| 세션 PSS (QA 계정 프로세스와 Xorg) | 433.96 MiB | 432.22 MiB |
| 전체 게스트 프로세스 PSS | 486.87 MiB | 485.53 MiB |
| 게스트 RAM 사용량 (MemTotal − MemAvailable) | 657.27 MiB | 656.95 MiB |
| 게스트 전체 vCPU 사용률 | 0.075 % | 0.025 % |

게스트 전체 프로세스 PSS는 root에서 읽을 수 있는 `smaps_rollup`의 합이다. CPU는 게스트 `/proc/stat`에서 idle과 iowait를 제외한 사용률이다. 측정 범위는 짧은 VM 유휴 구간이다. 실기기의 전력·발열과 장기 추이는 별도 검증 항목이다.

## PR #23 로컬 1.0.11 설치 비교 (2026-12-12)

QEMU/WHPX, 4 vCPU, 8 GiB, 1920×1080 @ 1×, 같은 설치 스냅샷에서 각각 실행했다. 원본 1.0.11과 로컬 빌드 `293f5d27ba25`의 중앙값이다. 유휴 CPU와 QA 계정 PSS는 10초 표본 3개, 탐색기와 터미널은 창 표시 3회, 설정은 순서를 바꾼 2회차를 포함해 6회다.

| 지표 | 1.0.11 | 후보 |
| --- | ---: | ---: |
| 게스트 유휴 CPU 사용률 | 0.000% | 0.025% |
| QA 계정 프로세스 PSS | 389.19 MiB | 393.39 MiB |
| 탐색기 창 표시 | 53.45 ms | 53.84 ms |
| QTerminal 창 표시 | 55.29 ms | 55.57 ms |
| 설정 창 표시 | 133.90 ms | 137.43 ms |

설정은 첫 측정의 중앙값이 134.82 → 147.43 ms였고 순서를 바꾼 반복은 132.98 → 132.35 ms였다. 창 매핑과 짧은 유휴 표본을 측정했다. 전체 시스템 PSS, 부팅 경과, 장기 부하, 실기기 발열·전력은 별도 검증 항목이다.

## 1.0.10 키보드 개선 후보

새 상주 프로세스 없음. 기능키 복원은 사용자가 선택한 경우 부팅 시 일회성, Command 매핑 복원은 해당 계정 로그인 시 일회성. 새 패키지/설치본 RAM·CPU·전력 측정 결과는 아직 없음(NOT TESTED).

## Security Hardening 1.0 시험 비용

v1.0.1 검토 ISO의 로컬 사본은 1,788,149,760 bytes입니다. Ubuntu 24.04 호스팅 러너에서 EICAR 전용 한 항목을 넣은 ClamAV 시험용 정의로 정상 파일과 EICAR를 각각 검사했습니다. `/usr/bin/time -v`의 최대 RSS는 22,424 KiB와 22,428 KiB였고 종료 코드는 0과 1입니다. 운영 전체 정의의 메모리 비용은 이 측정에 포함되지 않습니다. [격리 시험 47983425503](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47983425503)

Debian 13 격리 컨테이너에서 최종 스캐너로 공식 `daily 28204`, `main 63`, `bytecode 339`를 받아 다시 측정했습니다. 정상 파일 986,972 KiB·5.69초, EICAR 986,944 KiB·5.58초, 읽기 거부 파일 986,712 KiB·5.59초입니다. 최대 RSS에는 패턴 데이터베이스 준비 비용이 포함됩니다. 취소한 뒤 스캐너 프로세스는 0개였습니다. [공식 정의 시험 47985689569](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47985689569)

### BIOS 설치본 기준 비교

두 실행의 BIOS 다크 100% 설치본을 비교했습니다. GitHub 호스팅 러너의 KVM, Intel Xeon 6975P-C, 가상 CPU 2개, RAM 4 GiB, 1280×800과 기존 수집 스크립트의 표본 3개를 사용했습니다. 실행은 각각 별도 가상 머신에서 했습니다. [기준 47957117601](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47957117601) · [후보 47985689393](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47985689393)

| 항목 | v1.0.1 검토 ISO | 보안 강화 후보 | 차이 |
| --- | ---: | ---: | ---: |
| ISO 파일 크기 (bytes) | 1,788,149,760 | 1,806,630,912 | +18,481,152 |
| 설치 패키지 수 | 999 | 1,018 | +19 |
| 설치 패키지 `Installed-Size` 합 (MiB) | 2,973.47 | 3,024.33 | +50.86 |
| 설치본 루트 파일시스템 사용량 (MiB) | 3,330.56 | 3,387.12 | +56.56 |
| 사용 RAM (MiB) | 606.36 | 633.64 | +27.28 |
| 프로세스 PSS 합 (MiB) | 473.97 | 493.04 | +19.06 |
| 게스트 CPU 평균 (%) | 51.85 | 51.75 | −0.10%p |
| 실행 중 시스템 서비스 | 14 | 15 | +1 |
| 실행 중 사용자 서비스 | 7 | 7 | 0 |
| 게스트 부팅부터 로그인 화면 (초) | 23.29 | 23.33 | +0.04 |
| 게스트 인터럽트/초 | 29,529 | 29,342 | −187 |
| 게스트 문맥 전환/초 | 69,518 | 69,279 | −239 |

사용 RAM 증가량은 목표인 20 MiB를 넘었습니다. 추가 실행 중 서비스는 Debian 기본 `unattended-upgrades.service` 하나이며, 후보의 프로세스 표본에서 PSS 23,478 KiB였습니다. 자동 업데이트 중 종료를 조율하는 Debian 기본 보조 프로세스를 유지했습니다. Kokage 자체 상주 프로세스와 `clamd`는 표본에 없었습니다. 게스트 CPU와 인터럽트 및 문맥 전환의 차이는 물리 CPU wakeup이나 배터리 효과를 뜻하지 않습니다. [Debian 종료 보조 서비스 소스](https://sources.debian.org/src/unattended-upgrades/2.12/unattended-upgrade-shutdown/)

## 최종 GUI 개편 (`feat/gui-v1-final`) 대 개인용 RC `6c2d9b5` — 같은 실행 47868634555

GitHub 표준 Ubuntu 러너, KVM 2 vCPU, 4 GiB, VirtIO VGA 1920×1200, 라이트 100%. 두 ISO 모두 같은 장면 스크립트로 데스크톱 진입 뒤 20초 안정화 + 30초 표본, 이어 Control Center를 연다. 각 단일 표본.

| 지표 | RC (기준) | 최종 GUI 후보 |
|---|---:|---:|
| 유휴 CPU (30초, ‰) | 0 | 0 |
| 사용 RAM (MemTotal − MemAvailable, MiB) | 629.7 | 645.0 |
| 세션 PSS 합 (MiB) | 334.0 | 327.1 |
| 세션 프로세스 | 22 | 22 |
| 전체 프로세스 | 119 | 119 |
| lxqt-panel PSS (MiB) | 19.2 (위 띠 + 도크 두 패널) | 19.1 (작업 표시줄 하나) |
| KWin PSS (MiB) | 177.9 | 177.2 |
| fcitx5 PSS (MiB) | 21.6 | 15.4 |
| Control Center 표시 시간 (ms) | 533 | 525 |
| Control Center PSS (MiB) | 17.7 | 18.2 |

새 상주 프로세스는 없다(세션 프로세스 수 같음). 캡처 · 화면 분할은 부를 때만 뜨고 끝난다. 사용 RAM은 15 MiB 높지만 세션 PSS 합은 7 MiB 낮다 — 단일 표본의 페이지 캐시 차이로 보이며, 판단은 PSS와 프로세스 수로 한다. 테마 패밀리 자원(아이콘 · 배경화면 등)은 디스크에만 있고 고른 테마만 읽힌다. VM 수치이며 실기기 전력과 무관하다. [원본](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47868634555)

| 배율 · 해상도 (후보) | 세션 PSS (MiB) | 사용 RAM (MiB) | 작업 표시줄 높이(물리 px) |
|---|---:|---:|---:|
| 100% 1920×1200 | 327.1 | 645.0 | 48 |
| 125% | 325.0 | 624.5 | 60 |
| 150% | 331.2 | 632.0 | 72 |
| 175% | 337.9 | 634.0 | 84 |

## 개인용 v1.0 RC · 전체 빌드 6c2d9b5

GitHub 표준 Ubuntu 러너, KVM 2 vCPU, 메모리 4 GiB, VirtIO VGA, 1920×1200 Light 100% Live 세션. 동일한 측정 스크립트로 데스크톱 진입 뒤 20초 안정화 및 30초 표본을 수집하고 같은 순서로 Control Center를 열었다.

| 지표 | Claude 인계 기준 | 보존한 최종 GUI 47821544261 | 통합 RC 47840554688 |
|---|---:|---:|---:|
| 사용 RAM (MiB) | 640.8 | 643.2 | 640.5 |
| 세션 PSS (MiB) | 334.6 | 319.6 | 334.1 |
| 세션 프로세스 | 22 | 22 | 22 |
| Control Center PSS (MiB) | 17.7 | 17.6 | 17.6 |
| Control Center 표시 시간 (ms) | 530 | 519 | 523 |

각 실행의 단일 표본이다. 사용 중인 하드웨어나 전력량은 이 VM 수치로 추정하지 않는다. PSU와 배터리 효율은 실기기에서 별도 측정한다. [최종 GUI 원본](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47821544261) · [통합 RC 원본](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47840554688)

## GUI v1 후보 대 기본 ISO — 실제 LXQt + KWin 세션 유휴 비용 (2026-12-07)

[Actions 47818057691](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47818057691), QEMU · 1920×1200 · 100% · 같은 장면. 기본 = `7cfab2b` ISO, 후보 = `edf1044`로 다듬은 ISO. 로그인 후 20초 뒤 30초 측정, 세션 사용자 프로세스 기준.

| 측정 | 기본 | 후보 |
|---|---|---|
| CPU 사용 (30초) | 0‰ | 0‰ |
| 사용 메모리 | 661.7 MiB | 640.8 MiB |
| 세션 PSS 합 | 349.5 MiB | 334.6 MiB |
| 세션 프로세스 수 | 22 | 22 |
| Control Center 표시 / PSS | 516 ms / 22.8 MiB | 530 ms / 17.7 MiB |

앞선 실행(47814643865)도 같은 경향이었다(세션 PSS 361.8 → 334.1 MiB). 새 상주 프로세스 없음. VM 값이며 실기기 · 전력 결과가 아니다. 배율별 창 · 도크 위치는 `docs/HANDOFF_GUI_V1.md` 3절.

## Control Center GUI 재구성 — 같은 러너 짝 비교 (2026-12-07)

[Actions 47777915238](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47777915238), Ubuntu 24.04 표준 러너, Qt 6.4.2, Xvfb 1280×800, `--page apps`, `-style Fusion`, before = `703b815` 기준 바이너리, after = `76ad795`. 실행 순서를 바꿔 3회씩.

| | 창 표시까지 (중앙값) | PSS (중앙값) |
|---|---|---|
| before | 94.89 ms | 35,693 KiB |
| after | 73.03 ms | 36,061 KiB (+368 KiB) |

before 첫 회(230 ms)는 콜드 캐시 영향이 크고 창 관측 간격이 약 10 ms라 속도 개선으로 해석하지 않는다. PSS는 약 1% 늘었다. VM · 실기기 수치가 아니다.

## 2026-12-07 · Qt UI Kit v2 실행 비용

동일한 Ubuntu 24.04 Xvfb·Fusion·기본 앱 페이지를 두 빌드에서 각각 3회 열었다. 703b815 → 3582e99의 창 표시 중앙값은 72.08 → 71.54 ms, 표시 0.5초 뒤 PSS 중앙값은 27,215 → 27,183 KiB였다. 창 관측 간격은 약 10 ms로, 이번 차이로 실행 속도 개선을 판단하기 어렵다. 정적 라이브러리의 독립 사용 예에서도 Light/Dark, 비활성 색, 사용자 팔레트 복원, 축소 사이드바와 카드 접근성을 확인했다. [원시 실행 로그](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47740822040)

### Debian 게스트에서의 실제 비용

[Actions 47742101441](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47742101441). KVM 2 vCPU·4 GiB, 같은 러너에서 각 배율의 v1(703b815)과 v2(3582e99)를 차례로 부팅했다. CPU 모델은 각 쌍에서 같고 두 프로필 사이에서는 다르다. 파일 관리자가 열린 Live 유휴 상태의 3회 측정 평균이다.

| 화면 | RAM v1 → v2 (MiB) | PSS v1 → v2 (MiB) | CPU v1 → v2 (%) |
|---|---:|---:|---:|
| Dark 1280×800, 1× | 684.25 → 687.43 | 491.51 → 492.60 | 0.000 → 0.017 |
| Light 1920×1200, 2× | 734.59 → 721.94 | 568.92 → 565.44 | 0.033 → 0.050 |

시스템/사용자 서비스는 네 부팅 모두 14/8개였다. 설치된 v2 Control Center의 관리 창 표시 중앙값은 BIOS Dark 153.04 ms, UEFI Light 110.28 ms였다. 시스템 정보 페이지에서 앱 PSS는 각각 17,606 KiB와 20,570 KiB였다. 화면 배율·러너가 달라 두 수치를 직접 비교하지 않는다. 글꼴 원본은 Fontconfig에서 확인했고 Qt와 GTK가 각각 1×/2×를 보고했다. [Debian 13 이미지 검사](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47740821865)

## 2026-12-07 · Control Center의 첫 UI Kit 적용

[Native UI checks 47738435937](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47738435937)에서 f707dc7과 703b815를 같은 Ubuntu 24.04 러너·Qt 6.4 Fusion·1280×800 Xvfb에서 번갈아 세 번 실행했다. 기본 앱 페이지가 보인 후 0.5초 시점의 프로세스 PSS 중앙값은 29,060 → 27,372 KiB(−1.65 MiB)였다. 창 감지 중앙값은 565.69 → 565.65 ms였다. xdotool의 관측 주기가 포함되므로 이 차이로 속도 개선을 판정할 수 없다. 이 측정은 기본 Qt 팔레트를 사용한 앱 단독 결과다. 설치된 Debian 세션·실기기 소비전력은 별도 검증 대상이다.

목표값을 실측으로 기록하지 않는다. 아래는 GitHub 표준 Ubuntu 24.04 러너의 빌드/VM 검증 결과이며 실제 노트북 성능·전력 결과가 아니다.

## Azure Preview 데스크톱 784ca8c / 최종 잠금 d5af867

최종 [47659245822 전체 PASS](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47659245822). 제품 d5af867은 아래 784ca8c에서 인증 상태 문구와 해당 글꼴 크기만 변경했다. desktop/native/fonts/packages가 같으므로 성공한 네 쌍을 재사용했다. 최종 ISO SHA256 `3b742833ad734112897a95e2921f27161808a0eeff6e6a12ae281e0d5834a764`, 재사용 조립 47658440798 PASS.

| 최종 설치 프로필 | RAM MiB | PSS MiB | 잠금 프로세스 합계 PSS KiB | 실제 설치/로그인/오인증 거부/정상 인증/자동 잠금/절전·화면 복귀/복귀 인증 |
|---|---:|---:|---:|---|
| BIOS Dark1x, 표준 VGA 1280×800 | 375.79 | 319.93 | 18,868 | PASS |
| UEFI Light2x, 표준 VGA 1920×1200 / VRAM32MiB | 431.73 | 358.27 | 13,414 | PASS (종료도 PASS) |

최종 설치 사용량 2.813/2.826GiB, 잠금 ELF 161,944 bytes. 표준 VGA 설치 수치를 아래 VirtIO Live 비교와 섞어 경량화 효과로 계산하지 않는다. 잠금 PSS는 각각 단일 관측이다. VirtIO S3 화면 복귀 제한은 KNOWN_ISSUES.md에 유지한다.

[47652666538](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47652666538), KVM 2vCPU/2048MiB. 1x 1280×800, 2x 1920×1200. 각 행의 이전 Azure 1ebd33d와 Preview는 동일 잡/러너에서 순차 측정했다. 서로 다른 행은 러너가 다를 수 있다. 유휴 60초 후 3×10초 표본이며 실제 앱 실행/화면 수집은 측정 후 수행했다.

| 조건 | 이전 RAM MiB | Preview RAM MiB | 이전 PSS MiB | Preview PSS MiB | Preview CPU % |
|---|---:|---:|---:|---:|---:|
| Dark 1x | 425.43 | 405.07 | 340.56 | 315.29 | 0.067 |
| Light 1x | 427.54 | 404.15 | 342.25 | 319.86 | 0.067 |
| Dark 2x | 484.49 | 473.11 | 389.52 | 364.00 | 0.017 |
| Light 2x | 480.32 | 468.59 | 391.45 | 367.96 | 0.050 |

- 네 프로필 모두 system/user 실행 서비스 14/8. 기존 light-locker PSS 약 39~40MiB에서 xss-lock 약 0.9MiB로 교체됐으나 전체 차이는 글꼴/스타일/기본 앱 통합도 포함한다. 잠긴 동안만 실행되는 i3lock-color 및 정상 보조 자식 합계 PSS: BIOS Dark1x 18,771KiB, UEFI Light2x 13,390KiB(각 단일 관측). 실행 파일 161,944 bytes. 잠금 비용 표본을 유휴 전력으로 해석하지 않는다.
- 이전 784ca8c VirtIO 설치 3프로필 RAM BIOS Dark1x 378.00, UEFI Dark1x 381.17, UEFI Light2x 425.57MiB. 실제 ext4 사용량 2.81~2.83GiB이며 12GiB 일회용 디스크 조건이다.
- Live kernel+userspace(systemd-analyze) Dark1x/Light1x/Dark2x/Light2x 8.045/7.963/9.252/10.215초. 펌웨어·부트로더·화면 완성 시간과 다르다. 설치 VM 시작→greeter 관측 19.24/12.26/13.49초이며 실기기 부팅 10초 달성으로 주장하지 않는다.
- QTerminal 첫 창 140.95~286.31ms, 세 번 중 중앙값 61.73~86.09ms. PCManFM-Qt 첫 창 403.86~608.15ms, 중앙값 54.47~82.79ms. 캐시를 비우지 않은 첫 관측+warm 두 번이며 문서 내용 렌더링 시간은 아니다. 5개 Essentials의 실제 GUI 창 생성은 별도로 PASS.
- ISO 1,642,070,016 bytes(약 1.529GiB), 732패키지. 1.5GiB 지향값보다 약 30MiB 크지만 2GiB 단일 파일 한도 이내다. Phase3 691개 대비 43개 추가/2개 제거, 추가 패키지 Installed-Size 364.66MiB/제거 0.88MiB. Firefox ESR 본체 약 294.46MiB가 대부분이며 기본 앱 번역 5개 합계 약 6.06MiB다. 별도 글꼴 원본 7,291,064 bytes, 자체 ELF/스타일·파일시스템 비용은 이 패키지 합계에 포함되지 않는다.
- xset을 제공하는 Debian x11-xserver-utils의 Depends로 cpp 및 전처리기 의존성이 포함된다. 컴파일러/Qt SDK 혼입과 구분하며 공식 패키지 업데이트 경로를 유지한다. 지원 펌웨어·보안 패키지를 목표 용량만을 위해 제거하지 않았다.
- 게스트 CPU idle/interrupt/context-switch 자료는 원본 결과에 보존했다. 가상 CPU 및 단일 러너 표본으로 배터리 절감량을 주장하지 않는다. 최종 표준 VGA의 절전/화면 복귀와 인증은 별도 위 표에서 PASS이며 VirtIO S3 실패 이력은 그대로 유지한다.

## 이전 측정 이력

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

## Phase 3 동일 러너 비교

PASS — [실행 47602702682](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47602702682), ISO·검증 소스 `2539daf`. 전체 build/paired(bios)/paired(uefi)/report 성공.
Phase 2·3 각각 BIOS/UEFI Live 및 실제 설치·ISO 없는 부팅·비밀번호 로그인·한글 입력·네트워크/가상 오디오 모두 PASS(총 8 프로필).
후보 설치 BIOS/UEFI 141/144초. 경량 하드웨어 분기 테스트와 ShellCheck/Python 검사 PASS.

ISO 1,437,204,480 bytes(1.339 GiB)로 크기 차이 0, SHA-256 `8bde91058377546c9f719ed8281865912c47aa7673529fc764021704406af4d7`.
패키지 691개, 추가/제거/버전 변경 모두 0. CI 계정·preseed·측정 실행 파일 혼입 방지 PASS. ISO는 한 번만 빌드했다.

| 버전/모드 | 펌웨어 | RAM MiB | PSS MiB | CPU % | 게스트 idle-exit/s | 세션 준비 s | QTerminal ms | PCManFM ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| phase2/installed | bios | 420.73 | 344.27 | 0.000 | 33.40 | 13.37 | 62.06 | 57.03 |
| phase2/installed | uefi | 411.85 | 347.40 | 0.033 | 34.23 | 14.17 | 57.64 | 56.18 |
| phase2/live | bios | 443.83 | 353.28 | 0.050 | 32.53 | 14.53 | 56.92 | 54.42 |
| phase2/live | uefi | 454.22 | 350.89 | 0.017 | 31.23 | 13.99 | 57.08 | 51.93 |
| phase3/installed | bios | 413.10 | 340.22 | 0.017 | 33.00 | 12.56 | 55.85 | 52.89 |
| phase3/installed | uefi | 416.54 | 340.21 | 0.050 | 34.43 | 14.35 | 57.53 | 53.87 |
| phase3/live | bios | 447.17 | 349.84 | 0.033 | 30.87 | 14.69 | 64.34 | 52.60 |
| phase3/live | uefi | 451.46 | 348.86 | 0.000 | 30.57 | 14.01 | 61.93 | 54.91 |

두 펌웨어 잡 모두 Intel Xeon 6975P-C 노출. 펌웨어별 동일 러너/동일 CPU 모델을 확인했다.
서비스 수는 모든 프로필에서 시스템/사용자 14/9로 같다. 상주 서비스·앱을 추가하지 않았다.
Idle-exit는 2개 가상 CPU의 합계, 별도 3×10초 평균이며 모든 trace overrun/commit overrun은 0이다. 하드웨어 전력 측정이 아니다.
앱 값은 3회 관측 중앙값, 10ms 간격 EWMH 창 감시의 지표다. 첫 관측과 warm 실행을 포함하고 캐시를 강제 삭제하지 않았다.

설치된 후보 루트 df 사용량 BIOS/UEFI 2,530,267,136 / 2,544,558,080 bytes(ESP/swap 제외, CI fixture 포함).
커널+userspace의 systemd-analyze 값은 BIOS 3.410→3.233초, UEFI 3.269→3.247초. 실제 게스트 세션 준비와 다른 지표다.
호스트 VM 시작부터 greeter 관측은 BIOS 15.01→14.01초, UEFI 12.00→12.01초. 설치 후 전체 CI 172.9초에는 안정화/측정이 포함되어 부팅 시간이 아니다.

설치 PSS는 BIOS -4.04 MiB, UEFI -7.20 MiB로 관측됐다. RAM은 BIOS -7.62 MiB, UEFI +4.68 MiB이며 CPU 차이도 ±0.02%p 수준이다.
Wakeup/부팅/앱 시간은 방향이 섞이고 차이가 작다. 단일 부팅 쌍으로 속도·전력 개선을 확정하지 않는다.
이번에 유지하는 효과는 배터리 없는 새 세션의 불필요한 경고·첫 실행 알림 제거와 빈 패널 drop-target 정리다. 실제 전후 화면에서 확인했고 기능 회귀나 상주 비용 증가는 없었다.
패키지·서비스 제거 후보는 의존성·장치 호환성·잠금/권한/입력/볼륨 기능 비용을 검토했으나 현재 안전하게 제거할 근거가 부족해 유지했다. 효과 없는 공격적 경량화는 적용하지 않았다.

실제 실행 시스템 서비스는 cron, dbus, tty1/serial getty, LightDM, NetworkManager, polkit, journal/logind/udev, UDisks, UPower, user manager, wpa_supplicant다(CI 유닛 제외 14개).
cron은 유지보수, getty는 복구/진단, UPower는 전원 장치, 나머지는 인증/장치/입력/연결/볼륨 경계에 필요하다.
XDG autostart 선언은 CI 항목 제외 12개이며 LXQt 데스크톱/단축키/알림/패널/polkit/전원/runner, im-launch, light-locker, nm-tray, xdg-user-dirs 및 xscreensaver 선언이다.
im-launch 환경 검사와 xdg-user-dirs는 일회성 작업이다. xscreensaver 패키지/프로세스는 없으며 선언 존재를 중복 실행 서비스로 세지 않는다. 실제 잠금은 light-locker를 유지한다.
원본 서비스/자동 시작/의존성 그래프는 Actions 아티팩트, 재사용 가능한 요약 수치는 `.ci/phase3-results.json`에 보존한다.

상세 측정/복구/후속 조건은 [PHASE3_OPTIMIZATION.md](docs/PHASE3_OPTIMIZATION.md) 참조.


## 2026-12-06 재개 점검: 기능 증거 보존 / 디자인 재설계

- Phase 4A: PASS (읽기 전용 Linux VM 및 fixture). 실제 AMD/Lenovo/배터리는 NOT TESTED, 전력 정책 변경 없음.
- 기존 Azure: 기능 PASS, 디자인 FAIL(총괄 검토). 단순 테마를 제품 완성으로 판단하지 않는다.
- 원본 47611203717은 모든 VM 잡 PASS, 보고서 범위 오류로 전체 FAIL이라는 이력을 유지한다. 수정된 보고서와 cold Light 검사는 47614761040 전체 PASS. 원본 ISO 재빌드·설치 반복 없음.
- Cold Light BIOS/UEFI RAM 437.13/422.37 MiB, PSS 342.88/343.10 MiB, 서비스 14/9. Hot-switch PSS 증가가 최초 로그인에서는 재현되지 않았다. 캐시 원인 확정은 아님; 로그인 전 구성과 전환 직후 측정을 구분한다.
- 기존 2x(1920×1200) Dark/Light RAM 522.14/526.37 MiB: 500 MiB 목표 FAIL. 1x와 다른 화면 조건이며, 같은 2x 기준선 비교 및 개선 필요.
- Phase 5A: 토큰·풍류 추상 로고 후보·여러 색상 아이콘과 비교 시트. Phase 5B: 상단 상태 표시줄/하단 중앙 앱 패널, 기본 위젯·인증·실제 부팅 UI와 화면 검증.
- 기능/디자인 상태를 분리하고 디자인 총괄 승인 전 PR #4 병합 및 Phase 6 진행 보류. 원본 기능 기준선 .ci/azure-functional-results.json, cold Light .ci/azure-cold-light.json 보존.
- VM 화면은 실제 결과로만 제출한다. 미구현·미검증 항목은 별도 표기한다. 상주 서비스 추가 금지, 실기기 전력 최적화는 Alpha 이후 별도.

## 2026-12-07 그래픽 기반 비교

[47682408982](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47682408982), e6fb37c 기존 ISO 1회 설치 + 후보별 overlay/cold boot, 2vCPU/4GiB/BIOS/표준 VGA/1280×800/Dark1x. 동일 앱 준비 후 60초 대기와 3×10초 측정. 실제 렌더러는 모두 llvmpipe/Mesa 소프트웨어이며 물리 GPU 전력 결과가 아니다.

| 구성 | RAM MiB | PSS MiB | CPU % | 추가 Installed-Size MiB | 추가 패키지 |
|---|---:|---:|---:|---:|---:|
| LXQt/Openbox |481.13|318.19|0.0834|3.23|4|
| LXQt/Openbox/Picom |584.87|453.49|0.0667|73.88|33|
| LXQt/KWin |608.79|495.11|0.1003|129.86|99|
| 최소 Plasma/KWin |1074.94|998.43|0.0670|936.08|413|

추가 비용에는 공통 측정 도구 mesa-utils가 포함된다. Plasma 실험 디스크에는 실행되지 않는 기존 LXQt 패키지가 남으므로 최종 단일 DE ISO 비용이 아니다. 후보의 기존 패키지 버전 변경은 0개다. CPU 차이는 짧은 idle 표본의 작은 수치이며 성능/에너지 우열을 뜻하지 않는다. 선택은 RAM만이 아닌 UI 일관성·실사용 기능·유지보수성을 함께 반영한다. 자세한 고정 수치는 .ci/desktop-comparison.json. 앱 창 생성 중앙값 QTerminal/PCManFM ms: 기존 90.98/89.93, Picom 232.01/155.13, LXQtKWin 162.55/140.15, Plasma 216.28/245.98. 컨텐츠 렌더 완료 시간이 아닌 첫 실행+2 warm의 EWMH 관리 창 생성 시간이다.

같은 비교의 게스트 커널 trace 평균(3×10초):

| 구성 | idle exit/s | IRQ/s | context switch/s |
|---|---:|---:|---:|
| baseline | 51.4 | 53.73 | 46.33 |
| picom | 53.63 | 55.77 | 49.97 |
| kwin | 169.3 | 171.73 | 210.43 |
| plasma | 207.36 | 210.4 | 251.76 |

모든 샘플의 trace overrun은 0이다. KWin의 게스트 이벤트 수 증가를 보존하며 낮은 평균 CPU 사용률을 전력 동등성으로 해석하지 않는다. 이는 가상 CPU의 idle exit이며 물리 CPU wakeup/Wh 측정이 아니다. Eco/Lite 화면 효과와 실제 에너지 영향은 구분해서 검증한다.

## 2026-12-07 단일 Plasma 통합 이미지

47698073169 / ae9da1a: ISO 1,979,711,488 bytes (약 1.844GiB), 1159패키지, dpkg Installed-Size 3.378GiB. 실제 설치 파일시스템 사용량 BIOS 4,074,098,688 / UEFI 4,088,696,832 bytes. 기존 6b20d05 이미지 대비 KWrite/Kate 공유 의존성 6추가·FeatherPad 2제거, 순증 4패키지/33.38MiB이며 기존 패키지 버전 변경은 0개다. ISO 차이 11.06MiB에는 4K 배경 등 같은 배치 변경도 포함되므로 편집기 단독 비용이 아니다.

동일 2vCPU/4GiB/UEFI/VirtIO Live cold 조건의 LXQt e6 기준선/Plasma 후보 비교:

| 화면 | RAM MiB 이전→후 | PSS MiB 이전→후 | CPU % 이전→후 | 서비스 sys/user 이전→후 |
|---|---:|---:|---:|---|
| Dark1x |503.04→1170.43|317.16→1043.31|0.0167→0.0669|14/8→14/28|
| Light1x |495.88→1189.29|321.32→1049.26|0→0.0669|14/8→14/28|
| Dark2x |553.04→1292.44|366.67→1147.72|0.0167→0.0836|14/8→14/28|
| Light2x |569.02→1298.20|379.72→1153.58|0.0334→0.0335|14/8→14/28|

후보의 네 화면·설정·입력 검사는 PASS다. Dark1x/Light2x 전체 잡 FAIL은 이전 LXQt Firefox 창 감지에 한정되며 해당 FAIL을 유지한다. 위 유휴 표본은 이후 앱 검사 실패와 별도로 수집됐고 새 인증/S3 성공을 의미하지 않는다. 1x=1280×800/2x=1920×1200, 가상 GPU 조건으로 실기기 에너지·자원 비용과 구분한다. 설치 BIOS idle RAM/PSS 1115.54/1052.05MiB, CPU0.0838%, sys/user14/27. 절대 수치 제한 대신 이 증가 비용과 표준 데스크톱 기능·유지보수성을 함께 평가한다.

230967a/47703326518: stock UPower 추가는2패키지(upower321KiB/libupower-glib3 167KiB), 기존 패키지 버전 변경0개다. 실제 idle upowerd PSS BIOS2303KiB/UEFI2317KiB, 시스템 서비스15(기존14)/사용자27. 이 프로세스 비용과 실기기 에너지 효과는 구분한다. 같은 러너2vCPU/4GiB/stdVGA 설치에서 BIOS Dark1x RAM1116.80/PSS1056.15MiB/CPU0.1339%, UEFI Light2x1187.89/1122.15MiB/0.1171%. 설치 사용량4,074,897,408/4,089,159,680bytes. systemd kernel+userspace4.939/5.595초는 로그인·그리터 진입 시간과 별개다. QTerminal/PCManFM EWMH 창 생성 중앙값 BIOS201.79/221.80ms, UEFI236.45/263.34ms(first+2warm; 내용 렌더 완료 아님). 호스트 CPU는 AMD EPYC9V74이며 앞선 다른 호스트 실행과 작은 차이를 순수 UPower 인과 효과로 비교하지 않는다.

최종 b435 ISO BIOS47709135924(2vCPU/4GiB/표준VGA/Dark1x/KVM/INTEL(R) XEON(R) PLATINUM 8573C): idle RAM1122.67MiB/PSS1043.16MiB/CPU0.0837%, 서비스15/27, 설치 사용량4,074,864,640bytes. systemd kernel+userspace4.649초, 실제 그리터 관찰17.33초는 서로 다른 지표다. UEFI47707076761 Light2x는 RAM1212.73/PSS1139.19MiB/CPU0.1004%, 서비스15/27, 설치4,089,143,296bytes. 서로 다른 호스트·배율의 수치를 직접적인 최적화 전후 비교로 사용하지 않는다. 같은 조건 paired 비교는 위47698073169 표를 따른다.

## PR8 47719520739 — 동일 Plasma 기준선 대비

같은 Ubuntu KVM 잡에서 b435 기준선과4b06eff 후보를 순차 cold Live 부팅했다. 2vCPU/4GiB/UEFI/VirtIO/llvmpipe, 1x1280×800·2x1920×1200, 동일 앱 준비/idle 절차. 두 visual 잡 PASS이며 실제 도크 중복 해소를 확인했다.

| 화면 | RAM MiB 이전→후 | PSS MiB 이전→후 | CPU % 이전→후 | 서비스 sys/user |
|---|---:|---:|---:|---|
| Dark1x |1195.19→1181.33|1049.07→1046.18|0.0501→0.0501|15/28→15/28|
| Light2x |1300.22→1287.67|1164.33→1159.31|0.0335→0.1005|15/28→15/28|

이는 기본 Balanced 화면의 비용으로 Lite 효과가 아니다. 짧은 CPU 표본 차이나 작은 RAM/PSS 차이를 에너지·성능 개선으로 단정하지 않는다. 1161패키지 manifest 바이트 동일, ISO는1,977,745,408→1,977,810,944bytes(+64KiB). Lite 순환 중 복원 보호 거부(BIOS), 추가 측정30초의 예산 누락으로 전체 결과 미완료(UEFI)는 FAIL로 보존한다. 순 Lite 절감량은 아직 NOT TESTED다. 기존 b435 BIOS 설치 PSS 상위는 plasmashell255.19MiB, KWin149.33, kded59.12, Xorg51.57, portal50.18, globalaccel49.58이며 gmenu29.60MiB를 종료 순절감량으로 계산하지 않는다. 필수 인증/입력/전원/포털 구성 요소는 유지한다. 원본 결과 해시 및 수치는 .ci/plasma-polish-validation.json.

## PR8 최종3abaece — 47725023673 설치 PASS

표준VGA/KVM/2vCPU/4GiB. 두 잡의 호스트/배율이 달라 서로의 성능 우열을 뜻하지 않는다. 이전 기본 UI 비용 비교는47722726088의 같은 잡 b435→2b 결과: PSS Dark+0.27MiB/Light2x+11.21MiB, 서비스15/28 동일. 최종 후보의 설치 측정과 같은 세션 모드 비교는 별도다.

| 조건 | RAM MiB | 전체 PSS MiB | CPU % | 설치 GiB | sys/user 서비스 | greeter wall초 / systemd초 | QTerminal/Files 창 ms |
|---|---:|---:|---:|---:|---|---|---|
|bios Dark1x|1130.56|1052.16|0.1340|3.795|15/27|18.43 / 5.412|224.86/244.4|
|uefi Light2x|1212.11|1136.12|0.1171|3.809|15/27|14.71 / 5.543|232.92/261.13|

부팅 wall에는 펌웨어/GRUB/화면 감지가 포함되며 systemd와 다른 지표다. 앱 시간은 첫 관리 창 관측+2 warm 실행 중앙값으로 내용 렌더 완료 시간이 아니다.

| 같은 warm 세션 | Balanced 사용자 PSS MiB | Lite 사용자 PSS MiB | 순차이 MiB | RAM 사용량 차이 MiB | 사용자 서비스 |
|---|---:|---:|---:|---:|---|
|bios|1036.37|1028.86|-7.51|+0.22|28→27|
|uefi|1105.30|1093.10|-12.20|-1.50|28→27|

같은 선행 앱/해상도/배율/자원에서10초 안정화+5×1초 표본, worker/ps 자체 제외. gmenu PSS약30MiB를 순절감량으로 계산하지 않았다. 실제 미사용 중계기1개 종료/복귀와 사용자 PSS 감소는 관측했지만 총 RAM 변화는 작고 실기기 에너지 효과는 NOT TESTED다. 현재 기본 메모리 비용의 큰 부분은 Plasma Shell/KWin/공통 Qt 세션 기능이다. 강제 삭제하지 않았다. 패키지 분석에서 Qt WebEngine core181.8MiB 및 data/bin은 plasma-nm의 필수 의존성이므로 네트워크 UI 유지를 위해 보존했다. Baloo/PackageKit은 필수 라이브러리/QML이며 별도 인덱서/패키지 관리 데몬은 없다. 폭넓은 펌웨어를 크기만으로 제거하지 않았다.


## 2026-12-12 UI 개선 후보
- [실행 48914405051](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48914405051), 소스1d05c34: Ubuntu24.04/Xvfb에서 수정 전0be095c 및 후보 설정 앱의 창 표시시간/PSS 비교 단계 PASS. 상세 로그 다운로드가 차단돼 실제 표본값은 미전사이며 성능 향상 또는 회귀 없음으로 결론내리지 않는다.
- Qt Files fixture의 Light/Dark 1x/2x 캡처와 설정 화면 3개 창 크기 캡처 단계 PASS. 이는 실제 파일 관리자 I/O나 전체 OS 자원·전력 벤치마크가 아니다. ISO/설치 크기·유휴 CPU/RAM·서비스·실기기 전력은 이 후보에서 NOT TESTED.

- 캡처 검토 정정: PNG 생성 단계 PASS와 시각 테마 검증을 분리한다. Files 다크 fixture는 FAIL이고 1x776×640/2x752×680으로 논리 작업영역이 달라 동일 조건 HiDPI 비교로 사용할 수 없다. 성능 표본값 및 실기기 전력 측정은 추가되지 않았다.

## GUI Polish — 같은 Debian SDK의 원본/후보 비교

2026-12-12 run48962858879 / source934adb374317f8bf046dc658eb6f73782bf60ff5. Debian13/Qt6.8.2/Xvfb/Openbox, 각 variant당5개의 새 프로세스 교차 실행, 기본 Qt 팔레트/warm filesystem. 원본1.0.11 패키지와 후보 ELF/style 비교. 창 매핑 시간이며 내용 준비 완료가 아니다. observer 미주입, PSS는 매핑 후1초.

| 지표 | 원본1.0.11 중앙값 | 후보 중앙값 | 차이 | 반복 수 | 해석 |
|---|---:|---:|---:|---:|---|
| Control 첫 창 매핑 ms |81.39|82.09|+0.70 (+0.86%)|각5|짧은 SDK 표본|
| PCManFM 첫 창 매핑 ms |210.07|208.96|-1.11 (-0.53%)|각5|짧은 SDK 표본|
| Control PSS KiB / MiB |40594 / 39.64|40820 / 39.86|+226KiB / +0.22MiB|각5|창 매핑 뒤1초|
| PCManFM PSS KiB / MiB |41286 / 40.32|39929 / 38.99|-1357KiB / -1.33MiB|각5|전체 OS 절감량 아님|
| 전체 세션 PSS / idle CPU / wakeup |NOT TESTED|NOT TESTED|—|0|전체 Kokage 세션 미실행|
| 전력 / 발열 / 팬 / ISO·설치 크기 |NOT TESTED|NOT TESTED|—|0|이번 UI 후보의 실기기/ISO 측정 없음|

raw `package/performance.csv`, 조건/집계 `package/performance.json`, Actions48962858879 로그. 초기 Ubuntu3표본의 약12% 매핑 지연 경고도 보존하며 SDK가 달라 이번 수치로 동일 조건의 해결률을 계산하지 않는다. 전체세션/전력 효과를 추정하지 않는다. 직접 PNG 검토는 저장 서버 차단으로 아직 BLOCKED다.

## 2026-12-12 · Lumen / Shizuku Preview

격리된 Qt 5.15.15 호환 경로에서 1148×650 논리 창, 1×와 2× 파일 창의 한글 필터·탭·선택·이미지 미리보기 확인. 정적 설정 20회 전환과 롤백 통과. 유휴 PSS, 시작 지연, 전력, ISO 증감은 미측정이다.

Debian 13 / Qt 6.8.2에서 fdbbf40의 실앱 시험을 완료했다. PCManFM-Qt는 1×와 2× 각각에서 새 테마 20회 전환 시 두 탭, 선택, 화면 영역과 텍스트 검사를 통과했다. 별도 미리보기 창의 폴더 SVG 렌더링 누락을 발견해 플러그인 의존성과 렌더링 회귀 검사를 추가했다. [실험 기록](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48987183223)

## 2026-12-13 · 사용자 보고, 1× 설치 VM

이전 33f776f 후보의 기준선 / Studio Azure / Studio Lumen 순서로 유휴 세션 PSS는 429.8 / 434.5 / 480.4 MiB, 설정 첫 표시 중앙값은 124.21 / 165.98 / 152.21 ms다. 원본 Windows 로그를 이 환경에서 재분석하지 않았다. 같은 패키지에서 배경만 교차 고정한 뒤 각 프로세스의 PSS를 비교할 필요가 있다.

## 1.0.17 팬 보조
Debian 13 임시 sysfs 모의 시험 10개 PASS. 팬 보조 서비스 기본 비활성. 설치 용량·ISO·유휴 PSS·전력·팬 소음과 실제 온도는 NOT TESTED.


## 2026-12-28 — A1502 Firefox 영상 최적화 (1.0.18)
- MacBookPro12,1 + 단일 Intel Iris 6100(8086:162b), VA-API H.264 VLD 확인 시에만 지원되지 않는 VP9 MediaSource와 AV1을 기본값으로 제한합니다. 최신 GPU, 다중 GPU, 탐지 실패, H.264 미확인 시 변경하지 않습니다.
- 잠금 없는 기본값만 사용: 기존 사용자값, 프로필·확장·정책·보안 및 CPU/팬 설정을 수정하지 않습니다. 부팅 시 1회 검사, 지속 프로세스 없음. `/etc/kokage/disable-firefox-video-optimization` 파일로 전체 기능을 끄고 재부팅하거나 Firefox about:config에서 사용자값으로 재정의할 수 있습니다. 패키지 롤백으로 관리 링크도 제거됩니다.
- Fixture 6개 PASS(로컬 Python 3.12). 실제 하드웨어 디코딩·온도·팬·프레임 손실·ISO/설치 용량 및 유휴 전력 비교는 NOT TESTED; update/CI 상태는 Actions에서 확인해야 합니다. 실기기에서 동일 스트림·해상도·전원 모드의 평균/최대 온도와 프레임 손실을 비교합니다.
