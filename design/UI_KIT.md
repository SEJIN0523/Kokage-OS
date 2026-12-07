# Kokage UI Kit — Qt 6 Widgets 구현 안내 (Codex용)

디자인이 정한 것: 토큰, 컴포넌트 모양 · 상태 · 동작, 화면 구성. 구현(라이브러리 구조, 빌드, 테스트)은 Codex가 정한다.
아래는 디자인 규격을 Qt로 옮기기 위한 제안이며, 기존 `native/kokage-style`(Fusion 기반 QProxyStyle)을 확장하는 것을 전제로 한다.

## 1. 입력 파일

| 파일 | 내용 | 쓰는 법 |
|---|---|---|
| `tokens/kokage-tokens.json` | 원본 토큰(색 · 글꼴 · 반경 · 크기 · 간격 · 움직임 · QPalette 매핑) | 사람이 고치는 유일한 파일 |
| `tokens/kokage-ui-tokens.json` | 모드별로 풀어 쓴 값 + 모드별 QPalette 값 | **코드 생성 입력** → 예: `kokage_tokens.h`(constexpr) |
| `components/components.json` | 컴포넌트 30종: Qt 클래스 · 구현 방식 · 치수 · 상태별 토큰 · 키보드 · 접근성 | 구현 체크리스트, 상태 표 |
| `components/README.md` | 위 JSON을 읽기 쉽게 정리 + 화면별 재사용 표 | 리뷰용 |
| `components/sheets/*.svg` | 상태별 시각 기준(라이트/다크) | 스크린샷 비교 기준 |
| `screens/*.svg` | 대표 화면 5종 | 앱 화면 기준 |

토큰을 바꾸면 `python3 design/tools/build_assets.py && python3 design/tools/build_ui.py`로 모든 산출물과 대비 보고서가 함께 바뀐다.

## 2. 구조 제안

```
libkokage-ui  (namespace Kk, Qt6::Core/Gui/Widgets/Svg만 — QML · Qt Charts 쓰지 않음)
├─ tokens      생성된 상수: Kk::Tok::light()/dark() → 색, 치수
├─ Theme       모드(light/dark/auto) · reducedMotion · 배율 정보. QPalette 생성(qtPalette 매핑)
│              ~/.config/kokage/azure.json 의 variant를 QFileSystemWatcher로 읽음 (상주 프로세스 없음)
├─ Style       native/kokage-style 확장 — 아래 3절의 훅. 위젯 동적 속성 kkVariant/kkSize/kkState
├─ Widgets     Switch, SegmentedControl, SearchField, Card, StatTile, InlineMessage, PropertyList, Tag,
│              Sidebar(+모델/위임자), ItemDelegate, StateView, MessageDialog, AppShell,
│              LineChart, Sparkline, BarMeter
└─ Icons       Kk::icon(name, role) — SVG 원본(design/icons, kit 아이콘)을 팔레트 색으로 칠해 (이름, 색, 크기, DPR) 캐시
```

- **QSS 대신 QStyle + QPalette.** 앱 전체 스타일시트는 쓰지 않는다(성능 · 상태 조합 누락). QSS는 LXQt가 요구하는 패널 · 알림에만.
- 같은 스타일이 LXQt 기본 앱(PCManFM-Qt, QTerminal, lximage-qt, KWrite 등)에도 적용되므로, 커스텀 위젯 없이도 표준 위젯만으로 규격에 가깝게 보여야 한다. 커스텀 위젯은 표준에 없는 것만.
- 커스텀 위젯도 색은 `palette()`에서만 읽는다(토큰을 직접 참조하지 않음). 팔레트에 없는 역할(successBg, chart 등)은 `Kk::Theme::color(Kk::Role::SuccessBg)`.

## 3. 컴포넌트 → Qt 매핑

| 컴포넌트 | 방식 | 핵심 |
|---|---|---|
| button | Style | `PE_PanelButtonCommand`, `CE_PushButtonLabel`. `kkVariant=primary\|secondary\|subtle\|danger`. 기본 단추(default)는 primary로 자동 지정하지 않음 — 화면에서 명시 |
| iconButton | Style | `QToolButton` autoRaise. checked = selection 바탕 + accent 아이콘 |
| segmented | Widget | `Kk::SegmentedControl` (QButtonGroup exclusive). 화살표 키로 이동 즉시 선택 |
| textField · searchField | Style + Widget | `PE_PanelLineEdit`. 오류는 `kkState=error` + 아래 문구 QLabel(accessibleDescription 연결). SearchField는 pill + leading/clear QAction |
| checkbox · radio | Style | `PE_IndicatorCheckBox/RadioButton` 18px, 1.5px 테두리 strokeStrong |
| switch | Widget | `Kk::Switch`(QAbstractButton). busy 상태(결과 확정 전) 지원 — 권한 거부 시 되돌림 |
| dropdown | Style | `CC_ComboBox` + 팝업 `PE_PanelMenu`. 선택 항목 ✓ |
| slider | Style | `CC_Slider` 트랙 4 · 손잡이 16. 드래그 중 값 툴팁 |
| sidebar | Widget | `Kk::Sidebar`(QListView + 섹션 모델 + 위임자). 선택 = selection + 3px 막대. 720px 미만 접힘 |
| tabs | Style | `CE_TabBarTabShape/Label`. 선택 밑줄 2px. 문서형은 닫기 단추 |
| menu | Style | `PE_PanelMenu`, `CE_MenuItem` 32px, 위험 항목은 `QAction` 속성 `kkDanger` |
| toolbar | Style | `PE_PanelToolBar` 48px, 아래 1px line |
| card · stat | Widget | `Kk::Card`, `Kk::StatTile`. 그림자 없음 |
| infoArea · tag | Widget | `Kk::InlineMessage`(info/success/warning/danger), `Kk::PropertyList`, `Kk::Tag` |
| table · list · tree | Style + Delegate | `PE_PanelItemViewRow/Item`, `CE_HeaderSection`, `Kk::ItemDelegate`. 가로선만, 숫자 열 오른쪽 정렬 · tnum |
| chart | Widget | QPainter. 갱신 ≥ 1초, `hideEvent`에서 타이머 정지. 표 보기 전환 |
| progress | Style | `CE_ProgressBarGroove/Contents`. 불확정 = 30% 막대 이동(reducedMotion이면 정지 줄무늬) |
| scrollbar | Style | `CC_ScrollBar` 손잡이만, 6 → hover 10, 12 홈. 일시 표시형 아님 |
| tooltip | Style + Palette | `PE_PanelTipLabel`, ToolTipBase/Text |
| 대화상자 3종 | Widget | `Kk::MessageDialog(kind)`. 위험 대화상자는 기본 포커스 '취소'. 권한 요청은 **polkit 에이전트(lxqt-policykit)에 스타일만** 적용 — 앱 안에 암호 입력 금지 |
| stateView | Widget | `Kk::StateView`(loading/empty/unsupported/error/noPermission) + inline 변형. 로딩은 300ms 지연 후 표시 |
| windowFrame | 설정 | KWin Breeze 장식 + `KokageAzure*.colors`, ShadowSize=0 |
| appShell | Widget | `Kk::AppShell`(사이드바? + 페이지 머리 + 본문 + 상태 표시줄?). F6로 영역 이동 |

포커스 링은 **키보드로 포커스가 옮겨졌을 때만**(`State_KeyboardFocusChange`) 그린다. 마우스 클릭으로는 그리지 않는다.

## 4. 움직임 · 성능

- 전환 120ms `QEasingCurve::OutCubic`. `Kk::Theme::reducedMotion()` 또는 `SH_Widget_Animation_Duration == 0`이면 0ms.
- 블러 · 그림자 · 반투명 · 스크림 없음(KWin 기본값도 PR #10에서 끔).
- 보이지 않는 위젯은 타이머 · 그리기를 멈춘다. 아이콘은 `QPixmapCache`. 시작 시 글꼴을 직접 불러오지 않는다(fontconfig).

## 5. 검증 제안

- 대비: `build_assets.py --check`를 CI 경량 검사에 추가(디자인 토큰이 바뀌면 바로 실패).
- 스크린샷: 기존 QMP 캡처로 Control Center 등 실제 화면을 찍어 `screens/*.svg`와 나란히 비교(라이트/다크 × 1x/2x). 픽셀 일치가 아니라 배치 · 대비 · 잘림 검수.
- 키보드: QTest로 Tab 순서, 화살표, Esc/Enter, F6.

## 6. PR #10의 임시 토큰과의 관계

PR #10 `design/azure.tokens.json`(status: design review pending)과 `usr/share/kokage/azure/palettes.json`은 이 토큰으로 바꾼다.

| PR #10 키 | 새 토큰 (`themes.azure.<mode>`) | 값 변화 (다크) |
|---|---|---|
| window | window | #0B1020 → #0C1222 |
| surface | surface | #141D30 → #131B2F |
| text | text | #EAF2FC → #E8EEF8 |
| muted | textSub | #A8B9D1 → #9FB0CC |
| border | border (장식선) / strokeStrong (입력 경계) | #3B4F68 → #263354 / #6B7DA0 |
| selection | selection | #253D60 → #1A2A4D |
| link · focus | link · focus | #82B9F4 유지 |
| font.body_pt 9.75 | type.roles.body.pt 9.75 | 같음 |
| radius.control 6 | radius.control 8 | |
| control.min_height 30 | size.control.md 32 (sm 28) | |
| icon.stroke 1.5 | icon.stroke 1.8 (24 격자) | v1 아이콘 원본 기준 |
| semantic(sand, mint, …) | chart[0..3] + success/warning/danger | 차트 색은 검증된 4색만 |
