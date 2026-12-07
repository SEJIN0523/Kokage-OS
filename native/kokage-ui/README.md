# Kokage UI Kit (Qt 6 Widgets)

Kokage 자체 앱이 함께 쓰는 C++ 정적 라이브러리. 디자인 원본(`design/tokens`, `design/components`, `design/tools/kit.py`)에서 만든 값으로 컴포넌트를 직접 그린다.

| 파일 | 내용 | 만드는 방법 |
|---|---|---|
| `tokens.h` | 치수 · 반경 · 글자 역할 · Qt 팔레트 · 모드별 의미 색(`lightColors`/`darkColors`) | `python3 scripts/generate-ui-header.py` (생성물) |
| `icondata.h` | 24 격자 선 아이콘 60종 — 시안과 같은 경로를 M/L/C/Z 절대 좌표로 정리 | `python3 scripts/generate-ui-icons.py` (생성물) |
| `kit.h` · `kit.cpp` | 컴포넌트 | 손으로 작성 |
| `widgets.h` · `widgets.cpp` | v2 API(`label`, `card`, `Sidebar`, `applyAppearance`) — 호환용으로 유지 | 손으로 작성 |
| `check.cpp` | 두 번째 소비자 겸 검사 (`scripts/check-native-kit.sh`) | |

## 원칙

- **스스로 그린다**: 모든 컴포넌트가 `paintEvent`에서 토큰 색으로 그린다. Fusion · Breeze · Kokage 스타일 어느 쪽이든 같은 모습이고, 스타일 플러그인이 없어도 무너지지 않는다.
- **moc 없음**: `Q_OBJECT`를 쓰지 않는다(기존 `build-control.sh`가 g++만 쓴다). 알림은 `std::function` 콜백(`onChanged`).
- **색은 그릴 때 고른다**: 위젯 팔레트의 Window 밝기로 라이트/다크를 판단하고 `colors(widget)`에서 의미 색을 읽는다. 테마를 바꾸면 다시 그리기만 하면 된다.
- **QtSvg 의존 없음**: 아이콘은 `QPainterPath` 선으로 그린다. 배율과 색에 상관없이 선명하다.
- **배율**: 크기는 논리 px, 글자는 pt 역할(`Tokens::body` 9.75pt = 96 dpi에서 13px). Xft.dpi와 장치 픽셀 비율을 Qt가 처리한다.
- **접근성**: 선택 가능한 항목(사이드바, 탭, 분할 단추)은 각각 `QAbstractButton`이라 이름 · 상태가 보조 기술에 전달된다. 목록 하나가 Tab 정지점 하나이며 화살표로 이동한다. 키보드 포커스는 2px 포커스 링(테두리 안쪽).
- **움직임**: 불확정 진행 막대만 움직이며, 보일 때만 타이머가 돈다. `KOKAGE_REDUCE_MOTION` 또는 스타일의 애니메이션 0이면 멈춘다.

## 컴포넌트 (components.json id → 클래스)

| 규격 | 클래스 | 비고 |
|---|---|---|
| button | `Button` (Primary · Secondary · Subtle · Danger, Small/Medium/Large, 아이콘, busy) | |
| iconButton | `IconButton` | 도구 설명 = 접근성 이름 |
| switch | `Switch` | 36×20 트랙, 40×24 영역 |
| segmented | `Segmented` | 좌우 화살표, 항목별 사용 안 함 |
| dropdown | `Dropdown` (QComboBox) | 목록은 스타일 기본 |
| slider | `Slider` (QSlider) | 누른 곳으로 이동 |
| tabs | `Tabs` | 밑줄 2px |
| progress | `ProgressBar` | 값 · 불확정, 톤 |
| tag · badge | `Tag` | neutral · accent · success · warning · danger |
| infoArea | `InfoBar` | 톤 아이콘 + 제목 + 본문 + 동작 |
| card · settingRow | `Card`, `SettingRow` | `Card::addRow`가 구분선 관리 |
| stat | `StatTile` | 값 + 단위(기준선 정렬) + 보조 문구 |
| properties | `PropertyList` | 값은 선택 가능 |
| stateView | `StateView` (Loading · Empty · Unsupported · Error · Permission, 가운데 / 한 줄) | |
| permissionGate | `PermissionGate` | |
| sidebar | `NavSidebar` | 묶음 제목, 배지, 좁은 폭(아이콘만) |
| pageHeader | `PageHeader` | 제목 + 보조 제목(기준선) + 동작 |
| — | `Page`, `FlowRow` | 스크롤 페이지(내용 폭 880 상한), 폭에 따라 줄 바꿈하는 행 |

## 검증

- `scripts/check-native-kit.sh native/kokage-control`: 팔레트 · 아이콘 렌더 · 내비게이션 · 컨트롤 크기 검사.
- `kokage-control --sample-data design/screens/control-center/sample-data --theme light --size 1230x694 --capture <폴더>`: 모든 페이지를 PNG로 저장해 시안(`design/screens/control-center/*.svg`)과 비교한다. CI(`native.yml`)가 라이트/다크 × 3크기를 아티팩트로 올린다.
