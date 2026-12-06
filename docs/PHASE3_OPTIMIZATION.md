# Phase 3 — 안정성 우선 측정 및 데스크톱 정리

## 기준선과 복구

Phase 2는 `phase2-baseline` 태그(main `8b4a900`)와 `.ci/phase2-baseline.json`에 고정한다.
ISO 소스 `8d681b6`, 검증 소스 `788bac8`, 검증 실행 `47600548071`을 구분한다.
개발 ISO는 1일, 진단 아티팩트는 3일 보존 정책이므로 태그가 ISO 파일의 영구 보존을 뜻하지 않는다.
ISO 만료 후에는 기준 레시피 재빌드와 새 패키지 버전/해시 기록이 필요하다.

## 후보 및 유지 판단

| 대상 | 판단 | 근거/복구 |
|---|---|---|
| 다양한 NIC/GPU 펌웨어·마이크로코드 | 유지 | 역의존성이 없는 대형 패키지도 장치 탐지 시 필요하다. 미사용 펌웨어는 상주 서비스가 아니며 범용 호환성과 보안 업데이트를 유지 |
| LLVM/Mesa | 유지 | X11/가상·실기기 그래픽 호환성. 강제 의존성 제거 금지 |
| Noto CJK/Fcitx5/Qt·GTK 입력 프런트엔드 | 유지 | 한글 표시·Qt/GTK 입력 요구사항 |
| Breeze/Qt 번역 데이터 | 유지 | 아이콘·한국어 설정. Qt 5 번역 데이터는 nm-tray-l10n의 필수 의존성으로 Qt 5 실행 라이브러리와 구분 |
| Ghostscript/URW 계열 | 유지 | Openbox→libobrender→imlib2→libspectre 의존성. 패키지 크기만으로 제거하지 않음 |
| LightDM/light-locker/polkit | 유지 | 인증·잠금·권한 경계. 보안 기능을 RAM 절약과 교환하지 않음 |
| NetworkManager/nm-tray/PipeWire/WirePlumber | 유지 | 실제 연결·오디오 회귀 검사 대상 |
| PCManFM/GVfs/UDisks | 유지 | 파일/볼륨/휴지통 등 실사용 기능 |
| LXQt runner·전원·알림·단축키 | 유지 | 응답성과 접근 경로. 비용은 측정하되 기능 상실을 피함 |
| 빈 quicklaunch 영역 | 제거 후보 | 앱을 끌어놓으라는 빈 패널 영역 제거. 새 사용자 panel.conf 기본값만 변경, 기존 사용자 배치 보존 |
| 배터리 없는 데스크톱의 초기 알림 | 개선 후보 | Xsession 시 최초 설정 파일이 없고 Battery 및 Lid Switch가 없을 때만 LXQt 초기값 생성. 전원 관리 프로세스는 유지 |

실제 manifest에서 큰 역의존성 leaf는 firmware-netronome 143,940 KiB, firmware-iwlwifi 114,123 KiB, firmware-atheros 97,239 KiB 등이다. Bash·sudo·locales도 leaf에 나타나므로 역의존성 부재를 미사용 판정으로 쓰지 않는다. 하드웨어별 선택 이미지는 실제 장치 목록과 복구 테스트를 확보한 뒤 별도 검토한다.
현재 후보는 패키지/서비스를 억지로 줄이지 않는다. 사용하지 않는 프린터/중복 오디오/중복 입력기 등은 Phase 2에서 이미 배제했다.
원래 설정으로 돌아가려면 새 기본 panel.conf 및 Xsession 파일을 제거한다. 이미 생성된 사용자 전원 설정은 LXQt 전원 설정에서 바꿀 수 있다.
배터리/덮개가 있는 장치는 업스트림 최초 탐지 경로를 유지한다. 데스크톱에서 생성한 사용자 프로필을 노트북으로 옮기는 경우 배터리/덮개 감시를 설정에서 다시 확인해야 한다.
설정 파일 권한 0600, 기존 사용자 설정 보존, Battery/Lid 존재 분기는 별도 회귀 검사한다.

설정 키는 설치 버전과 같은 [LXQt 2.1 설정 구현](https://github.com/lxqt/lxqt-powermanagement/blob/2.1.0/config/powermanagementsettings.cpp)과
[초기 탐지·알림 구현](https://github.com/lxqt/lxqt-powermanagement/blob/2.1.0/src/powermanagementd.cpp)을 확인했다.
패널은 [업스트림 2.1.4 기본 구성](https://github.com/lxqt/lxqt-panel/blob/2.1.4/panel/resources/panel.conf)의 플러그인을 사용한다.

## 측정 조건

GitHub 표준 Ubuntu 24.04 러너, 펌웨어별 한 잡에서 Phase 2→Phase 3 순차 실행. 같은 CPU 모델/KVM/2 vCPU/2048 MiB/가상 그래픽·NIC·오디오 조건이다.
BIOS/UEFI 각각 Live와 새 폐기용 12 GiB 디스크 설치를 검사한다. ISO 없는 부팅, 실제 계정명/비밀번호 로그인, 일반 UID 한국어 입력/표시, 네트워크/오디오 검사를 유지한다.
같은 CI fixture를 두 ISO에 사용하며 CI 계정/자동 파티션/측정 도구는 배포 ISO에 넣지 않는다.

- RAM/PSS/CPU: 앱 검사 후 60초 안정화, 10초씩 3표본. RAM=MemTotal-MemAvailable. PSS 측정 프로세스 제외. 공통 CI 환경은 양쪽에 동일하게 존재한다.
- CPU Wakeup: idle 측정 이후 별도 tracefs instance의 power:cpu_idle exit를 수집한다. 이벤트가 없으면 미지원으로 기록하고 0 wakeup으로 해석하지 않는다. interrupt/context-switch rate는 별도 대체 지표이며 물리 CPU Wakeup·전력이 아니다. trace 통계의 overrun도 기록한다.
- 부팅: systemd-analyze/critical-chain, 게스트 kernel uptime에서 Openbox·패널·PCManFM 준비 시점, 설치 후 greeter의 호스트 관측 시간을 구분한다. 전체 자동 검증 소요시간을 부팅 시간으로 쓰지 않는다.
- 앱: QTerminal/PCManFM의 새 EWMH 창이 관리될 때까지 3회 관측. 첫 관측+2회 warm 실행이며 캐시를 강제 삭제하지 않는다. 창 생성까지의 시간이므로 콘텐츠 완전 렌더링 지표와 다르다. 정상 WM_DELETE_WINDOW로 닫은 후 재측정한다.
- 의존성: dpkg의 Depends/Pre-Depends/Recommends/Installed-Size와 실제 설치 manifest. 설치된 대안 의존성 그래프 및 역의존성을 제공하고 가상/미해결 의존성을 별도 표시한다. 공유 의존성을 중복 합산하지 않는다.
- 서비스/자동 시작: systemd 실행/활성 유닛과 타이머, 시스템 및 사용자 XDG autostart의 Exec/Hidden/OnlyShowIn 및 LXQt module 여부. 선언된 항목 수와 실제 실행 서비스 수를 구분한다.

한 번의 부팅 쌍과 짧은 표본은 작은 차이의 통계적 개선을 증명하지 않는다. 화면 정리 효과와 기능 회귀를 확인하고 유의미한 자원 악화가 있으면 원인을 조사하거나 변경을 철회한다.

## 검증 결과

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


## 다음 단계로 넘길 조건

AMD 노트북 단계는 실제 커널/펌웨어/장치 지원, 밝기·주사율·전원·배터리 건강도·네트워크 조건을 기록한 후 소비전력/Wh·CPU idle/wakeup·부하 완료 시간·절전/복귀를 측정한다.
VM의 낮은 RAM/CPU 수치로 배터리 효율을 주장하지 않는다. EPP/ASPM/절전 옵션은 한 항목씩 비교하고 네트워크·NVMe·오디오 회귀 및 복구 경로를 확보한다.
실기기 설치/파티션 변경과 로컬 추가 가상화 도구는 별도 사용자 승인이 필요하다.
Azure는 현재 업스트림 LXQt 설정 경계에 색상/아이콘/글꼴을 적용하고 전후 비용, 한글, Qt/GTK 대비, HiDPI를 재검증한다. 전원 최적화와 테마 효과를 섞지 않는다. 자체 앱·상주 테마 데몬은 추가하지 않는다.
