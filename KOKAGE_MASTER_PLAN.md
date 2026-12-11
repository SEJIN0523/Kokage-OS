# Kokage OS — Master Plan

## 1. 목표
현대 노트북에 최적화된 독립 Debian 기반 데스크톱 OS. 구형 PC 구제보다 낮은 유휴 자원 소비, 배터리 효율, 빠른 반응, 세련된 한국어 UI를 추구한다. 기존 Hiyori OS와 별개로 개발한다. Kokage는 가칭 브랜드이며 공개 배포 전 명칭 충돌과 권리를 확인하고 타인의 캐릭터/로고/이미지는 사용하지 않는다.

## 2. 대상 및 기술
최우선: Lenovo IdeaPad Slim 3 15AHP10 OLED, Ryzen 5 8640HS, Radeon 760M, DDR5, NVMe, UEFI. 실제 기기 특성은 진단으로 확인한다. 8600G/8700G 등 일반 amd64 PC도 호환성 검토.
- 확정 기반: Debian 13 Stable minimal, amd64, systemd, APT, live-build, ext4 기본. Debian 기본 배포 커널(6.12 LTS 계열) 및 공식 안정판 Mesa/펌웨어로 기준선을 확보한다. 보안 업데이트는 유지한다. Backports는 호환성 문제 해결 또는 통제된 비교 실험에 한정하고, 실측 개선과 회귀 검증 후 채택한다. Arch/Fedora로의 기반 변경은 현 단계 범위에서 제외한다.
- LXQt + Openbox/X11 우선 비교 기준; Wayland, SDDM/LightDM 및 Calamares는 안정성, 효율, 의존성을 비교해 선택.
- NetworkManager, PipeWire, PCManFM-Qt, QTerminal, Fcitx5 Hangul, 한/영 입력, 한국어/영어, 적법한 글꼴.
- 기본 앱: 브라우저, 파일 관리자, 터미널, 편집기, 이미지/PDF 뷰어, 압축, 계산기, 스크린샷 및 업데이트. 최소 기준선 이후 추가하며 대형 오피스/Flatpak은 선택 설치.
- C++/Qt 및 기존 시스템 인터페이스 우선. Electron 및 상시 인덱싱/폴링 지양. 펌웨어와 보안 업데이트를 누락하지 않는다.

## 3. 목표 지표 (실측 아님)
ISO <=1.5GiB 지향, 단일 GitHub Release 파일 <2GiB; 설치 <=5GiB, 유휴 RAM <=500MiB (350~450MiB 도전), 평균 유휴 CPU <1%, OS 부팅 <=10초 지향, 자체 상시 서비스 RAM <=30MiB, 권장 RAM 4GiB. 목표는 실측과 호환성을 근거로 조정 가능.
동일 조건에서 ISO/설치 크기, available/PSS, CPU, 부팅(systemd-analyze), 유휴 전력, 웹/영상 1시간, 절전 8시간, 앱 실행 시간 기록. 밝기/주사율/네트워크/전원 정책/커널/버전/측정 반복 수를 기록. 캐시를 낭비로 오인하지 않는다. Hiyori 또는 순정 Debian과 비교는 동일 하드웨어에서만 결론을 낸다.

## 4. 전력 및 하드웨어
amd-pstate/EPP, CPU idle, GPU DPM, 영상 VA-API, NVMe APST, PCIe ASPM, USB autosuspend, Wi-Fi/Bluetooth 절전, 주사율, zram, 덮개 동작, suspend/resume, AC/배터리 정책을 조사한다. Eco/Balanced/Performance를 제공하되 TLP와 power-profiles-daemon 등의 중복 정책을 금지. 충전 제한은 제조사 지원 시만 노출하고 미지원 정보는 명시. 공격적 튜닝은 선택화 및 복구 가능하게 한다. 네트워크/저장장치/절전 안정성 우선.

### 4.1 노트북 전력 최적화 실행 순서
- 기존 기본값의 실기기 소비전력 및 작업 완료 시간부터 측정한다. 배터리 방전율, CPU wakeup 및 idle 상태를 우선 지표로 삼으며 RAM 절약을 배터리 개선의 대리 지표로 간주하지 않는다.
- 배터리 상태에서 OLED 다크 테마, 화면 밝기 및 지원 시 주사율 제어를 선택적으로 적용한다. AC 연결 시 사용자 설정을 복원한다. 색상 비교 실험과 동일 화면 조건의 OS 비교를 분리한다.
- ideapad_laptop 및 platform_profile, power_supply sysfs 지원을 실제 기기에서 조회한다. Lenovo conservation mode/충전 한도는 지원 범위 내에서만 제어한다. 모델별 모듈 옵션이나 PSR 비활성화는 증상과 근거가 있을 때만 적용한다.
- EPP power와 balance_power 등 지원되는 설정을 비교한다. 작업량, 응답성, 소비 에너지(Wh)를 함께 평가한다. VA-API는 실제 브라우저/코덱 가속 여부를 검증한다.
- 장치별 절전은 한 항목씩 적용하고 suspend/resume, Wi-Fi, USB, NVMe, 화면 깜빡임 회귀를 검사한다. 보안 업데이트를 무기한 지연하지 않는다.
- Kokage Power Engine은 기존 전력 관리 인터페이스를 활용하는 가벼운 정책 계층으로 발전시킨다. 이벤트 기반, 수동 재정의, 안전한 기본값과 복구를 우선한다. 앱 freezing 및 앱별 전력 추정은 실험 기능이며 기본 비활성화하고 다운로드, 알림, 오디오, 접근성, 백그라운드 필수 작업을 보호한다.
- 같은 8640HS 노트북에서 가능한 경우 Windows 11, Hiyori OS, 순정 Debian 13 LXQt, Kokage OS를 비교한다. 배터리 건강도, 화면 조건, 네트워크, 작업량 및 온도를 통제하고 VM과 실기기 결과를 구분한다.

## 5. UI
절제된 미니멀리즘, 일관된 아이콘/글꼴/여백, HiDPI 및 한글 가독성, 로그인/부팅/설치/패널/알림/설정 통일. 대표 테마는 Kokage Azure(가칭)로 지정한다. Azure Light 및 Azure Dark 두 변형을 제공한다. 기존 Komorebi/Night Grove는 별도 리소스 부담이 작을 때만 선택 테마로 검토한다. OLED 보호: 검정 배경, 패널 자동 숨김 옵션, 화면 어둡게/끄기, 자동 테마 선택. 번인 완전 방지 주장 금지. 불필요한 블러/애니메이션 배제.

### 5.1 Kokage Azure — 대표 테마
- 디자인 영감: 츠무기 코카게(紡木こかげ)의 공개 이미지 컬러 #5195E1(본인 방송 설명란: https://www.youtube.com/watch?v=OgBYjwZjR-A)와 네이비·하늘색·화이트의 조합. 공개 OS에는 독자적인 추상 색채와 그래픽만 사용하고 공식 캐릭터, 로고, 의상 문양, 음성 등 제3자 자산은 포함하지 않는다. 공식 협업/승인으로 오인시키지 않으며 명칭 및 권리 확인 원칙을 유지한다.
- 공통 브랜드 포인트 #5195E1, 연한 블루 #A8D0EF, 딥 네이비 #192B4B, 화이트 #FFFFFF. 아래 값은 자체 제안 팔레트이며 공식 캐릭터 색 지정 전체를 뜻하지 않는다.
- Azure Light: 창 배경 #F3F7FC, 표면 #FFFFFF, 본문 #192B4B, 보조 본문 #52647C, 테두리 #D7E3F0, 선택 배경 #DCEBFA, 일반 링크/채움 버튼 #245C9D(흰색 글자).
- Azure Dark: 창 배경 #0B1020, 표면 #141D30, 본문 #EAF2FC, 보조 본문 #A8B9D1, 테두리 #2B3B54, 선택 배경 #253D60, 링크/포커스 #82B9F4. 브랜드 블루의 채움 버튼은 충분히 어두운 글자 또는 대비를 확인한 별도 채움색을 사용한다.
- #5195E1은 로고/아이콘/강조/진행률 등 장식에 우선 활용하고 작은 글자 또는 흰색 글자가 얹히는 버튼에는 명도 대비를 검증한 변형을 사용한다. WCAG 2.2 AA 대비 목표(일반 본문 4.5:1, 큰 글자 및 필수 UI 요소 3:1)를 검증하고 색상만으로 상태를 구별하지 않는다.
- 원본 제작한 단순 추상 배경(새벽빛/그늘/물결), 통일된 폴더/패널/시스템 아이콘, 로그인/부팅/설치/기본 앱에 동일 디자인 토큰을 적용한다. 복잡한 블러·애니메이션·상시 테마 프로세스는 배제한다.
- AC에서는 사용자가 선택한 테마 유지, 배터리에서는 Azure Dark 자동 전환을 선택할 수 있게 한다. OLED 절전 효과는 실측한다. 수동 설정을 우선하고 전원 변경 시 안전하게 복원한다.
- 대표 테마는 최소 ISO 및 LXQt 기준선 검증 이후 적용한다. 테마 적용 전후 자원 증가량, HiDPI, 한글 가독성, Qt/GTK 앱 대비 및 시스템 아이콘 가시성을 검사한다.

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

## 6.1 Kokage Essentials — 경량 기본 앱 제품군
기본 앱은 OS의 핵심 사용자 경험으로 다룬다. 최소 시스템 기준선을 확보한 후 순차적으로 도입한다. 모든 앱을 처음부터 재작성하지 않는다. 기존 Debian/Qt 앱의 설정·테마·확장 또는 유지 가능한 업스트림 패치가 먼저이며, 자체 구현이 명확히 유리할 때만 독립 앱을 작성한다. 기존 라이선스/저작권 고지를 유지한다.

### Kokage Files (최우선)
- PCManFM-Qt/libfm-qt 기반의 테마 및 기능 확장을 우선 검토한다. 독자 셸이나 포크는 실측 및 유지보수 비용이 정당화될 때만 채택한다. LXQt 바탕화면 관리와 분리 가능한지 검증한다.
- 미니멀한 도구 모음, 뒤로/앞으로/상위 폴더, 편집 가능한 경로, 탭, 즐겨찾기, 홈/문서/다운로드/사진, 드라이브 및 USB 사이드바, 목록/아이콘 보기, 정렬, 상세 속성, 선택형 미리보기.
- '내 컴퓨터' 화면에 내부/외장 볼륨, 남은 용량, 마운트 상태, 안전한 제거를 표시한다. 관리자 권한이 필요한 작업은 시스템 권한 대화상자를 사용하며 파일 탐색기 전체를 root로 실행하지 않는다.
- 파일 복사·이동·이름 변경·휴지통·복원·충돌 처리·취소·오류 안내·한글 파일명·키보드 접근성을 검증한다. 삭제/덮어쓰기 동작과 심볼릭 링크/권한 경계는 특히 주의한다.
- 검색은 현재 폴더/선택 범위를 기본으로 하며 취소 가능하도록 구현한다. 썸네일 및 디렉터리 로딩은 비동기·지연 처리하고 대형 디렉터리, 느린 USB, 네트워크 볼륨에서 UI가 멈추지 않게 한다. 상시 인덱서 금지.
- 초기 기준은 PCManFM-Qt와 같은 기능의 작업을 비교하며 시작 시간, PSS, 디렉터리 로딩, 파일 작업 정확성, CPU wakeup 및 의존성 증가량을 기록한다.

### 기본 앱 후보 및 원칙
| 앱 | 우선 구현 방향 |
|---|---|
| Kokage Notes | FeatherPad 등 경량 Qt 편집기 활용, 검색/한글/인코딩/미저장 경고 |
| Kokage Photos | LXImage-Qt 등 기존 뷰어 활용, 확대/회전/이미지 탐색 |
| Kokage PDF | 경량 PDF 뷰어 후보를 비교해 선택, 안전한 업데이트 유지 |
| Kokage Terminal | QTerminal 활용, 탭/글꼴/테마 |
| Kokage Archive | LXQt 아카이브 도구 또는 검증된 기존 백엔드 활용, 경로 순회 방지 |
| Kokage Calculator | Qt 기반 단순 계산기, 필요하면 자체 구현 |
| Kokage Capture | 기존 경량 캡처 도구 활용, 영역/창/전체 화면 |
| Kokage Settings | LXQt 설정과 전력/배터리/디스플레이 관리의 일관된 진입점 |
| Kokage Software | APT 기반 설치/제거/업데이트 상태, 인증/서명 검증, 기존 검증된 도구 우선 |
| 웹 브라우저 | 보안 업데이트가 유지되는 Firefox ESR 등 공식 패키지 우선, 엔진 자체 제작 금지, 가속 검증 |
| 미디어 | 필요시 검증된 경량 플레이어 선택 제공, 코덱/라이선스 확인 |

위 명칭 및 후보는 가칭이며 실제 패키지 가용성과 라이선스는 Debian 13에서 확인한다. 단순 테마 적용을 자체 개발로 과장하지 않는다. 오피스, 이메일, 고급 편집, 게임 등은 선택 설치로 남긴다. 동일 기능의 중복 앱 기본 탑재를 피한다.

### 디자인 및 성능
- 공통 Qt 스타일, 아이콘, 간격, 한글 타이포그래피, 키보드 단축키, 라이트/다크, HiDPI, 접근성, 화면 크기 대응을 통일한다.
- 일반 앱은 필요할 때 실행하고 종료 시 잔류 서비스가 없도록 한다. Electron/중복 GUI 런타임/불필요한 daemon을 추가하지 않는다.
- 기능별 패키지 증가량, cold/warm 실행 시간, PSS, idle wakeup을 비교한다. 수치 목표는 기준선 측정 후 설정하고 회귀가 있으면 근거 기록 및 수정/선택화한다.
- 공통 디자인은 가능한 한 기존 Qt 스타일과 작은 공유 리소스로 구현한다. 앱별 대형 프레임워크를 만들지 않는다.
- 자체 코드에는 기능 테스트, 오류 처리, 키보드 조작 및 접근성 검증을 포함하고 파일 손실 위험이 있는 작업은 임시 테스트 디렉터리에서 검사한다.
- 순서: 최소 ISO → LXQt 기준선 → Files 및 공통 스타일 → 필수 앱 선정/통합 → 자체 유틸리티. 첫 ISO의 완성을 지연시키지 않는다.

## 7. 개발/배포 인프라
Public GitHub, Codex Local(Windows)에서 소스 작성 및 Git 관리, GitHub Actions에서 Linux ISO 빌드/검증을 우선한다. Codex Cloud는 선택 사항이다. WSL2/Docker/VM 등 추가 로컬 도구 설치는 필요성이 확인되면 사용자 승인 후 진행한다. 소스와 빌드 레시피만 Git 관리. Actions 표준 Linux 러너에서 Debian live-build 격리 빌드, 패키지 버전/로그/manifest/SHA-256 기록. 로컬 Debian VM으로 재현 가능하게 한다. Codex 환경이 privileged mount를 지원하지 않으면 Actions/VM 이용. QEMU BIOS/UEFI 부팅, 설치(폐기 가능한 가상 디스크), 로그인/재부팅/네트워크 기본 검증. KVM 미지원 시 소프트웨어 에뮬레이션 또는 명확한 BLOCKED 기록.
PR은 가벼운 검사 위주; 수동/주요 변경 ISO 빌드. 릴리스는 검증 상태를 명시하며 초기 버전은 prerelease. ISO/체크섬 배포, 복구/설치 안내, 라이선스 고지, 의존성 출처, 보안 업데이트 경로. GitHub 토큰 최소 권한, 배포 job에만 필요한 쓰기 권한. 실기기 설치 및 파티션 변경은 사용자 승인.

현재 Phase 1 구현은 표준 Ubuntu 24.04 러너의 일회용 Debian 13 chroot에서 공식 live-build를 실행한다. 로컬 가상화 도구 없이 BIOS/UEFI Live 부팅 및 폐기용 가상 디스크 설치를 검증한다. 초기에는 디자인/자체 기능을 추가하지 않고 정상 설치와 부팅을 우선한다.

## 8. 단계
1. 초기 문서, 저장소 구조, 최소 Debian ISO 및 재현 가능한 CI.
2. LXQt 기본 데스크톱, UEFI/BIOS VM 설치 및 부팅 검증.
3. 기준선 측정, 패키지/서비스 최적화.
4. AMD 노트북 전력 및 실제 하드웨어 검증.
5. OLED/배터리 및 독립 디자인.
6. Kokage Essentials: Files, 공통 스타일, 필수 앱 선정/통합 및 비용 검증을 동반한 자체 유틸리티.
7. 실사용 회귀, 복구, 보안, 설치 안내, 공개 prerelease.
8. 안정 버전 및 유지보수.

## 9. 첫 작업
AGENTS.md를 읽고 기존 저장소를 확인한다. Phase 1의 구현과 테스트를 시작하고 최소 ISO를 실제 빌드할 수 있는 워크플로를 구성한다. 현재 환경에서 실행 불가능한 검증은 명시한다. 작업 후 PROJECT_STATUS.md 및 로그를 갱신하고 다음 작업을 구체화한다. 초기에는 기능과 테마를 과도하게 추가하지 않는다.\n\n### 4.2 Intel MacBook low-heat profile\n- On Apple Intel MacBooks only, provide an optional, reversible low-heat profile using the supported Intel P-state interfaces. Disable Turbo Boost and apply a configurable maximum-performance cap; reapply after resume.\n- Do not alter firmware or fan controls without model-specific validation. Keep non-Apple systems unchanged and report unsupported interfaces clearly.\n- The current profile is a targeted compatibility feature; measure CPU temperature, power, fan noise, and battery discharge on a physical MacBook before claiming improvements.\n- Browser codec restrictions are considered only after a browser is included and its hardware-decoding path is validated. Prefer hardware decoding for supported codecs and preserve user control over format availability.
