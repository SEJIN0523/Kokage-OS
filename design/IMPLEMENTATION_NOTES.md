# Codex 확인 사항 — 디자인 v2 (UI Kit · 시스템 화면)

디자인 담당(Claude)이 남기는 구현 메모. 결정은 Codex가 실측 · 확인 뒤 내리고, 결과를 알려 주면 토큰이나 시안을 고친다.
이 PR은 `design/` · `themes/`만 바꾸며 `config/`, `native/`, PR #10 브랜치는 건드리지 않는다.

## 기준 환경

- **LXQt + KWin X11** (PR #10 `feat/lxqt-kwin-preview`). Plasma Workspace 미사용. 앞으로의 시안은 모두 이 기준.
- 창 장식: KWin Breeze + `themes/kwin/KokageAzure{Dark,Light}.colors`. 그림자 0(PR #10 정책 유지). 제목줄 32, 단추 hit 28.
- Openbox 테마(`themes/openbox/`)는 main 브랜치용으로 남겨 두되 더 다듬지 않는다.

## 우선순위 높은 확인

1. **토큰 교체**: PR #10의 `design/azure.tokens.json`, `usr/share/kokage/azure/palettes.json` 값을 `tokens/kokage-ui-tokens.json`으로 바꾼다. 키 대응표는 `UI_KIT.md` 6절. 잠금 화면 틀림 색 `#CD877C` → danger 토큰.
2. **라이트 포커스 색 변경**: v1의 라이트 focus `#5195E1`은 창 바탕 대비 2.92:1로 기준 미달 → v2에서 `#2F6DB8`. v1 QSS를 쓰고 있다면 다시 생성한 파일로 교체.
3. **입력 경계**: 입력창 · 체크박스 · 라디오 · 스위치(끔) 테두리는 `strokeStrong`(라이트 #768AA6, 다크 #6B7DA0, 3:1 이상). 장식선 `border`와 구분.
4. **글꼴 패키지**: `fonts-pretendard`(Debian 13 main) 전환 검토, 같은 이름 중복 등록 금지, Plymouth 글꼴 방식 결정(`TYPOGRAPHY.md` 3절 — 서브셋 시 RFN 때문에 이름 변경 필수).
5. **배율 경로 하나로**: Xft.dpi 기준, `QT_SCALE_FACTOR`와 중복 금지, greeter `xft-dpi`, GTK 2x 조합(`I18N_HIDPI.md` 1절).

## 구현하면서 확인할 키 · 기능 (디자인이 확인하지 못함)

| 항목 | 확인할 것 |
|---|---|
| LXQt `lxqt.conf` `[Palette]` 키 이름 | Debian 13 LXQt 2.x 실제 키(`window_color` 등)와 일치하는지 |
| `panel.conf` `ownIcon`/`icon`, worldclock `customFormat` | 키 이름, 한국어 형식 문자열 표시 |
| KWin Breeze 제목줄 반경 · 글꼴 | `kdeglobals [WM] activeFont`, Breeze 버전의 반경 설정 지원 여부 |
| lightdm-gtk-greeter | `round-user-image`, `xft-dpi`, `indicators`의 `~layout` 사용 가능 여부, GTK CSS 선택자 이름 |
| i3lock-color | Caps Lock 표시 인수, 날짜 형식의 `%-m` 동작 |
| Plymouth | 1x/2x 로고 선택 조건, 암호 입력 상자 스프라이트 |
| Qt 버전 | `QFont::setFeature("tnum")` 사용 가능 여부(Qt 6.7+) |
| polkit 에이전트 | lxqt-policykit 대화상자에 KokageStyle · 팔레트가 적용되는지(권한 요청창 규격) |

## 저장소 규칙과 관련된 것

- main의 `scripts/check-source.py`는 PNG 같은 바이너리를 LF 검사에서 실패시킨다. 그래서 디자인 원본은 모두 SVG/JSON/MD다. PNG가 필요하면 빌드 단계에서 `rsvg-convert`(또는 `build_assets.py --png`)로 만든다.
- 생성기(`design/tools/*.py`)는 표준 라이브러리만 쓴다. `build_ui.py`는 Pillow가 있으면 Pretendard로 글자 폭을 재고, 없으면 근사값을 쓴다(시안 배치만 조금 달라짐).
- 제안: CI 경량 검사에 `python3 design/tools/build_assets.py --check` 추가.

## 이번에 하지 않은 것 (다음 디자인 작업)

- 트레이 상태 아이콘 전체 세트, 폴더 · 파일 형식 아이콘 정리(PR #10의 아이콘 세트와 합치기)
- Fcitx5 후보 창 테마, 알림(lxqt-notificationd) 상세, 런처(fancymenu) 화면
- 글자 로고 윤곽선 SVG(M PLUS Rounded 1c 원본 필요)
- GRUB 메뉴 테마
