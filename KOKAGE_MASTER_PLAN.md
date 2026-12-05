# Kokage OS — Master Plan

## 1. 목표
현대 노트북에 최적화된 독립 Debian 기반 데스크톱 OS. 구형 PC 구제보다 낮은 유휴 자원 소비, 배터리 효율, 빠른 반응, 세련된 한국어 UI를 추구한다. 기존 Hiyori OS와 별개로 개발한다. Kokage는 가칭 브랜드이며 공개 배포 전 명칭 충돌과 권리를 확인하고 타인의 캐릭터/로고/이미지는 사용하지 않는다.

## 2. 대상 및 기술
최우선: Lenovo IdeaPad Slim 3 15AHP10 OLED, Ryzen 5 8640HS, Radeon 760M, DDR5, NVMe, UEFI. 실제 기기 특성은 진단으로 확인한다. 8600G/8700G 등 일반 amd64 PC도 호환성 검토.
- Debian 13 Stable minimal, amd64, systemd, APT, live-build, ext4 기본.
- LXQt + Openbox/X11 우선 비교 기준; Wayland, SDDM/LightDM 및 Calamares는 안정성, 효율, 의존성을 비교해 선택.
- NetworkManager, PipeWire, PCManFM-Qt, QTerminal, Fcitx5 Hangul, 한/영 입력, 한국어/영어, 적법한 글꼴.
- 기본 앱: 브라우저, 파일 관리자, 터미널, 편집기, 이미지/PDF 뷰어, 압축, 계산기, 스크린샷 및 업데이트. 최소 기준선 이후 추가하며 대형 오피스/Flatpak은 선택 설치.
- C++/Qt 및 기존 시스템 인터페이스 우선. Electron 및 상시 인덱싱/폴링 지양. 펌웨어와 보안 업데이트를 누락하지 않는다.

## 3. 목표 지표 (실측 아님)
ISO <=1.5GiB 지향, 단일 GitHub Release 파일 <2GiB; 설치 <=5GiB, 유휴 RAM <=500MiB (350~450MiB 도전), 평균 유휴 CPU <1%, OS 부팅 <=10초 지향, 자체 상시 서비스 RAM <=30MiB, 권장 RAM 4GiB. 목표는 실측과 호환성을 근거로 조정 가능.
동일 조건에서 ISO/설치 크기, available/PSS, CPU, 부팅(systemd-analyze), 유휴 전력, 웹/영상 1시간, 절전 8시간, 앱 실행 시간 기록. 밝기/주사율/네트워크/전원 정책/커널/버전/측정 반복 수를 기록. 캐시를 낭비로 오인하지 않는다. Hiyori 또는 순정 Debian과 비교는 동일 하드웨어에서만 결론을 낸다.

## 4. 전력 및 하드웨어
amd-pstate/EPP, CPU idle, GPU DPM, 영상 VA-API, NVMe APST, PCIe ASPM, USB autosuspend, Wi-Fi/Bluetooth 절전, 주사율, zram, 덮개 동작, suspend/resume, AC/배터리 정책을 조사한다. Eco/Balanced/Performance를 제공하되 TLP와 power-profiles-daemon 등의 중복 정책을 금지. 충전 제한은 제조사 지원 시만 노출하고 미지원 정보는 명시. 공격적 튜닝은 선택화 및 복구 가능하게 한다. 네트워크/저장장치/절전 안정성 우선.

## 5. UI
절제된 미니멀리즘, 일관된 아이콘/글꼴/여백, HiDPI 및 한글 가독성, 로그인/부팅/설치/패널/알림/설정 통일. Komorebi(밝음), Night Grove(어두움) 가칭. OLED 보호: 검정 배경, 패널 자동 숨김 옵션, 화면 어둡게/끄기, 자동 테마 선택. 번인 완전 방지 주장 금지. 불필요한 블러/애니메이션 배제.

## 6. 선택 기능 (기준선 확보 후)
- Control Center: 기존 설정 통합, 전력 모드/테마/입력/업데이트.
- Hardware Center: CPU/GPU/RAM/SSD/무선랜/온도/드라이버 확인.
- Battery: 설계/최대 충전 용량, 건강도, 실제 사이클, 방전 전력, 잔여 시간, 지원 시 충전 제한. 측정/추정 구분.
- Diagnostics: 서비스 실패, 장치/영상 가속/절전 확인 및 민감정보 제거 보고서.
- Storage: 내 컴퓨터 형태 드라이브/USB/남은 공간/안전 제거.
- Quick Search: 앱/설정/계산/필요시 파일 검색, 상시 인덱싱 없음.
- System Widget: 선택 활성화, 낮은 갱신 빈도.
- Quiet Mode: 저전력 정책과 조용한 환경, 성능 비용 명시.
- Efficiency Report 및 Compare: 자원 사용 원인 및 버전별 실측 비교.
기능은 기존 도구 확장 우선이며 자원 예산을 넘기면 선택화/철회한다.

## 7. 개발/배포 인프라
Public GitHub 및 로컬 Windows 개발. 소스 작성, Git 관리, GitHub CLI를 통한 브랜치/커밋/push/PR/Actions 실행·로그 분석은 로컬에서 수행한다. 소스와 빌드 레시피만 Git 관리. Actions 표준 Ubuntu 러너의 일회용 Debian chroot에서 공식 live-build로 격리 빌드하고 패키지 버전/로그/manifest/SHA-256을 기록한다. Linux 검증과 QEMU BIOS/UEFI 부팅도 Actions에서 수행한다. 설치(폐기 가능한 가상 디스크), 로그인/재부팅/네트워크 기본 검증은 단계별로 추가한다. KVM 미지원 시 소프트웨어 에뮬레이션 또는 명확한 BLOCKED 기록. 사용자 승인 없이 WSL2/Docker/VM/유료 서비스를 설치하지 않으며 기존 클라우드 연결 장애 및 Docker mount 권한 복구를 반복하지 않는다.
PR은 가벼운 검사 위주; 수동/주요 변경 ISO 빌드. 릴리스는 검증 상태를 명시하며 초기 버전은 prerelease. ISO/체크섬 배포, 복구/설치 안내, 라이선스 고지, 의존성 출처, 보안 업데이트 경로. GitHub 토큰 최소 권한, 배포 job에만 필요한 쓰기 권한. 실기기 설치 및 파티션 변경은 사용자 승인.

## 8. 단계
1. 초기 문서, 저장소 구조, 최소 Debian ISO 및 재현 가능한 CI.
2. LXQt 기본 데스크톱, UEFI/BIOS VM 설치 및 부팅 검증.
3. 기준선 측정, 패키지/서비스 최적화.
4. AMD 노트북 전력 및 실제 하드웨어 검증.
5. OLED/배터리 및 독립 디자인.
6. 비용 검증을 동반한 자체 유틸리티.
7. 실사용 회귀, 복구, 보안, 설치 안내, 공개 prerelease.
8. 안정 버전 및 유지보수.

## 9. 첫 작업
AGENTS.md를 읽고 기존 저장소를 확인한다. Phase 1의 구현과 테스트를 시작하고 최소 ISO를 실제 빌드할 수 있는 워크플로를 구성한다. 현재 환경에서 실행 불가능한 검증은 명시한다. 작업 후 PROJECT_STATUS.md 및 로그를 갱신하고 다음 작업을 구체화한다. 초기에는 기능과 테마를 과도하게 추가하지 않는다.
