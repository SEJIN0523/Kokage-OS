# Hiyori Heritage — 형제 OS 특별 테마 조사와 적용

조사 대상: `SEJIN0523/Hiyori-OS` (읽기 전용으로 내려받아 확인, 커밋 `e1d7be8`, 2026-12-08). Kokage 저장소에는 Hiyori의 파일을 하나도 복사하지 않았다.

## 1. 라이선스 확인

Hiyori 저장소에는 LICENSE · COPYING 파일이 없다. 테마 패키지 메타데이터 일부에 `"License": "MIT"` 문자열이 있으나 저장소 전체의 사용 허락으로 볼 수 없다. 그래서 AGENTS.md의 기존 원칙(“명시적 라이선스가 없어 코드/자산을 복사하지 않고 구현 원리만 참고”)대로 **색값과 구성 원리만** 참고했다. 창 장식 SVG, 아이콘 SVG, 로고, 생성 스크립트, 배경화면 그림은 가져오지 않았다.

## 2. Hiyori에서 확인한 디자인 특징

| 영역 | Hiyori (Fedora Kinoite · Plasma) | 출처 파일 |
|---|---|---|
| 기본 테마 | 맑은 날(Sky) · 밝게. 그 밖에 벚꽃 · 새벽 안개 · 말차 · 노을 · 코카게(형제 OS) | `branding.env`, `build_files/themes.sh` |
| 강조색 | 밝게 `#2F7FE0`(47,127,224), 어둡게 `#569CF0`(86,156,240) | `build_files/themes.sh` |
| 배경화면 | 왼쪽 위 → 오른쪽 아래 하늘색 `#9FCDFF` → `#D9ECFF` → 아침 햇살 `#FFF1DC`, 흰 빛 번짐 두 개. 어둡게는 `#081430` → `#15305C` → `#3B4F8A`에 푸른 빛 `#78A0FF` | 같은 파일 |
| 창 바탕 | Breeze 기본의 옅은 중립 회색(밝게), 어두운 남색 계열 | Breeze 색 구성 |
| 창 장식 | 오른쪽 최소화 · 최대화 · 닫기, 로고와 같은 둥근 사각형 버튼, 닫기만 강조색, 위 모서리 10px | `README.md`, `tools/gen-decorations.py` |
| 아이콘 | 둥근 사각형 바탕 + 가는 선 하나, 폴더는 강조색 | `README.md` |
| 화면 배치 | 아래 가운데에 떠 있는 독 하나 | `README.md` |
| 글꼴 | Pretendard(화면), D2Coding(터미널), 10pt | `branding.env` |
| 로고 | 日을 둥근 사각형과 가로선으로 줄인 마크 | `assets/logo` |

## 3. Kokage에 옮긴 것과 옮기지 않은 것

옮긴 것(Kokage 방식으로 다시 만듦):

- 강조색: 밝게 `#2A72CC`(Hiyori `#2F7FE0`을 흰 바탕 글자 대비 4.6:1 이상이 되도록 조금 어둡게), 어둡게 `#569CF0` 그대로.
- 배경화면: 하늘 → 아침 햇살 그라데이션과 빛 번짐 구성. Kokage의 ‘그늘 사이 햇살’ 그림 생성기(`scripts/stage-design.py` `wallpaper_svg`)로 새로 그렸다.
- 중립색: Azure보다 채도를 낮춰(밝게 0.55배) Breeze 회색에 가까운 담백한 창 바탕, 어둡게는 Hiyori처럼 남색이 도는 밤색.
- 아이콘: Kokage 아이콘 세트에 Heritage 강조색을 입힘(폴더 · 상태 아이콘). 앱 아이콘과 로고는 Kokage 그대로.

옮기지 않은 것과 이유:

- 로고 · 시스템 이름: Kokage 브랜드 유지(요청 원칙).
- 창 장식의 강조색 닫기 버튼: Kokage는 KWin Breeze 장식을 쓰고 Plasma/Aurorae 테마를 넣지 않는다. Breeze에는 닫기 버튼만 강조색으로 칠하는 설정이 없어 제목줄 색과 강조색만 바뀐다.
- 떠 있는 독: Kokage는 아래 전체 너비의 단일 작업 표시줄을 유지한다.
- D2Coding: Kokage는 JetBrains Mono를 쓴다(추가 글꼴 없음).
- Hiyori 관리 패널 · 서비스 · Fedora 이미지 구조: 가져오지 않음. 같은 경험(테마 · 밝기 · 업데이트)은 Kokage 설정의 개인화 · 업데이트 페이지가 맡는다.

## 4. 대응 관계

Hiyori의 ‘코카게’ 분위기와 Kokage의 ‘히요리 헤리티지’가 서로를 가리킨다. 두 OS의 기본 테마가 모두 하늘색 계열이라, 헤리티지는 Azure와 구별되도록 아침 햇살이 든 배경과 덜 푸른 중립색으로 차이를 둔다.
