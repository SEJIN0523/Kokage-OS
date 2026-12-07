# Kokage UI Kit — 컴포넌트 규격

> `design/tools/build_ui.py`가 `components.json`에서 자동 생성한다. 이 파일을 직접 고치지 않는다.

Qt 6 Widgets 기반 공통 UI Kit(Codex 구현)의 시각 · 동작 규격이다. 값은 `design/tokens/kokage-tokens.json`의 토큰 이름으로 적고,
모드별로 풀어 쓴 값은 `design/tokens/kokage-ui-tokens.json`에 있다. 구현 방식(스타일 훅 · 공통 위젯)은 [`../UI_KIT.md`](../UI_KIT.md).

## 상태별 예시

| 묶음 | 라이트 | 다크 |
|---|---|---|
| actions | [보기](sheets/actions-light.svg) | [보기](sheets/actions-dark.svg) |
| selection | [보기](sheets/selection-light.svg) | [보기](sheets/selection-dark.svg) |
| navigation | [보기](sheets/navigation-light.svg) | [보기](sheets/navigation-dark.svg) |
| containers | [보기](sheets/containers-light.svg) | [보기](sheets/containers-dark.svg) |
| data | [보기](sheets/data-light.svg) | [보기](sheets/data-dark.svg) |
| feedback | [보기](sheets/feedback-light.svg) | [보기](sheets/feedback-dark.svg) |
| states | [보기](sheets/states-light.svg) | [보기](sheets/states-dark.svg) |

## 대표 화면의 컴포넌트 재사용

아래 표는 화면을 그릴 때 실제로 호출된 컴포넌트를 자동 집계한 것이다. 화면 전용 컴포넌트는 없다.

| 화면 | 쓰인 컴포넌트 |
|---|---|
| control-center | appShell, card, dropdown, infoArea, searchField, settingRow(패턴), sidebar, slider, switch, tag, windowFrame |
| battery | appShell, card, chart, infoArea, progress, segmented, settingRow(패턴), sidebar, switch, tabs, tag, windowFrame |
| files | appShell, iconButton, menu, scrollbar, searchField, sidebar, table, toolbar, windowFrame |
| system-monitor | appShell, button, card, chart, infoArea, searchField, segmented, table, tabs, tag, tooltip, windowFrame |
| software | appShell, button, card, checkbox, infoArea, list, permissionDialog, progress, searchField, tabs, tag, textField, windowFrame |
| installer-disk | button, card, chart, dropdown, infoArea, radio, tag, windowFrame |
| installer-confirm | button, confirmDialog, infoArea, tag, windowFrame |
| installer-progress | button, card, progress, windowFrame |
| login | button, dropdown, textField |

## 목록

- **동작**: [단추](#button), [아이콘 단추](#iconbutton)
- **선택**: [세그먼트](#segmented), [체크박스](#checkbox), [라디오 단추](#radio), [스위치](#switch), [드롭다운](#dropdown), [슬라이더](#slider)
- **입력**: [입력창](#textfield), [검색창](#searchfield)
- **내비게이션**: [사이드바](#sidebar), [탭](#tabs), [메뉴](#menu), [도구 모음](#toolbar)
- **그릇 · 정보**: [카드](#card), [정보 표시 영역](#infoarea), [태그](#tag)
- **데이터**: [표](#table), [리스트](#list), [트리](#tree), [그래프](#chart)
- **피드백**: [진행률](#progress), [스크롤바](#scrollbar), [툴팁](#tooltip), [알림](#notification)
- **대화상자**: [확인창](#confirmdialog), [오류창](#errordialog), [권한 요청창](#permissiondialog)
- **상태 화면**: [상태 화면](#stateview), [권한 잠금 영역](#permissiongate)
- **창 · 셸**: [창 틀 (KWin)](#windowframe), [앱 셸](#appshell), [앱 런처](#launcher), [입력기 후보 창](#candidatewindow)

## 동작

<a id="button"></a>
### 단추 · `button`

- **Qt**: `QPushButton` — 구현: 스타일(KokageStyle) · 훅 `PE_PanelButtonCommand`, `CE_PushButtonLabel`, `PE_FrameFocusRect`
- **속성**: `kkVariant`=primary|secondary|subtle|danger, `kkSize`=sm|md|lg
- **구성**: 바탕(채움 또는 테두리) / 선택적 앞 아이콘 16 / 글자(label) / 포커스 링
- **치수**: height size.control.md 32 (sm 28, lg 40) · paddingX 14 (sm 10, lg 18) · iconGap 6 · minWidth 72 · radius radius.control 8 · font type.roles.label 13/500 · border secondary만 1px border

| 변형 | 설명 |
|---|---|
| `primary` | 화면(대화상자)당 하나의 주 동작. accent 채움 + onAccent 글자 |
| `secondary` | 기본. controlBg + 1px border |
| `subtle` | 도구 모음·표 안의 가벼운 동작. 테두리 없음 |
| `danger` | 되돌릴 수 없는 동작(지우기, 초기화). dangerFill + onDanger. 확인창 안에서만 채움형, 그 외에는 subtle + danger 글자 |

| 상태 | 값 |
|---|---|
| `primary.default` | bg: accent, fg: onAccent |
| `primary.hover` | bg: accentHover |
| `primary.pressed` | bg: accentPressed |
| `primary.focus` | ring: focus |
| `primary.disabled` | bg: border, fg: disabled |
| `secondary.default` | bg: controlBg, fg: text, border: border |
| `secondary.hover` | bg: controlHover |
| `secondary.pressed` | bg: controlPressed |
| `secondary.focus` | ring: focus |
| `secondary.disabled` | bg: controlBg, fg: disabled, border: line |
| `subtle.default` | bg: transparent, fg: text |
| `subtle.hover` | bg: controlHover |
| `subtle.pressed` | bg: controlPressed |
| `subtle.focus` | ring: focus |
| `subtle.disabled` | fg: disabled |
| `danger.default` | bg: dangerFill, fg: onDanger |
| `danger.hover` | bg: dangerHover |
| `danger.pressed` | bg: dangerHover |
| `danger.focus` | ring: focus |
| `danger.disabled` | bg: border, fg: disabled |
| `busy` | 글자 앞에 16px 불확정 표시(정지 상태에선 '…'), 너비 고정, 다시 누를 수 없음 |

동작
- Space/Enter로 실행. 대화상자의 기본 단추는 Enter, 취소는 Esc
- 단추 순서: 오른쪽 끝이 주 동작, 그 왼쪽이 취소 (KDE/LXQt 관례)
- 글자는 동사로 끝맺음: '설치', '지우기', '다시 시도'

접근성
- 아이콘만 있는 단추는 accessibleName과 툴팁 필수
- 색만으로 위험을 표시하지 않음 — 글자에 동작을 명시

- 할 것: 한 영역에 primary는 하나
- 하지 않을 것: primary 두 개 나란히
- 하지 않을 것: 글자를 줄여 '...' 처리

<a id="iconbutton"></a>
### 아이콘 단추 · `iconButton`

- **Qt**: `QToolButton` — 구현: 스타일(KokageStyle) · 훅 `PE_PanelButtonTool`, `CC_ToolButton`
- **속성**: `kkSize`=sm|md
- **구성**: 정사각 바탕 / 아이콘 16(sm) / 20(md)
- **치수**: size 32×32 (sm 28×28) · radius radius.control 8 · icon 16 또는 20, iconBase 색

| 상태 | 값 |
|---|---|
| `default` | bg: transparent, fg: iconBase |
| `hover` | bg: controlHover |
| `pressed` | bg: controlPressed |
| `checked` | bg: selection, fg: accent |
| `focus` | ring: focus |
| `disabled` | fg: disabled |

동작
- 툴팁: 0.6초 뒤, 동작 이름 + 단축키

접근성
- accessibleName 필수

- 하지 않을 것: 설명 없는 새 기호 만들기

## 선택

<a id="segmented"></a>
### 세그먼트 · `segmented`

- **Qt**: `QButtonGroup + QToolButton(checkable)` — 구현: 공통 위젯 · 위젯 `Kk::SegmentedControl`
- **구성**: 바깥 틀(surfaceSunken, 1px border) / 항목 2~5개 / 선택 항목 채움(surface + 1px strokeStrong)
- **치수**: height 32 · itemPaddingX 12 · radius 8 (안쪽 6) · font label

| 상태 | 값 |
|---|---|
| `default` | fg: textSub |
| `hover` | fg: text, bg: controlHover |
| `selected` | bg: surface, fg: text, border: strokeStrong |
| `focus` | ring: focus (항목 단위) |
| `disabled` | fg: disabled |

동작
- 좌우 화살표로 이동하며 바로 선택(라디오와 같음)
- 보기 전환, 전원 모드처럼 즉시 반영되는 선택에만

접근성
- 그룹 이름 accessibleName

- 하지 않을 것: 6개 이상 — 드롭다운 사용

<a id="checkbox"></a>
### 체크박스 · `checkbox`

- **Qt**: `QCheckBox` — 구현: 스타일(KokageStyle) · 훅 `PE_IndicatorCheckBox`, `CE_CheckBoxLabel`
- **구성**: 상자 18×18 / 표시(✓ 또는 −) / 라벨 (간격 8) / 선택적 보조 문구
- **치수**: box 18 · radius radius.checkbox 5 · border 1.5px strokeStrong · check 2px 선, 둥근 끝 · rowHeight 28 이상(전체가 클릭 영역)

| 상태 | 값 |
|---|---|
| `off` | bg: surface, border: strokeStrong |
| `hover` | border: textSub, bg: controlHover |
| `on` | bg: accent, mark: onAccent |
| `mixed` | bg: accent, mark: onAccent '−' |
| `focus` | ring: focus |
| `disabled` | border: line, bg: surfaceSunken, mark: disabled |

동작
- Space로 전환
- 여러 항목 독립 선택. 즉시 반영되는 설정은 스위치를 쓴다

접근성
- 라벨 클릭으로도 전환

- 하지 않을 것: 체크박스 하나로 '켬/끔' 설정

<a id="radio"></a>
### 라디오 단추 · `radio`

- **Qt**: `QRadioButton` — 구현: 스타일(KokageStyle) · 훅 `PE_IndicatorRadioButton`
- **구성**: 원 18 / 안쪽 점 8 / 라벨
- **치수**: size 18 · dot 8 · border 1.5px strokeStrong

| 상태 | 값 |
|---|---|
| `off` | bg: surface, border: strokeStrong |
| `hover` | border: textSub |
| `on` | border: accent, dot: accent |
| `focus` | ring: focus |
| `disabled` | border: line, dot: disabled |

동작
- 화살표로 그룹 안 이동 + 선택
- 2~5개 배타 선택. 그림이 필요하면 '선택 카드'(card + radio) 사용

접근성
- 그룹 제목을 QGroupBox/라벨로

- 하지 않을 것: 하나만 있는 라디오

<a id="switch"></a>
### 스위치 · `switch`

- **Qt**: `QAbstractButton(checkable)` — 구현: 공통 위젯 · 위젯 `Kk::Switch`
- **구성**: 트랙 36×20 (pill) / 손잡이 16 / 왼쪽 라벨 + 보조 문구, 스위치는 오른쪽 끝 정렬
- **치수**: track 36×20 · knob 16 · knobInset 2 · motion 120ms, 줄이기 설정 시 0

| 상태 | 값 |
|---|---|
| `off` | track: strokeStrong, knob: surface |
| `on` | track: accent, knob: knob (#FFFFFF, 두 모드 공통) |
| `hover` | track: 밝기 한 단계 (off: textSub, on: accentHover) |
| `focus` | ring: focus |
| `disabled` | track: line, knob: surfaceSunken |
| `busy` | 켜는 중: 손잡이 자리에 불확정 표시, 결과가 확정될 때까지 상태 유지 |
| `unsupported` | 스위치 대신 '지원 안 됨' 태그 + 이유 |

동작
- Space 전환, 즉시 반영(적용 단추 없음)
- 권한이 필요한 설정은 누른 뒤 권한 요청창 → 거부 시 원래 위치로

접근성
- accessibleName = 왼쪽 라벨, 상태 '켬/끔' 읽힘

- 하지 않을 것: 저장해야 반영되는 폼 안에 사용

<a id="dropdown"></a>
### 드롭다운 · `dropdown`

- **Qt**: `QComboBox` — 구현: 스타일(KokageStyle) · 훅 `CC_ComboBox`, `PE_PanelMenu (팝업)`
- **구성**: 필드(값 + ⌄ 16) / 팝업 목록(surfaceRaised, 1px border, radius 8) / 항목 32, 선택 항목 ✓
- **치수**: height 32 · paddingX 10 · popupItem 32 · popupMaxItems 10 · radius 8

| 상태 | 값 |
|---|---|
| `default` | bg: controlBg, border: strokeStrong |
| `hover` | bg: controlHover |
| `open` | border: focus, chevron: 뒤집힘 |
| `focus` | ring: focus |
| `disabled` | bg: surfaceSunken, fg: disabled, border: line |
| `itemHover` | bg: rowHover |
| `itemSelected` | mark: ✓ accent, fg: text |

동작
- Alt+↓ 열기, 글자 입력으로 항목 이동
- 6개 이상 선택지에 사용, 그 이하는 라디오/세그먼트

- 할 것: 현재 값이 늘 보이게
- 하지 않을 것: 드롭다운 안에 동작(명령) 넣기 — 메뉴 단추 사용

<a id="slider"></a>
### 슬라이더 · `slider`

- **Qt**: `QSlider` — 구현: 스타일(KokageStyle) · 훅 `CC_Slider`
- **구성**: 트랙 4 / 채워진 구간 accent / 손잡이 16 (surface + 1.5px strokeStrong) / 선택적 값 표시(오른쪽, tnum) / 선택적 눈금
- **치수**: track 4 · handle 16 · height 28 (클릭 영역) · valueWidth 48 고정

| 상태 | 값 |
|---|---|
| `default` | track: track, fill: accent, handle: surface/strokeStrong |
| `hover` | handle: 테두리 accent |
| `dragging` | handle: accent 테두리 2px, tooltip: 현재 값 |
| `focus` | ring: focus (손잡이) |
| `disabled` | fill: border, handle: line |

동작
- ←/→ 1단계, PgUp/PgDn 10단계, Home/End
- 밝기처럼 즉시 반영. 정확한 값이 중요하면 옆에 숫자 입력

접근성
- 값과 단위를 accessibleValue로

- 하지 않을 것: 범위 끝 라벨 없이 0~100 아닌 단위

## 입력

<a id="textfield"></a>
### 입력창 · `textField`

- **Qt**: `QLineEdit (여러 줄: QPlainTextEdit)` — 구현: 스타일(KokageStyle) · 훅 `PE_PanelLineEdit`, `PE_FrameLineEdit`
- **속성**: `kkState`=normal|error
- **구성**: 라벨(위, small 12/500, textSub) / 입력 틀 / 선택적 앞 아이콘/뒤 동작(지우기, 보기) / 도움말 또는 오류 문구(아래, small)
- **치수**: height 32 (lg 40) · paddingX 10 · radius radius.control 8 · border 1px strokeStrong (3:1 경계) · labelGap space.labelGap 6 · helpGap 4 · font body 13/400

| 상태 | 값 |
|---|---|
| `default` | bg: surface, border: strokeStrong, fg: text, placeholder: textSub |
| `hover` | border: textSub |
| `focus` | border: focus, ring: focus 2px (테두리 대신 겹침, 크기 변화 없음) |
| `error` | border: danger, help: danger 글자 + 경고 아이콘 |
| `disabled` | bg: surfaceSunken, border: line, fg: disabled |
| `readOnly` | bg: surfaceSunken, border: line, fg: text |

동작
- 오류는 입력을 마친 뒤(포커스 이동 시) 표시, 고치는 즉시 해제
- 라벨은 placeholder로 대신하지 않음

접근성
- QLabel::setBuddy로 라벨 연결
- 오류 문구는 accessibleDescription에도 반영

- 할 것: 단위는 뒤 글자로(W, %, GB)
- 하지 않을 것: 빨간 테두리만으로 오류 표시

<a id="searchfield"></a>
### 검색창 · `searchField`

- **Qt**: `QLineEdit + QAction(leading/trailing)` — 구현: 공통 위젯 · 위젯 `Kk::SearchField`
- **구성**: 돋보기 아이콘 16 / 입력 / 지우기 단추(값 있을 때) / 선택적 결과 수(뒤, small textSub)
- **치수**: height 32 · radius radius.pill — 입력창과 구분 · paddingX 10 + 아이콘 22 · defaultWidth 240 ~ 320

| 상태 | 값 |
|---|---|
| `default` | bg: surfaceSunken, border: line, fg: text |
| `hover` | border: strokeStrong |
| `focus` | bg: surface, border: focus, ring: focus |
| `filled` | clear: 보임 |
| `noResult` | count: '결과 없음' textSub |
| `disabled` | fg: disabled |

동작
- Ctrl+F 또는 / 로 포커스, Esc 한 번은 지우기·두 번은 포커스 해제
- 입력 후 150ms 뒤 거르기(디바운스), 파일 전체 검색은 Enter로 시작하고 취소 가능

접근성
- accessibleName '검색'

- 할 것: 현재 범위를 placeholder에 표시: '이 폴더에서 검색'
- 하지 않을 것: 상시 인덱서 전제

## 내비게이션

<a id="sidebar"></a>
### 사이드바 · `sidebar`

- **Qt**: `QListView/QTreeView + 위임자` — 구현: 공통 위젯 · 위젯 `Kk::Sidebar (모델: 섹션 + 항목)`
- **구성**: 섹션 머리글(caption 11/600, textSub) / 항목: 아이콘 18 + 글자 label + 선택적 뒤 정보(배지, 용량, 꺼내기) / 선택 표시: selection 바탕 + 왼쪽 3px accentDeco 막대
- **치수**: width size.sidebar.width 224 (최소 180, 접힘 56) · item 36 · itemRadius 8 · inset 8 · sectionGap 16 · bg window (본문 surface와 1px line으로 구분)

| 상태 | 값 |
|---|---|
| `default` | fg: textSub, icon: iconBase |
| `hover` | bg: rowHover, fg: text |
| `selected` | bg: selection, fg: text, bar: accentDeco 3px |
| `focus` | ring: focus (안쪽 1px) |
| `disabled` | fg: disabled |
| `busy` | 마운트 중: 뒤에 불확정 표시 |

동작
- ↑/↓ 이동, Enter 열기, 마우스 한 번 클릭으로 열림
- 창 너비 < 720이면 아이콘만(56)으로 접힘, 툴팁에 이름

접근성
- QAccessible: 목록, 선택 항목 읽힘

- 할 것: 섹션은 3개 이하
- 하지 않을 것: 사이드바 안에 위험 동작

<a id="tabs"></a>
### 탭 · `tabs`

- **Qt**: `QTabBar / QTabWidget` — 구현: 스타일(KokageStyle) · 훅 `CE_TabBarTabShape`, `CE_TabBarTabLabel`
- **속성**: `kkVariant`=page|document
- **구성**: 글자(label) / 선택 밑줄 2px accentDeco / 선택적 개수 배지 / document형: 닫기 단추
- **치수**: height 36 · paddingX 12 · gap 4 · underline 2 · baseline 아래 1px line

| 상태 | 값 |
|---|---|
| `default` | fg: textSub |
| `hover` | fg: text, bg: rowHover (radius 6, 위쪽만) |
| `selected` | fg: text, underline: accentDeco, weight: 600 |
| `focus` | ring: focus |
| `disabled` | fg: disabled |

동작
- Ctrl+Tab / Ctrl+PgDn 다음 탭
- page형: 한 앱 안의 보기 전환(개요/프로세스). document형: 파일 탐색기 탭

- 할 것: 탭 2~6개
- 하지 않을 것: 탭 안에 또 탭

<a id="menu"></a>
### 메뉴 · `menu`

- **Qt**: `QMenu (QMenuBar는 쓰지 않고 ⋯ 메뉴 단추)` — 구현: 스타일(KokageStyle) · 훅 `PE_PanelMenu`, `CE_MenuItem`, `PE_IndicatorMenuCheckMark`
- **구성**: 틀(surfaceRaised, 1px border, radius 8, 안쪽 4) / 항목: 아이콘 16 + 글자 + 단축키(오른쪽, textSub) 또는 ▸ / 구분선 1px line / 체크 항목 ✓ / 위험 항목(danger 글자)
- **치수**: item 32 · itemRadius radius.menuItem 6 · paddingX 10 · minWidth 200 · maxWidth 320 · shortcutGap 24

| 상태 | 값 |
|---|---|
| `default` | fg: text |
| `hover` | bg: selection |
| `pressed` | bg: controlPressed |
| `disabled` | fg: disabled |
| `danger` | fg: danger, hover: dangerBg |
| `checked` | mark: ✓ accent |

동작
- ↑/↓, → 하위 메뉴, Esc 닫기, 첫 글자 이동
- 오른쪽 클릭 메뉴는 항목 7개 이하로 묶음, 위험 동작은 맨 아래 구분선 뒤

접근성
- 단축키 글자는 QKeySequence::NativeText

- 하지 않을 것: 메뉴 안 스위치/입력

<a id="toolbar"></a>
### 도구 모음 · `toolbar`

- **Qt**: `QToolBar` — 구현: 스타일(KokageStyle) · 훅 `PE_PanelToolBar`
- **구성**: 아이콘 단추(sm/md) / 경로 표시(breadcrumb) / 검색창 / 구분 간격 12
- **치수**: height 48 · paddingX 12 · gap 4 · bg surface, 아래 1px line

| 상태 | 값 |
|---|---|
| `default` | 기본 |

동작
- 창이 좁으면 오른쪽부터 ⋯ 메뉴로 넘김

- 하지 않을 것: 글자+아이콘 큰 단추 나열

## 그릇 · 정보

<a id="card"></a>
### 카드 · `card`

- **Qt**: `QFrame` — 구현: 공통 위젯 · 위젯 `Kk::Card (제목, 보조 문구, 동작 슬롯, 본문 레이아웃)`
- **구성**: 틀(surface, 1px border, radius 12, 그림자 없음) / 머리(제목 subtitle 14/600 + 보조 small + 오른쪽 동작) / 본문 / 선택적 바닥(구분선 + 링크/단추)
- **치수**: padding space.cardPadding 16 · headerGap 12 · radius radius.card 12 · gridGap 16 · minWidth 240

| 변형 | 설명 |
|---|---|
| `default` | 정보 묶음 |
| `selectable` | 라디오/체크와 결합한 선택 카드. 선택 시 1.5px accent 테두리 + 오른쪽 위 ✓ |
| `stat` | 지표 타일 — 라벨(small textSub) / 값(metric 28/600 tnum) / 보조(변화, 단위) |
| `inset` | 카드 안 하위 영역 — surfaceSunken, 테두리 없음, radius 8 |

| 상태 | 값 |
|---|---|
| `default` | bg: surface, border: border |
| `hover` | border: strokeStrong (클릭 가능한 카드만) |
| `selected` | border: accent 1.5px |
| `focus` | ring: focus |
| `disabled` | fg: disabled |

동작
- 카드 전체가 클릭 영역일 때만 hover 표시

- 할 것: 카드 하나에 주제 하나
- 하지 않을 것: 카드 안 카드

<a id="infoarea"></a>
### 정보 표시 영역 · `infoArea`

- **Qt**: `QFrame` — 구현: 공통 위젯 · 위젯 `Kk::InlineMessage, Kk::PropertyList`
- **구성**: 인라인 알림: 상태 아이콘 16 + 제목(bodyStrong) + 문구 + 선택적 동작 단추 + 닫기 / 속성 목록: 이름(textSub, 고정 열 160) / 값(text, 선택 가능) 줄
- **치수**: padding 12 16 · radius 8 · iconGap 10 · propertyRow 28

| 변형 | 설명 |
|---|---|
| `info` | infoBg + accent 아이콘 'ⓘ' |
| `success` | successBg + success 아이콘 '✓' |
| `warning` | warningBg + warning 아이콘 '!' |
| `danger` | dangerBg + danger 아이콘 '✕' |
| `measured` | 측정값/추정값 구분: 값 뒤에 '측정' 또는 '추정' 태그 |

| 상태 | 값 |
|---|---|
| `default` | 기본 |

동작
- 상태 아이콘 + 제목 글자로 의미 전달 (색만 쓰지 않음)
- 값 복사: 속성 값은 마우스로 선택 가능

접근성
- 알림은 QAccessible::Alert

- 하지 않을 것: 모든 문단을 상자에 넣기

<a id="tag"></a>
### 태그 · `tag`

- **Qt**: `QLabel` — 구현: 공통 위젯 · 위젯 `Kk::Tag`
- **구성**: pill 20 높이, 글자 caption 11/500
- **치수**: height 20 · paddingX 8 · radius pill

| 변형 | 설명 |
|---|---|
| `neutral` | surfaceSunken/textSub |
| `accent` | selection/accent |
| `success` | successBg/success |
| `warning` | warningBg/warning |
| `danger` | dangerBg/danger |

| 상태 | 값 |
|---|---|
| `default` | 기본 |

- 할 것: '보안', '측정', '추정', '지원 안 됨' 같은 짧은 상태
- 하지 않을 것: 클릭 동작

## 데이터

<a id="table"></a>
### 표 · `table`

- **Qt**: `QTableView / QTreeView(평면) + QHeaderView` — 구현: 스타일(KokageStyle) · 위젯 `Kk::ItemDelegate` · 훅 `CE_HeaderSection`, `PE_PanelItemViewRow`, `PE_PanelItemViewItem`
- **구성**: 머리글(caption 12/500 textSub, 정렬 ▲▼) / 행(36, compact 28) / 숫자 열 오른쪽 정렬 + tnum / 선택 행: selection + 왼쪽 3px 막대(뷰에 포커스 있을 때)
- **치수**: header 32 · row 36 (compact 28) · cellPaddingX 12 · grid 가로 1px line만, 세로선 없음 · zebra 쓰지 않음

| 상태 | 값 |
|---|---|
| `rowHover` | bg: rowHover |
| `rowSelected` | bg: selection, bar: accentDeco 3px |
| `rowSelectedInactive` | bg: selection, 막대 없음 |
| `focusCell` | ring: focus 1px 안쪽 |
| `sorted` | header: text + 화살표 |
| `disabledRow` | fg: disabled |

동작
- 머리글 클릭 정렬, 다시 누르면 반대
- Ctrl/Shift 다중 선택, 오른쪽 클릭 메뉴
- 1,000행 이상은 지연 로딩, 정렬은 모델에서

접근성
- 행 요약 accessibleText

- 하지 않을 것: 셀 안 단추 여러 개 — 행 메뉴로

<a id="list"></a>
### 리스트 · `list`

- **Qt**: `QListView + Kk::ItemDelegate` — 구현: delegate
- **구성**: 앞: 아이콘 32 또는 체크박스 / 첫 줄 bodyStrong, 둘째 줄 small textSub / 뒤: 값/태그/단추 하나
- **치수**: row 52 (두 줄), 36 (한 줄) · paddingX 12 · iconGap 12 · divider 1px line, 아이콘 뒤부터

| 상태 | 값 |
|---|---|
| `hover` | bg: rowHover |
| `selected` | bg: selection |
| `focus` | ring: focus |
| `disabled` | fg: disabled |

동작
- ↑/↓, Space 체크, Enter 열기

<a id="tree"></a>
### 트리 · `tree`

- **Qt**: `QTreeView` — 구현: 스타일(KokageStyle) · 훅 `PE_IndicatorBranch`
- **구성**: 펼침 ▸/▾ 16 / 들여쓰기 20/단계 / 아이콘 16 + 글자 / 연결선 없음
- **치수**: row 32 · indent 20 · branch 16

| 상태 | 값 |
|---|---|
| `hover` | bg: rowHover |
| `selected` | bg: selection, bar: accentDeco 3px |
| `expanded` | chevron: ▾ |
| `loading` | 하위 항목 불러오는 중: 펼침 자리에 불확정 표시 |

동작
- → 펼치기/첫 자식, ← 접기/부모, * 모두 펼치기

- 하지 않을 것: 5단계 넘는 깊이 — 경로 표시와 함께

<a id="chart"></a>
### 그래프 · `chart`

- **Qt**: `QWidget(paintEvent) — Qt Charts 미사용` — 구현: 공통 위젯 · 위젯 `Kk::LineChart, Kk::BarMeter, Kk::Sparkline`
- **이유**: Qt Charts 추가 의존성 없이 QPainter로 그림. 갱신 주기 1초 이상, 보이지 않을 때 타이머 정지
- **구성**: 제목은 카드 머리에 / y축 하나, 눈금 3~5개(caption textSub) / 가로 격자 1px chartGrid / 선 2px, 아래 채움 12% (선택) / 범례(2계열 이상), 마지막 값 직접 표시 / 가리키면 세로선 + 툴팁
- **치수**: height 160 ~ 220 · lineWidth 2 · marker 8 · barRadius 4 · gap 2

| 상태 | 값 |
|---|---|
| `default` | series: chart[0..3] |
| `hover` | crosshair: strokeStrong 1px, tooltip: tooltip 컴포넌트 |
| `empty` | view: stateView.empty (작게) |
| `paused` | 창이 가려지면 수집 중지 — '일시 정지됨' caption |

동작
- 시간 범위는 세그먼트(1분/10분/1시간)
- 색만으로 계열 구분 금지 — 범례/직접 라벨

접근성
- 표 보기로 전환 가능(같은 데이터)

- 할 것: 단위 표기 (%, W, MB/s)
- 하지 않을 것: y축 두 개
- 하지 않을 것: 3D, 그라데이션 무지개

## 피드백

<a id="progress"></a>
### 진행률 · `progress`

- **Qt**: `QProgressBar` — 구현: 스타일(KokageStyle) · 훅 `CE_ProgressBarGroove`, `CE_ProgressBarContents`
- **속성**: `kkVariant`=bar|meter
- **구성**: 트랙 6 (thin 4) / 채움 / 라벨(위 왼쪽) + 값(위 오른쪽, tnum)
- **치수**: height 6 · thin 4 · radius pill

| 변형 | 설명 |
|---|---|
| `determinate` | 실제 비율이 있을 때만 |
| `indeterminate` | 비율을 모를 때. 30% 길이 막대가 1.2초 주기로 이동, 줄이기 설정 시 정지한 줄무늬 + '진행 중' 글자 |
| `meter` | 용량/배터리처럼 '양'을 보여 줌. 경고 구간에서 warning/danger로 바뀌고 글자도 함께 |

| 상태 | 값 |
|---|---|
| `default` | track: track, fill: accentDeco |
| `paused` | fill: textSub |
| `error` | fill: danger, text: 오류 문구 |
| `done` | fill: success, text: 완료 |

동작
- 가짜 비율·강제 지연 금지
- 예상 남은 시간은 '약'을 붙임

접근성
- accessibleValue

- 하지 않을 것: 원형 스피너 남용

<a id="scrollbar"></a>
### 스크롤바 · `scrollbar`

- **Qt**: `QScrollBar` — 구현: 스타일(KokageStyle) · 훅 `CC_ScrollBar`, `SH_ScrollBar_Transient(쓰지 않음)`
- **구성**: 손잡이만 (화살표 없음) / 트랙은 hover 때만
- **치수**: idle 6 (손잡이) · hover 10 · gutter 12 (내용과 겹치지 않음 — 레이아웃 흔들림 방지) · minHandle 32 · radius pill

| 상태 | 값 |
|---|---|
| `idle` | handle: border |
| `hover` | handle: strokeStrong, track: surfaceSunken |
| `pressed` | handle: textSub |
| `disabled` | 숨김 |

동작
- 항상 보임(겹치는 일시 스크롤바 아님) — 접근성과 예측 가능성

<a id="tooltip"></a>
### 툴팁 · `tooltip`

- **Qt**: `QToolTip` — 구현: 스타일(KokageStyle) · 훅 `PE_PanelTipLabel`
- **구성**: 틀(tooltipBg, 1px tooltipBorder, radius 7) / 글자 small 12 tooltipText / 선택적 단축키(textSub 계열)
- **치수**: paddingX 8 · paddingY 4 · maxWidth 320 · delayMs 600 · offset 8

| 상태 | 값 |
|---|---|
| `default` | 기본 |

동작
- 키보드 포커스 시에도 표시
- 핵심 정보는 툴팁에만 두지 않음

- 하지 않을 것: 툴팁 안 링크

<a id="notification"></a>
### 알림 · `notification`

- **Qt**: `lxqt-notificationd 팝업 (QSS) — 자체 앱은 org.freedesktop.Notifications로만 보냄` — 구현: config · 위젯 `themes/lxqt/*/lxqt-notificationd.qss`
- **구성**: 틀(surfaceRaised, 1px border, 반경 12, 그림자 없음) / 머리: 앱 아이콘 16 + 앱 이름 · 시각(caption) + 닫기 / 제목 bodyStrong / 본문 small textSub 최대 3줄 / 선택: 진행 막대(hint value), 동작 단추 sm 최대 2개
- **치수**: width 360 · padding 14 16 · gap 8 · position 오른쪽 위, 위쪽 띠 아래 8px, 쌓을 때 간격 8 · maxVisible 3

| 변형 | 설명 |
|---|---|
| `normal` | 기본 — 5초 뒤 닫힘 (설정값 따름) |
| `low` | 조용히 — 팝업 없이 미확인 목록에만 |
| `critical` | 닫을 때까지 유지, 왼쪽 3px danger 막대 + 아이콘 danger |
| `progress` | 같은 알림을 replaces_id로 갱신, 진행 막대 |
| `actions` | 동작 단추 최대 2개, 기본 동작은 알림 클릭 |

| 상태 | 값 |
|---|---|
| `default` | bg: surfaceRaised, border: border |
| `hover` | border: strokeStrong, timer: 정지 |
| `dnd` | 방해 금지: critical만 팝업, 나머지는 미확인 목록 + 트레이 notifications-disabled |
| `noCompositor` | 컴포지터가 꺼진 경우(시스템 모드 Lite 등) 둥근 모서리 바깥이 검게 보인다 → 반경 0 QSS로 바꿔 적용(테마 전환 도구가 합성 상태에 따라 선택) |

동작
- Desktop Notifications 규격 1.2. urgency=critical은 방해 금지에서도 표시
- 같은 앱 알림 3개 넘으면 '외 n개'로 묶음(미확인 목록)
- 알림 본문에 링크 · 마크업 최소화

접근성
- QAccessible::Alert (critical)
- 색만으로 긴급도 표시하지 않음 — 막대 + 아이콘 + 제목

- 할 것: 무엇이 일어났고 무엇을 할 수 있는지
- 하지 않을 것: 광고성 알림
- 하지 않을 것: 같은 내용 반복

## 대화상자

<a id="confirmdialog"></a>
### 확인창 · `confirmDialog`

- **Qt**: `QDialog` — 구현: 공통 위젯 · 위젯 `Kk::MessageDialog(kind=confirm)`
- **구성**: KWin 창(제목줄 32, 제목은 앱 이름) / 아이콘 32(선택) / 제목 subtitle 16/600 — 질문형 / 본문 body — 결과를 구체적으로 / 선택적 '다시 묻지 않기' 체크박스 / 단추: 오른쪽 정렬, [취소] [주 동작]
- **치수**: width size.dialog.default 440 (360~560) · padding 24 · titleGap 8 · buttonsGap 24 · buttonGap 8

| 변형 | 설명 |
|---|---|
| `confirm` | 되돌릴 수 있는 확인. 주 동작 primary |
| `destructive` | 되돌릴 수 없음. 주 동작 danger, 기본 포커스는 '취소' |

| 상태 | 값 |
|---|---|
| `default` | 기본 |

동작
- Esc = 취소, Enter = 기본 단추(위험 대화상자에서는 취소가 기본)
- 단추 글자는 '예/아니요' 대신 동작: '3개 지우기'

접근성
- QAccessible::Dialog, 제목이 창 이름

- 하지 않을 것: 스크림/반투명 배경

<a id="errordialog"></a>
### 오류창 · `errorDialog`

- **Qt**: `QDialog` — 구현: 공통 위젯 · 위젯 `Kk::MessageDialog(kind=error)`
- **구성**: danger 아이콘 32 / 무엇이 안 됐는지(제목) / 왜/어떻게 하면 되는지(본문) / 접을 수 있는 '자세히'(JetBrains Mono 12, surfaceSunken, 복사 단추) / 단추: [자세히 복사] … [닫기] [다시 시도]
- **치수**: width 480 · detailsMaxHeight 200

| 상태 | 값 |
|---|---|
| `collapsed` | 기본 |
| `expanded` | 기본 |

동작
- 오류 코드는 '자세히' 안으로
- 다시 시도 가능할 때만 그 단추

접근성
- QAccessible::Alert

- 할 것: 사용자 말로: '저장장치가 꽉 찼습니다'
- 하지 않을 것: 스택 추적을 본문에

<a id="permissiondialog"></a>
### 권한 요청창 · `permissionDialog`

- **Qt**: `polkit 인증 에이전트(lxqt-policykit) 화면 규격` — 구현: 스타일(KokageStyle) · 위젯 `Kokage 스타일이 lxqt-policykit 대화상자에 적용되도록 팔레트/스타일만 맞춤. 자체 에이전트는 만들지 않음`
- **구성**: 방패 아이콘 32 (accent) / 제목 '관리자 권한이 필요합니다' / 무엇을 하려는지: 앱 이름 + 동작(polkit message) / 계정 선택(관리자 여럿일 때 드롭다운) / 암호 입력(보기 단추, Caps Lock 경고) / '자세히': action id, 요청 프로그램 경로 / 단추: [취소] [인증]
- **치수**: width 440 · padding 24

| 상태 | 값 |
|---|---|
| `default` | 기본 |
| `verifying` | button: busy |
| `failed` | field: error '암호가 맞지 않습니다', shake: 없음 |
| `capsLock` | help: warning 'Caps Lock이 켜져 있습니다' |

동작
- 취소 = 원래 상태로, 앱은 '권한 거부됨' 인라인 알림
- 암호 필드는 붙여넣기 허용, 마스킹 기본

- 할 것: 요청 앱 아이콘과 이름을 항상 보여 줌
- 하지 않을 것: 앱 창 안에 가짜 암호 입력 — 반드시 polkit 에이전트 경유

## 상태 화면

<a id="stateview"></a>
### 상태 화면 · `stateView`

- **Qt**: `QWidget` — 구현: 공통 위젯 · 위젯 `Kk::StateView(kind, icon, title, text, action)`
- **구성**: 아이콘 48 (iconBase, 강조 한 부분) / 제목 title 16/600 / 문구 body textSub, 최대 너비 420, 가운데 / 선택적 동작 단추 1~2개
- **치수**: iconGap 16 · textGap 6 · actionGap 20 · compact 카드 안: 아이콘 32, 제목 subtitle 14

| 변형 | 설명 |
|---|---|
| `loading` | 데이터를 불러오는 중. 300ms 안에 끝나면 아무것도 표시하지 않음 → 넘으면 불확정 진행 + '불러오는 중'. 목록은 자리 표시 줄(정지한 회색 막대) 3~5개 |
| `empty` | 아직 내용 없음. 이유 + 할 수 있는 동작 하나 |
| `unsupported` | 이 기기/구성에서 지원 안 됨. 무엇이 없는지 + 확인 방법('자세히'). 꺼진 스위치로 위장하지 않음 |
| `error` | 불러오기 실패. 오류 요약 + [다시 시도] |
| `noPermission` | 권한 없음. [권한 요청] |

| 상태 | 값 |
|---|---|
| `default` | 기본 |

동작
- 상태 화면은 영역 단위(카드/본문)로, 앱 전체를 막지 않음

접근성
- 제목을 accessibleName

- 하지 않을 것: 귀여운 그림·이모지

<a id="permissiongate"></a>
### 권한 잠금 영역 · `permissionGate`

- **Qt**: `QFrame` — 구현: 공통 위젯 · 위젯 `Kk::PermissionGate(text, actionId) — polkit 인증 성공 시 unlocked 신호`
- **구성**: surfaceSunken 바탕 44 높이, 반경 8 / 자물쇠 아이콘 16 + 설명 body / 오른쪽 [잠금 해제] 단추 sm (자물쇠 아이콘)
- **치수**: height 44 · padding 0 10 0 14 · gapBelow 8

| 상태 | 값 |
|---|---|
| `locked` | controls: 아래 컨트롤 disabled — 켜진 값은 흐린 강조색으로 상태 유지 |
| `unlocking` | button: busy |
| `unlocked` | gate: 사라짐(또는 '잠금' 단추로 바뀜), controls: 활성 |
| `denied` | view: infoArea danger '권한이 거부되어 바꾸지 않았습니다' + [다시 요청] |

동작
- 시스템 전체에 영향 주는 설정 묶음 위에 한 번만
- 인증은 polkit 에이전트 창으로만 — 앱 안 암호 입력 금지
- 잠금 해제는 창을 닫거나 5분 지나면 다시 잠김

접근성
- 잠긴 컨트롤의 accessibleDescription에 '관리자 권한 필요'

- 할 것: 무엇을 바꾸려면 권한이 필요한지 적기
- 하지 않을 것: 권한이 없다고 페이지 전체를 숨기기

## 창 · 셸

<a id="windowframe"></a>
### 창 틀 (KWin) · `windowFrame`

- **Qt**: `KWin Breeze 장식 + KokageAzure*.colors` — 구현: config · 위젯 `kdeglobals [WM] 색, breezerc`
- **구성**: 제목줄 32 (surface), 제목 subtitle 14/600 가운데 아님 — 왼쪽 정렬 / 오른쪽 단추: 최소화·최대화·닫기 (hit 28) / 1px border 창 테두리, 그림자 없음 (ShadowSize=0) / 비활성: 제목줄 window, 글자 textSub
- **치수**: titlebar 32 · buttonHit 28 · radius Breeze 장식 기본값 — KWin 6.3.6 · Breeze 6.3.5에 반경 설정 키 없음(PR #10 KNOWN_ISSUES). 시안의 12는 참고값 · border 1 · titleFont KWin은 QFontDatabase::TitleFont를 요청 — kdeglobals 값만으로 실측 확정 불가, 실제 캡처로 확인 · shadow Breeze 작은 그림자(ShadowSize) 허용 여부는 Codex 결정 — 디자인 기준은 그림자 없이도 1px 테두리로 구분되는 것

| 상태 | 값 |
|---|---|
| `active` | bg: surface, fg: text |
| `inactive` | bg: window, fg: textSub |
| `closeHover` | bg: dangerFill, fg: onDanger |

동작
- 앱은 클라이언트 측 장식을 쓰지 않음

- 하지 않을 것: 앱 안에 가짜 제목줄

<a id="appshell"></a>
### 앱 셸 · `appShell`

- **Qt**: `QMainWindow` — 구현: 공통 위젯 · 위젯 `Kk::AppShell(sidebar, header, content, statusBar)`
- **구성**: 사이드바(선택) / 페이지 머리: 제목 pageTitle 20 + 보조 문구 + 오른쪽 동작(검색/주 단추) / 본문: 카드·표·목록, 최대 너비 880(설정류) 또는 꽉 참(파일·표) / 선택적 상태 표시줄 28 (small textSub)
- **치수**: pageMargin 24 · headerHeight 72 · sectionGap 24 · statusBar 28

| 상태 | 값 |
|---|---|
| `narrow` | < 720: 사이드바 접힘, 머리 동작은 ⋯ 메뉴 |

동작
- 모든 자체 앱이 같은 셸 사용 — 새 앱은 페이지만 만든다

접근성
- F6로 사이드바 ↔ 본문 이동

<a id="launcher"></a>
### 앱 런처 · `launcher`

- **Qt**: `lxqt-panel fancymenu 플러그인 (QSS + 설정)` — 구현: config · 위젯 `lxqt-panel.qss #FancyMenu 계열 선택자 (Codex 확인)`
- **구성**: 팝업(surfaceRaised, 1px border, 반경 12) / 위: 검색창 / 왼쪽: 앱 목록(타일 28 + 이름 + 설명) / 오른쪽: 범주(즐겨찾기 · 모든 앱 · 범주들) / 아래: 사용자 · 잠금 · 로그아웃 · 절전 · 전원
- **치수**: width 640 · height 520 · appRow 44 · categoryRow 36 · anchor 위쪽 띠 '코카게' 칩 아래 4px

| 상태 | 값 |
|---|---|
| `default` | category: 즐겨찾기 |
| `searching` | list: 검색 결과 — 앱 + 설정 페이지 |
| `noResult` | view: stateView.empty compact |

동작
- Super 키로 열기, 바로 검색 입력
- ↑↓ 앱, ←→ 범주, Enter 실행, Esc 닫기

- 하지 않을 것: 웹 검색 · 광고 · 상시 인덱싱

<a id="candidatewindow"></a>
### 입력기 후보 창 · `candidateWindow`

- **Qt**: `Fcitx5 classicui 테마` — 구현: config · 위젯 `themes/fcitx5/Kokage-Azure-*/theme.conf + SVG`
- **구성**: 틀(surfaceRaised, 1px border, 반경 8) / 입력 중 글자(preedit) — 앱 안 밑줄 표시가 기본 / 후보: 번호(caption textSub) + 글자(14) / 선택 후보: accent 바탕 + onAccent 글자 / 쪽 넘김 ‹ ›
- **치수**: candidateGap 12 · padding 6 10 · font Pretendard Variable 11pt (한자는 Noto Sans CJK KR 폴백)

| 상태 | 값 |
|---|---|
| `default` | 기본 |
| `selected` | bg: accent, fg: onAccent |
| `imSwitch` | 입력기 바꿀 때 커서 옆에 '한국어 · 한글' 1초 표시 |

동작
- 한글 입력은 앱 안에서 조합(밑줄), 후보 창은 한자 변환 등 후보가 있을 때만

- 하지 않을 것: 반투명 · 블러
