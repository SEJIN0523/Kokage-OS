# Kokage Azure — 사용자 선택 디자인 기준 v1

상태: 사용자 선택 시각 방향 / 구현 및 실제 화면 승인 전. 2026-12-06.
이 디렉터리는 개발 참조 전용이며 ISO에 탑재하지 않는다. 기존 Phase 4A/5A/5B 코드와 자동 검증을 보존한다.

## 원본 시안과 우선순위
사용자가 선택한 시안은 대화에서 생성한 미니멀 Light 보드 `코카게_os_디자인_제안_보드.png` (흰 배경, 좌상단의 두 획 잎사귀 로고, 옅은 청색 물결 배경, 상단 상태 표시줄, 하단 중앙 앱 패널, 파일 탐색기/런처/로그인/부팅 예시)이다. Dark 보드 `코카게_os_디자인_시스템_보드.png`는 같은 구조의 어두운 모드 참고용이다. 원본 PNG는 현재 GitHub 연결의 파일 전송 제한 때문에 이 커밋에 포함하지 않았다. 이를 등록한 것으로 간주하지 않는다.
원본을 전달받으면 이 디렉터리의 reference-light.png / reference-dark.png로 보존하고 SHA-256과 출처를 기록한다. 외부 브랜드 로고와 시안에 보이는 제3자 브라우저 마크는 그대로 복제하지 않는다. 실제 앱이 설치되었을 때 해당 앱의 정식 아이콘을 사용한다.
`reference-light.svg`, `reference-dark.svg`는 선택 시안을 바탕으로 별도 작성한 구현용 레이아웃 도식으로, 원본 PNG의 픽셀 복제나 승인된 최종 로고가 아니다.

## 먼저 읽을 파일
- [IMPLEMENTATION.md](IMPLEMENTATION.md): 구체적인 레이아웃과 검수 기준
- [TYPOGRAPHY.md](TYPOGRAPHY.md): 채택 서체와 폴백
- [reference-tokens.json](reference-tokens.json): 기준 수치와 팔레트
- [reference-light.svg](reference-light.svg), [reference-dark.svg](reference-dark.svg): 두 모드 구현 참고
- [logo-and-icons.svg](logo-and-icons.svg): 로고/아이콘 그리드와 형태 참고

기존 design/azure.tokens.json 및 생성 파이프라인이 런타임의 단일 진실 원천이다. 이 폴더의 JSON은 변경 제안일 뿐 별도 런타임 원천으로 쓰지 않는다. 현행 개발 브랜치에서 기존 생성기와 토큰으로 통합하고 검증한다.

## 사용자 승인 사항
경량성/에너지 효율과 디자인/UX가 제품 정체성의 두 축. 보안/안정성/호환성 필수.
과도한 장식과 색상 변경만 한 순정 LXQt 인상을 피하고, 단정한 한글/영문과 공통 아이콘, 얇은 경계, 간결한 부팅을 갖춘 독립 디자인.
Light 시안의 미니멀함을 우선한다. Dark는 동일한 조형 원칙 적용. 기능 통과와 디자인 승인을 분리한다.
