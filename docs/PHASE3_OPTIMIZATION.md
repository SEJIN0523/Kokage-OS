# Phase 3 — 안정성 우선 측정 및 데스크톱 정리

## 기준선과 복구

Phase 2는 `phase2-baseline` 태그(main `8b4a900`)와 `.ci/phase2-baseline.json`에 고정한다.
ISO 소스 `8d681b6`, 검증 소스 `788bac8`, 검증 실행 `47600548071`을 구분한다.
개발 ISO는 1일, 진단 아티팩트는 3일 보존 정책이므로 태그가 ISO 파일의 영구 보존을 뜻하지 않는다.
ISO 만료 후에는 기준 레시피 재빌드와 새 패키지 버전/해시 기록이 필요하다.

## 후보 및 유지 판단

| 대상 | 판단 | 근거/복구 |
|---|---|---|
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

IMPLEMENTED — 실행 47602702682 진행 중. 실제 수치는 완료 후 이 문서와 BENCHMARKS.md에 기록한다.

## 다음 단계로 넘길 조건

AMD 노트북 단계는 실제 커널/펌웨어/장치 지원, 밝기·주사율·전원·배터리 건강도·네트워크 조건을 기록한 후 소비전력/Wh·CPU idle/wakeup·부하 완료 시간·절전/복귀를 측정한다.
VM의 낮은 RAM/CPU 수치로 배터리 효율을 주장하지 않는다. EPP/ASPM/절전 옵션은 한 항목씩 비교하고 네트워크·NVMe·오디오 회귀 및 복구 경로를 확보한다.
실기기 설치/파티션 변경과 로컬 추가 가상화 도구는 별도 사용자 승인이 필요하다.
Azure는 현재 업스트림 LXQt 설정 경계에 색상/아이콘/글꼴을 적용하고 전후 비용, 한글, Qt/GTK 대비, HiDPI를 재검증한다. 전원 최적화와 테마 효과를 섞지 않는다. 자체 앱·상주 테마 데몬은 추가하지 않는다.
