# Kokage OS 디자인 시스템 — Kokage Azure

디자인 담당: Claude · 개발 담당: Codex. 기준 환경은 **LXQt + KWin (X11)**, Qt 6 Widgets.
원본 시안은 Claude 디자인 캔버스 "코카게 OS 디자인 시안"이며, 이 폴더는 확정 결과와 구현 규격이다.

| 문서 | 내용 |
|---|---|
| 이 문서 | 원칙, 로고, 색, 아이콘 |
| [`components/README.md`](components/README.md) | **공통 컴포넌트 30종 규격**과 상태별 예시, 화면별 재사용 표 |
| [`screens/`](screens/) | 대표 화면 5종 (Control Center, 파일, 시스템 모니터, 배터리, 소프트웨어) × 라이트/다크 |
| [`system/README.md`](system/README.md) | 로그인 · 잠금 · Plymouth 부팅/종료 · 설치 · **GRUB · 오류/복구** 화면 |
| [`shell/README.md`](shell/README.md) | 트레이 상태 아이콘 · 앱 런처 · 알림 · 입력기(Fcitx5) |
| [`screens/control-center/README.md`](screens/control-center/README.md) | **Control Center 12페이지 구조 · 시안 · 상태 패턴 · 구현 구분**, 세션 끝내기, 화면 캡처 |
| [`review/README.md`](review/README.md) | 디자인 검토 기록 — Light 2× 도크 겹침 |
| [`icons/sheets/`](icons/sheets/) | 아이콘 검수 시트 — 상태 120여 개, 폴더 · 파일 형식 · 장치 |
| [`logo/wordmark/`](logo/wordmark/sheet.svg) | 글자 로고 · 로고 조합 (윤곽선) |
| [`UI_KIT.md`](UI_KIT.md) | Qt 6 Widgets 공통 UI Kit 구현 안내 (Codex) |
| [`TYPOGRAPHY.md`](TYPOGRAPHY.md) | 글꼴 런타임 적용 · 라이선스 |
| [`I18N_HIDPI.md`](I18N_HIDPI.md) | 다국어 · HiDPI |
| [`IMPLEMENTATION_NOTES.md`](IMPLEMENTATION_NOTES.md) | Codex 확인 사항 · 기술 제약 |
| [`contrast-report.md`](contrast-report.md) | 명도 대비 검사 (자동 생성) |

| 대표 화면 | 라이트 | 다크 |
|---|---|---|
| Control Center (모양) | [보기](screens/control-center-light.svg) | [보기](screens/control-center-dark.svg) |
| 배터리 관리 | [보기](screens/battery-light.svg) | [보기](screens/battery-dark.svg) |
| 파일 탐색기 | [보기](screens/files-light.svg) | [보기](screens/files-dark.svg) |
| 시스템 모니터 | [보기](screens/system-monitor-light.svg) | [보기](screens/system-monitor-dark.svg) |
| 소프트웨어 관리 | [보기](screens/software-light.svg) | [보기](screens/software-dark.svg) |

![Control Center](screens/control-center-dark.svg)

![overview](preview/overview.svg)

## 원칙

1. **어두운 화면이 기본.** OLED는 검은 화소가 꺼져 전력을 덜 쓴다. 기본 앱 타일과 배터리 자동 전환은 다크를 우선한다. 절전 효과는 실측 전까지 주장하지 않는다.
2. **효과 대신 선.** 블러 · 그림자 · 반투명을 쓰지 않는다. 1px 테두리와 명도 차이로만 구분한다.
3. **움직임 최소.** 120ms 이하의 짧은 전환만 쓴다.
4. **얇은 위쪽 띠.** 34px 패널을 위에 두고 배터리 % · 소모 전력 · 남은 시간을 늘 보여 준다.
5. **색은 코카게 블루 #5195E1과 남색.** 공개 이미지 색과 모티브(물방울 · 그늘)만 빌려 새로 그렸다. 캐릭터 그림, 공식 로고, 의상 문양은 쓰지 않으며 공식 협업으로 오인되게 표현하지 않는다.

## 로고 — 해 속의 그늘 (다듬은 안, 확정)

해(원) 안에 물방울 모양 그늘을 비워 낸 단색 심볼. 물방울은 원 하나와 꼭짓점에서 그은 접선 두 개로 작도한다.

| 요소 | 값 (100 격자) |
|---|---|
| 해 | 중심 (50, 50), 반지름 40 |
| 물방울 | 원 중심 (50, 55), 반지름 16, 꼭짓점 y 21 → 무게중심 y ≈ 50.8 |
| 테두리 두께 비율 | 위 : 아래 : 옆 = 1 : 1.7 : 2.2 |
| 16~24px 전용 | 해 반지름 47, 물방울 (50, 56) 반지름 19, 꼭짓점 y 16 |

![construction](logo/kokage-construction.svg)

| 파일 | 쓰임 |
|---|---|
| `logo/kokage-mark.svg` | 밝은 바탕, #5195E1 |
| `logo/kokage-mark-on-dark.svg` | 어두운 바탕, #5195E1 → #A8D8F6 세로 그라데이션 |
| `logo/kokage-mark-small.svg`, `-small-on-dark.svg` | 16~24px (어두운 패널은 물빛 #A8D8F6) |
| `logo/kokage-mark-mono.svg`, `-white.svg`, `-current.svg` | 한 색 인쇄 · 블루 바탕 · 글자색 따라가기 |
| `logo/kokage-app-tile-navy.svg` | **기본 앱 아이콘** (다크 우선) |
| `logo/kokage-app-tile-blue.svg` | 설치 USB · 웹 |
| `logo/kokage-app-tile-sky.svg` | 라이트 테마 |

쓰는 법

- 둘레 여백은 물방울 지름(로고 크기의 32%) 이상.
- 24px 이하에서는 반드시 `small` 변형을 쓴다. 기본형은 물방울이 뭉개진다.
- 회전 · 늘이기 · 테두리 추가 · 그림자 금지. 물방울만 따로 떼어 쓰지 않는다.
- 글자와 함께: 간격은 로고 크기의 30%. 라틴은 소문자 `kokage`(M PLUS Rounded 1c ExtraBold), 한글은 `코카게 OS`(Noto Sans KR ExtraBold, OS만 Medium · 물빛). 윤곽선 SVG는 `logo/wordmark/`.

## 색

| 이름 | 값 | 쓰임 |
|---|---|---|
| 코카게 블루 | `#5195E1` | 로고, 넓은 면, 진행 막대, 어두운 바탕 강조 |
| 진한 블루 | `#2F6DB8` | 밝은 바탕의 글자 · 링크 · 채움 단추 |
| 남색 | `#1C2747` | 그늘, 제목, 다크 면, 기본 앱 타일 |
| 밤 | `#0C1222` | 다크 바탕 |
| 물빛 | `#A8D8F6` | 로고 그라데이션 끝, 다크 글자 강조 |
| 옅은 물빛 | `#E4F3FD` | 라이트 선택 줄, 안내 |
| 리본 검정 | `#15171C` | 라이트 본문 |
| 흰 꽃 | `#FBFCFE` | 라이트 바탕 |

**#5195E1은 흰 바탕의 작은 글자에 쓰지 않는다**(3.1:1). 밝은 바탕의 글자 · 단추는 #2F6DB8(5.3:1).
상태는 색만으로 구분하지 않는다(밑줄, 아이콘, 글자 병행).

테마별 전체 값은 [`tokens/kokage-tokens.json`](tokens/kokage-tokens.json)이 원본이다.
마스터 플랜 5.1의 제안 팔레트(#192B4B, #A8D0EF 등)는 이 토큰 값으로 대체한다.

### 테마

| 테마 | 상태 | 성격 |
|---|---|---|
| **Kokage Azure** (코카게) | 기본 · 이번 PR에 산출물 포함 | 공식 색과 남색 |
| Droplet (물방울) | 토큰만 | 하늘색, 맑고 가벼움 |
| Deep Night (깊은 밤) | 토큰만 | 다크가 거의 검정, OLED에 가장 유리 |
| White Flower (흰 꽃) | 토큰만 | 무채색 |
| Ribbon (리본) | 토큰만 | 고대비 접근성 |

선택 테마는 마스터 플랜에 따라 Azure 적용과 자원 측정 이후, 부담이 작을 때만 산출물을 만든다
(`build_assets.py`에 테마 키만 넘기도록 확장하면 된다).

v2에서 상태색(hover · pressed · 위험 · 툴팁 · 알림 바탕), 입력 경계 `strokeStrong`, 차트 4색을 추가했고, 라이트 포커스 색을 #2F6DB8로 바꿨다(#5195E1은 창 바탕 대비 2.92:1).
대비 검사 결과: [`contrast-report.md`](contrast-report.md) — 의도된 금지 사례 외 전부 PASS. 차트 색은 색각 이상 구분(인접 쌍 ΔE ≥ 8)까지 검증.

## 글꼴

UI는 **Pretendard Variable**, 고정폭은 **JetBrains Mono**, 한자 · 가나 폴백은 **Noto Sans CJK**. 로고 글자만 M PLUS Rounded 1c(윤곽선, OS에 설치 안 함).
본문 13px = 9.75pt. 역할별 크기와 런타임 적용 · 라이선스는 [`TYPOGRAPHY.md`](TYPOGRAPHY.md).

## 모양 · 간격

- 간격 4px 단위(2 · 4 · 6 · 8 · 12 · 16 · 20 · 24 · 32 · 40 · 48), 페이지 여백 24, 카드 안쪽 16.
- 반경: 체크박스 5 · 메뉴 항목 6 · 툴팁 7 · 컨트롤 8 · 카드/창/대화상자 12 · 아이콘 타일 24.
- 컨트롤 높이 28 / 32 / 40, 행 36 (빽빽 28, 두 줄 52), 제목줄 32, 패널 34, 사이드바 224.
- 선 1px, 포커스 링 2px(간격 2), 선택 막대 3px, 탭 · 작업 표시줄 밑줄 2px.

## 아이콘

24px 격자 · 선 1.8 · 둥근 끝 · **아이콘마다 강조색은 한 부분만**.

- `icons/glyphs/` — 앱 글리프 10개 원본(기본 선 currentColor, 강조 #5195E1).
- `icons/tray/` — 위쪽 띠용 한 색 글리프 5개(와이파이 · 소리 · 블루투스 · 배터리 · 전원), 선 2.
- 테마용 완성본은 `themes/icons/Kokage-Azure-{Light,Dark}`.

트레이 아이콘은 상태(신호 세기, 음량, 충전량)마다 그림이 따로 필요하므로 이번에는 원본만 두고
아이콘 테마에는 넣지 않았다. 일부 상태만 바꾸면 Breeze와 섞여 보이기 때문이다.

## 재생성

```sh
python3 design/tools/build_assets.py          # 1. 로고 · 테마 파일 · 대비 보고서
python3 design/tools/build_icons.py           # 2. 아이콘 테마(앱 외 상태 · 장소 · 파일 형식 · 장치)와 index.theme
python3 design/tools/build_ui.py              # 3. 컴포넌트 시트 · 대표 화면 · 시스템 화면 · 규격 문서
KOKAGE_FONT_DIR=~/kokage-fonts python3 design/tools/build_shell.py  # 4. 셸 · GRUB · 복구 · 글자 로고(글꼴 파일 필요)
python3 design/tools/build_cc.py              # 5. Control Center 페이지 · 상태 · 세션 끝내기 · 화면 캡처 · 도크 검토
python3 design/tools/build_assets.py --png    # + build/design/에 PNG (rsvg-convert 필요, 커밋 안 함)
python3 design/tools/build_assets.py --check  # 대비 기준만 검사
```

표준 라이브러리만 쓴다. 저장소 검사(`scripts/check-source.py`)가 PNG 같은 바이너리를 막으므로 원본은 모두 SVG/텍스트다. 산출물은 손으로 고치지 말고 토큰이나 스크립트를 고친다.

## 남은 일

[`IMPLEMENTATION_NOTES.md`](IMPLEMENTATION_NOTES.md)의 "이번에 하지 않은 것" 참조.
