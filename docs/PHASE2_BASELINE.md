# Phase 2 minimal desktop

## 구성 원칙

Debian 13 Stable 기본 커널과 LXQt 2/Openbox/X11을 유지한다. `lxqt-core`의 필수 의존성만 설치하고
추천 앱은 자동 설치하지 않는다. LightDM/GTK greeter는 Qt Quick 기반 로그인 구성보다 단순한
X11 기준선으로 선택했다. 네트워크는 NetworkManager와 Qt 6 nm-tray, 오디오는
PipeWire/Pulse 호환 계층/WirePlumber/pavucontrol-qt 한 조합만 제공한다.
프린터·모뎀·다른 네트워크 관리자·중복 PulseAudio/입력기·Qt 5 프런트엔드는 기본 탑재하지 않는다.

PCManFM-Qt, LXQt 설정, QTerminal, 잠금 기능, Polkit/로그인 세션, 한국어 번역과 Noto CJK,
Fcitx5 Hangul은 기능상 필요한 패키지로 명시한다. 파일 관리자는 일반 사용자 권한으로 실행한다.
전력 정책의 공격적 변경이나 자체 데스크톱 앱은 추가하지 않는다.

## 설정 확장 경계

- `config/package-lists/minimal.list.chroot`: 공통 기반.
- `config/package-lists/desktop.list.chroot`: 명시적 데스크톱 기능/번역/입력/오디오 목록.
- `config/includes.chroot/etc/skel`: 새 사용자의 창 관리자/입력기 기본값.
- LightDM, NetworkManager, fontconfig는 각 업스트림의 drop-in 설정을 사용한다.
- Azure는 기준선 검증 이후 Qt 스타일/아이콘/배경 리소스로 적용한다. LXQt/PCManFM-Qt를 포크하지 않는다.
- Essentials는 기존 앱 선정/설정 통합부터 진행하며 현재 단계에는 별도 앱 프레임워크가 없다.

## CI와 일반 ISO 분리

`scripts/ci`의 GUI 입력 probe, 자동 로그인 검증, 테스트 계정과 파티션 설정은 CI에서 만든
ISO 복사본 및 폐기용 디스크에만 삽입한다. 일반 rootfs/ISO에 테스트 계정, 알려진 테스트 암호,
`/kokage-ci`, 자동 설치 파일 및 검사 서비스가 없음을 빌드 중 검사한다.
Qt 테스트 프로그램은 Debian 빌더에서만 컴파일하며 컴파일러/개발 헤더를 OS에 넣지 않는다.

## 검증 및 측정 조건

표준 Ubuntu 24.04 러너, 기존 KVM 사용 가능 시 KVM(없으면 TCG), 2 vCPU/2048 MiB,
virtio 그래픽/네트워크 및 가상 HDA 출력 조건을 기록한다. BIOS/UEFI Live와 폐기 디스크 설치를 검사한다.
설치된 시스템에서는 greeter 화면에서 QMP 키 입력으로 일반 사용자 인증 후 LXQt 진입을 확인한다.
Qt 입력창에 실제 키를 전달해 Fcitx5의 `한글` 결과와 한국어 글꼴 지원을 확인하고 실제 화면을 캡처한다.
NetworkManager 연결/게이트웨이/DNS 및 가상 PipeWire 출력 경로를 검사한다.

같은 Phase 1 ISO와 Phase 2에 같은 VM 자원을 사용해 60초 안정화 후 10초씩 3회 측정한다.
전체 사용자 공간 PSS 합, MemAvailable, /proc/stat CPU 비율, 시스템/사용자 서비스 수를 수집한다.
검사 프로세스 PSS 및 검사 서비스는 제외한다. 설치 rootfs df 사용량은 별도로 기록하며
ESP/swap을 포함한 전체 디스크 점유량과 구분한다. 패키지 목록/Installed-Size의 증가와 주요 PSS 원인을 비교한다.
이 수치는 VM 초기 기준선이며 실기기 전력·배터리·부팅 성능을 나타내지 않는다.

## 근거

- [Debian LXQt core 패키지](https://packages.debian.org/trixie/lxqt-core)
- [Fcitx5의 Debian im-config 설정](https://fcitx-im.org/wiki/Setup_Fcitx_5)
- [QEMU QMP 입력/화면 캡처 인터페이스](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html)
