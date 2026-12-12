# GUI Polish baseline / Rev.1 지시서 대응

- PR23 open/draft, base feat/macbook-low-heat-1.0.11 `0be095c43f5c15585ffc5bc59e9115c44c3f668b`, 조사 시 head `e511b0f84f2ae3d90e8f6f6e63bf56991bc54e4b`. base 관계를 변경하지 않는다.
- main은 별도 Debian ISO 기준선이며 제품 UI/맥북 지원은 PR base에 있다. 사용자 변경 없는 작업 트리에서 시작했다.
- 디자인 원본: design/tokens/kokage-tokens.json → scripts/generate-ui-header.py → native/kokage-ui/tokens.h. scripts/generate-ui-icons.py → icondata.h. scripts/generate-themes.py 및 stage-design.py가 배포 리소스를 생성한다. 원본 토큰/자산과 생성된 native 색 헤더는 변경하지 않는다. 후속 stage-design.py는 기존 normal 색을 재사용해 terminal intense 역할만 보완했다.
- C++ Qt6 Widgets Control Center / UI Kit / QProxyStyle Kokage. 실제 PCManFM-Qt/libfm-qt/Qt6 앱과 Qt 파일 선택기를 시험한다. GTK/Qt5/Firefox 내용은 이 스타일 검증 범위와 구분한다.
- 테마: Kokage Azure 등 기존7계열의 Light/Dark. 설정의 kokage-azure가 azure.json을 쓰며 기존 livetheme.h의 단일 QFileSystemWatcher가 팔레트/아이콘/명시적 이전 Kokage 팔레트를 갱신한다. 커스텀 팔레트는 보존한다.
- 설치 경로: /usr/lib/x86_64-linux-gnu/qt6/plugins/styles/libkokage.so, /usr/bin/kokage-control. scripts/build-in-debian.sh와 build-kokage-package.sh 경로를 유지한다.
- 관측 결함: 기존 e511 캡처에서 다크 목록/입력/도구모음 밝은 잔존. 원인 후보는 Files용 window stylesheet와 상속/캐시 경로이며 아직 원인 확정 전이다. 기존 검사에는 렌더 결과 단언이 없다.
- 표준 Ubuntu Actions에서 기존 검사와 새 실패 탐지기를 먼저 실행하고, Debian13/Xvfb에서 실제 앱/동일 논리1440×900 작업영역(물리1440×900@1,2880×1800@2)을 검사한다. offscreen과 실제 앱, 전체 Kokage VM/실기기는 별도 표기한다.
- 임시 HOME/XDG/파일 데이터만 사용한다. 개인 설정, 브라우저/열관리/부트/보안 정책과 맥북 기준 소스는 수정하지 않는다. 컨테이너는 Actions 표준 러너에서만 실행한다.
- 범위: P0실패 재현→ROI/팔레트 검사→실제PCManFM→공통 컨트롤/설정 스크롤/파일 동작/대표 Qt앱→후보 패키지/업데이트/VM의 가능한 증거. 새 공식버전/공개APT/main병합/맥북적용 없음.
- 성능: 같은 Debian환경/해상도/데이터에서 앱PSS/반복전환/실행시간 최소5표본 비교. 전체세션/전력은 실제 측정 전 NOT TESTED. 결과에 geometry/DPR/QPA/앱버전/테마/스크롤/출처를 포함한다.

후속 결과: docs/UI_POLISH_REPORT_KO.md. 초기 원인 후보는 강화 실패와 QSS 제거 후 PASS로 분리했다. 이 문서는 착수 기준선이며 최신 판정은 최종 보고서를 따른다.
