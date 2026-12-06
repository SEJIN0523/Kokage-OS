# Kokage Typography v1

사용자 채택: Pretendard 중심 통합 UI. 다음 수치는 구현 시작점이며 화면 검수 후 보정한다.

| 역할 | 서체 | 굵기 | 논리 px (96dpi) |
|---|---|---|---|
| 기본 UI/본문 | Pretendard Variable | 400 | 13 |
| 메뉴/버튼 | Pretendard Variable | 500 | 13 |
| 창 제목/섹션 | Pretendard Variable | 600 | 14–16 |
| 앱 페이지 제목 | Pretendard Variable | 600 | 20 |
| 상태/시계 | Pretendard Variable | 500 | 12 |
| 보조 문구 | Pretendard Variable | 400 | 12 |
| 브랜드 워드마크 | Pretendard | 600 | 용도에 맞춤 |
| 터미널/코드 | JetBrains Mono | 400 | 13–14 |
| CJK 폴백 | Noto Sans CJK KR | Regular | 동일 논리 크기 |

1. Pretendard 공식 upstream https://github.com/orioncactus/pretendard 및 JetBrains Mono https://github.com/JetBrains/JetBrainsMono 의 고정 릴리스/체크섬/라이선스를 확인한다. 배포되는 파일의 실제 라이선스와 고지 조건을 검증하고 보존한다. SF Pro 등 Apple의 제한 라이선스 서체를 배포하지 않는다.
2. Variable TTF/OTF의 Qt6/GTK3/fontconfig 가변 축 렌더링을 확인한다. 지원이 불완전하면 필요한 정적 weight만 선택하고 이유/용량을 기록한다. 불필요한 웹폰트 및 중복 전체 서체 금지.
3. 한글·영문·숫자·문장부호를 동일 기준선과 크기에서 확인. CJK JP/SC/TC 및 필요한 Unicode 폴백은 기존 Noto 정책 유지. 터미널 한글 폭/조합/표시 검증.
4. Qt/GTK/LXQt/Openbox/greeter에 같은 서체 정책 적용; 현재 사용자의 글꼴 설정은 덮어쓰지 않는다. 1x/2x에서 글자 잘림, Fcitx5 입력, 포커스, 줄 간격 및 작은 글씨 대비를 점검한다.
5. 13 논리 px는 약 9.75pt(96dpi). Qt의 포인트/픽셀 중복 스케일을 피한다. 폰트 비용은 ISO, 디스크, PSS 및 메모리에서 실측한다.
