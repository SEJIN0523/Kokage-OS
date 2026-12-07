# Kokage OS — AI 개발 운영 규칙

## 현재 적용 정책 · LXQt + KWin과 디자인 시스템 v2

Debian 13 Stable, AMD/Intel x86-64, LXQt + KWin X11, Firefox ESR을 기준으로 개발한다. Files, Control Center, Essentials, System Profiles와 검증된 ISO를 보존한다. Plasma Workspace와 Openbox 전용 테마는 기본 세션에서 제외한다. Hiyori OS는 라이선스와 호환성을 확인한 읽기 전용 참고 자료다.

Claude와 사용자가 디자인을 결정한다. PR #11의 원본 자산(d103acb)과 PR #12의 공통 디자인 시스템(f87fe4b)을 개발 브랜치에서 함께 사용한다. `design/tokens/kokage-tokens.json`에서 생성된 `kokage-ui-tokens.json`을 앱용 Qt 코드의 입력으로 사용한다. 컴포넌트와 화면 규격은 `design/UI_KIT.md`, `design/components/`, `design/screens/`, `design/system/`을 따른다. 디자인 담당의 생성물을 직접 수정하지 않는다. 현재 글꼴은 Pretendard Variable과 JetBrains Mono다. 이전 시안은 이력으로 보존한다. 블러, 투명 효과와 그림자는 끈다.

Kokage UI Kit는 C++/Qt 6 Widgets 공통 라이브러리다. Control Center에서 쓰는 기능부터 분리하고, Qt 팔레트·스타일·레이아웃·아이콘 테마와 기본 접근성, 키보드 탐색, HiDPI, 다국어 기능을 활용한다. 하드웨어·저장장치·인증·전원 동작은 개별 앱과 기존 시스템이 담당한다. QML은 필요성이 확인된 화면에서만 사용한다. 신규 렌더러와 상주 서비스는 도입하지 않는다.

PR #12의 컴포넌트 규격에 따라 선택 컨트롤, 사이드바·탭, 카드·목록·표·트리, 진행률·그래프, 대화상자·알림, 로딩·빈 상태·미지원 상태를 실제 수요에 맞춰 확장한다. 이후 Files, System Monitor, Battery, Software Manager에서 순차 재사용한다. 앱 실행 시간과 PSS를 같은 조건에서 비교하고 사용자 설정 복원, 잠금·절전·PAM 회귀를 검증한다. 실기기 측정 전 배터리 절감 효과를 확정하지 않는다.

최종 디자인은 Claude와 사용자가 검토한다. 안정 main 병합과 공개 Release에는 별도 승인이 필요하다. 아래의 날짜별 과거 방침과 충돌하면 이 절이 우선한다.


## 필수 원칙
- 작업 시작 시 이 문서, KOKAGE_MASTER_PLAN.md, PROJECT_STATUS.md, DEVELOPMENT_LOG.md, BENCHMARKS.md, KNOWN_ISSUES.md를 읽는다. 없는 문서는 초기화한다.
- Kokage OS는 독립 프로젝트다. Hiyori OS 및 다른 저장소를 수정하지 않는다.
- 계획만 작성하지 말고 가능한 구현, 빌드, 테스트, 오류 수정까지 진행한다. 기술적 판단은 근거를 기록하고 자율적으로 수행한다.
- 실기기 설치, 디스크 삭제, 인증 정보 변경, 유료 서비스, 외부 공개 범위 변경 등 위험하거나 권한이 필요한 작업만 사용자에게 요청한다. 공개 저장소라는 사실은 비밀정보 공개 허가가 아니다.
- 기존 파일 및 작업을 보존한다. 강제 push, 임의 삭제, 보안 우회, 호스트 시스템의 파괴적 명령 금지. 빌드는 격리 환경에서 수행한다.
- 개인 정보, 시리얼, MAC, 토큰, 사용자 경로 및 진단 원본은 커밋하지 않는다. 최소 권한, 신뢰 가능한 의존성, 라이선스 및 재배포 조건 확인. 공개 PR의 비신뢰 코드를 비밀정보가 있는 환경에서 실행하지 않는다.
- Debian 13 Stable 기본 커널을 기준선으로 유지하고, Backports 또는 공격적인 전력 설정은 실측 근거와 복구 경로를 확보한 후 적용한다. 전력 효율은 RAM 사용량만으로 판단하지 않는다.
- Codex Local에서 소스 작성 및 Git 작업을 수행하고 Public GitHub 표준 호스팅 러너를 우선 이용한다. 사용자의 PC에 WSL2, Docker, VM 또는 기타 추가 도구를 승인 없이 설치하지 않는다. 유료 러너와 개인 PC self-hosted runner는 기본 금지. 로컬 Debian VM은 선택사항.
- 가벼운 검사부터 실행하고 전체 ISO 빌드는 의미 있는 변경 단위로 수행한다. 캐시 활용, 중복 실행 취소, 원인 없는 반복 재시도 금지. 크레딧 절약을 위해 간결하게 보고하되 필수 테스트를 생략하지 않는다.
- ISO는 Git에 커밋하지 않는다. 임시 아티팩트 1~3일 보존 지향, 검증된 릴리스만 배포하고 SHA-256을 제공한다. 제품 ISO 크기의 절대 제한은 없다. 저장·배포 서비스의 파일 한도는 제품 자원 목표와 구분해 처리한다.
- 검증 상태: PASS / FAIL / BLOCKED / NOT TESTED / IMPLEMENTED. 빌드 성공은 설치 성공이 아니다. VM 전력 결과를 실기기 결과로 취급하지 않는다. 수치나 성공 로그를 창작하지 않는다.
- 기능 추가 전후 ISO, 설치 용량, 유휴 PSS/available RAM, CPU, 서비스 수, 가능한 경우 전력을 비교한다. 성능 회귀 시 원인 분석 및 수정 또는 기능 선택화. 보안과 호환성을 희생하지 않는다.
- 작업 종료 전 상태, 변경 이력, 벤치마크, 미해결 문제, 다음 작업을 기록하고 커밋 가능한 변경을 정리한다. PR 및 테스트 링크를 보고한다. 병합이나 배포는 허용된 범위에서만 진행한다.
- 작업 중 권한/환경 차단이 생기면 실제 오류와 재현 방법, 가능한 우회 경로를 기록하고 독립 작업을 진행한다.

- 기본 앱은 Kokage Essentials 규칙에 따라 기존 경량 Qt 앱/라이브러리 재사용을 먼저 평가한다. 자체 구현/포크는 성능 또는 사용자 경험 개선의 근거가 있을 때만 선택한다. 중복 앱 및 상시 서비스 증가를 피하고 파일 관리 기능은 데이터 안전성과 권한 경계를 우선 검증한다. 최소 ISO 이전에 앱 제품군 구현으로 범위를 확대하지 않는다.

- Debian ISO 빌드 및 Linux 검증은 GitHub Actions 표준 Ubuntu 러너에서 수행한다. 기존 클라우드 연결 장애나 Docker mount 권한 문제를 반복 해결하지 않는다. GitHub CLI로 브랜치/커밋/push/PR/Actions 실행과 로그 분석/수정을 진행하고 의미 있는 작업 단위마다 개발 기록과 GitHub 브랜치를 갱신한다.


## 운영 이력 — 디자인 시스템 v1 이전의 올라운드 데스크톱

최신 사용자 지시에 따라 LXQt+KWin+GPU 컴포지팅을 새 개발 기준선으로 채택한다. Plasma PR8 성공 ISO와 PR9 마감 소스는 비교·복구용으로 보존한다. 추가 DE 비교는 종료하고 PR5 Azure/Pretendard 기준의 제품 마감·실사용성과 측정 가능한 선택적 최적화에 집중한다. AMD/Intel x86-64 데스크톱·노트북 대상이며 ARM은 보류한다. 독립 벤치마크 제품은 범위에서 제외하고 기존 CI 측정만 재사용한다. Eco는 움직임·유휴 작업/에너지 효율, Lite는 낮은 자원 시스템에서 실제 선택적 프로세스 비용 절감을 구분한다. 인증·잠금·전원·포털·입력기와 사용자 설정을 보존한다.

최신 사용자 지시가 과거 수치·특정 하드웨어·무컴포지터·LXQt/Openbox 고정 규칙에 우선한다. 다양한 데스크톱·노트북에서의 디자인, 실사용성, 적응성, 효율성, 안정성 및 유지보수성을 목표로 한다. RAM/ISO/설치 용량의 절대 제한과 디자인 추가 RAM 30MiB 제한을 폐지한다. 실제 비용을 지속 측정하되 UI 품질을 수치만으로 희생하지 않는다. GPU 가속·컴포지터·그림자·둥근 모서리·절제된 투명도/애니메이션을 허용한다.

Debian13 Stable·Firefox ESR·검증된 기능과 인증 보안을 유지하며 LXQt+Openbox+Picom, LXQt+KWin, 합리적 대안 및 필요시 최소 Plasma를 기존 ISO/일회용 디스크 환경에서 비교한다. 후보마다 전체 ISO를 만들지 않는다. 최종 ISO는 선택한 하나의 데스크톱으로 통합하며 여러 DE를 중복 탑재해 모드를 구현하지 않는다.

Kokage System Profiles: Balanced(기본), Performance, Eco, Lite를 동일 OS/DE 내 전환하도록 설계한다. 시각 효과와 하드웨어 전력 정책을 구분하고 지원되는 기능만 적용한다. 자동 감지·추천·선택적 AC/배터리 전환·사용자 설정 보존·안전 복구를 고려한다. 실기기 검증 전 공격적 전력 정책을 강제하지 않는다. Lenovo/8640HS/760M은 유일한 대상이 아닌 향후 검증 기기 중 하나다.

선택 Azure 시안·Pretendard·Files·Control Center·Essentials 로드맵을 이어가되 검증된 기존 구성 요소를 우선 재사용한다. 현재 소스·ISO·원본 증거를 보존한다. main 병합·공개 Release·실기기 파티션 변경은 별도 최종 검토 전 금지 상태를 유지한다. Windows 로컬 Git/소스와 GitHub 표준 Ubuntu Linux 빌드 원칙, WSL/Docker/VM/유료 서비스 임의 설치 금지, 기존 데이터 보존·인증 우회 금지 원칙은 그대로다.

## 이전 운영 지시 — 제품 개발 재개 이력

PR6 표준 VGA Preview 인증·설치·절전 기준선을 보존하며 Phase5 마감과 Phase6A Files / 6B 기본 앱 / 6C Control Center를 구현한다. Firefox ESR만 기본 브라우저로 사용한다. PCManFM-Qt/libfm-qt 파일 엔진, LXQt/Openbox, Debian13과 기존 PAM 유지. 테스트 임시 폴더에서 데이터 안전성을 검사하고 새 상시 인덱서·Electron·중복 런타임을 추가하지 않는다. 최종 검토 전 main 병합·공개 Release·실기기 파티션 변경 금지. 최종 대상은 Lenovo IdeaPad Slim3 15AHP10 OLED / 8640HS / Radeon760M이며 실기기 승인과 디자인 승인은 미완료다.

사용자가 과거 중단·Actions 횟수 제한을 해제했다. light-locker 문제 추적을 종료하고 i3lock/xss-lock 및 디자인 확장성 검토를 포함한 교체를 진행한다. 경량 정적 검사와 VM 검증은 분리하며 단순 오류는 자율 수정한다. PR5의 선택 시안과 Pretendard, 기본 소프트웨어/Preview 개발을 이어간다. 같은 원인의 무의미한 반복 실행·신규 진단 프레임워크 확대는 하지 않는다. 잠금/인증 미해결 시 실사용 승인·배포 금지. 이전 정지/Phase6 보류 문구는 이 지시 범위에서 이력이며 현재 실행 제한이 아니다.

## 최초 실사용 Preview 마감 — 최신 사용자 지시

PR8/3abaece 및47725023673 BIOS/UEFI 성공을 새 기능 기준선으로 채택했다. 대규모 구조/추가 기능/전력 정책/추가 경량화를 멈추고 기존 Debian13 Plasma/KWin·Pretendard·Firefox ESR·13개 기능·인증·잠금·S3·APT를 보존하면서 디자인과 설치 준비를 마감한다. Light/Dark 1x/2x 실제 화면으로 확인한다. main 병합/공개 Release/실기기 파티션 변경은 별도 승인 전 보류다.

현재 로고/둥근 사각형 검은 선 아이콘은 시각 검토 불합격이며 reference SVG는 설명용 도식이다. design/reference/reference-light.jpg 사용자 선택 원본을 최우선으로, reference-dark.jpg는 대응 모드로 사용한다. 새 고품질 SVG는 확대 비교 시트를 실제 적용 전에 제출한다. 향후 총괄의 최종 SVG는 원본 바이트/형상/비율을 그대로 적용한다. 이미지 안의 서체/브라우저 예시보다 Pretendard/Firefox ESR 확정 정책이 우선한다.

## 최신 전환 정책 — LXQt + KWin / Hiyori 참고

최신 사용자 지시는 Debian13 LXQt+KWin+GPU 합성을 개발 기준으로 삼는다. Plasma 단계는 PR9/2e9f91e 및 검증된 PR8 ISO로 보존하며 이번 별도 브랜치에서는 Plasma Workspace를 설치하지 않는다. 검증된 e6fb37c LXQt 세션·잠금과 현재 Files/Control/Profiles/기본 앱·원본 Azure SVG를 결합한다. 기존 PAM/i3lock-color+xss-lock/LightDM을 유지한다. RAM600~800MiB는 권장 목표이며 디자인·안정성을 희생하는 절대 제한이 아니다.

Hiyori는 읽기 전용 참고다. 고정 커밋 db4f726960f0bb6095bb13b74ef757ffd303fd03의 README/현황/이력/장식·아이콘·테마·패널·진단·전원 소스를 확인했다. 명시적 라이선스가 없어 코드/자산을 복사하지 않고 구현 원리만 참고한다. Fedora/Plasma 위젯·전원 쓰기 정책을 가져오지 않는다. Azure 원본/Pretendard/Firefox ESR 및 기존 성공·실패 증거를 보존한다. main/Release/실기기 파티션 변경은 승인 전 보류다.

## 이전 운영 이력 — PR #11 제출 전 자산 동결

사용자가 디자인을 Claude 전담으로 정하고 최종 로고 개념을 **“해 속의 그늘”**로 확정했다. 로고 SVG·색/글꼴 값·테마는 design/에 추후 제공된다. 해당 값으로 교체하는 **별도 사용자 요청 전까지** 로고·아이콘·색·글꼴 값을 새로 제작하거나 변경하지 않는다. 현재 다른 시안의 임시 자산은 삭제/재해석하지 않고 현 상태로 보존하되 새 위치·제품 화면으로 확대 적용하거나 최종안으로 홍보하지 않는다. 이름만 보고 로고를 임의 제작하지 않는다.

흐림·투명·그림자 효과를 활성화하지 않는다. LXQt+KWin의 새 기본값에서 blur/translucency/popup fade를 끄고 Breeze ShadowSize=0으로 설정한다. 시스템 모드도 이를 다시 켜지 않는다. 기존 PAM·설치·기능·사용자 설정 보호와 Hiyori 읽기 전용 참고는 유지한다. 새 자산이 저장소에 올라와도 자동 적용하지 않고 교체 요청을 기다린다.

Design v3 from PR #13 (4ea4b89fa8aca0a56fba5f4ce3372896642d4cef) extends the accepted PR #10 LXQt/KWin X11 and static Qt Widgets baseline. Keep authored tokens and SVGs intact. Label theme artwork, installed runtime configuration, VM observations and physical hardware results separately.
