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

## v3 (PR #13) — 셸 · 아이콘 · GRUB · 복구

| 항목 | Codex 확인 |
|---|---|
| 트레이 아이콘 이름 | nm-tray · lxqt-powermanagement · lxqt-panel 볼륨 · blueman · fcitx5가 요청하는 실제 이름. 빠진 이름은 별칭 추가 요청 |
| lxqt-powermanagement | '테마 아이콘' 사용 설정 권장(내장 그림 대신) |
| 폴더 · 파일 아이콘 | PR #10의 임시 places/mimetypes 세트를 이 세트로 교체. 16px(선) / 32px 이상(채움) 디렉터리 범위가 PCManFM-Qt 목록 · 아이콘 보기에서 의도대로 고르는지 |
| fancymenu | QSS 객체 이름, 아래 줄 사용자 · 전원 단추 가능 여부, 설정 페이지 검색 노출 |
| lxqt-notificationd | QSS 선택자로 critical 왼쪽 막대 표현 가능 여부(불가하면 아이콘 · 제목 색만), 미확인 목록 화면 구조 |
| Fcitx5 | `theme.conf` 키 대조, SVG 이미지 로딩(librsvg pixbuf 로더), `UseDarkTheme`로 모드 따라가기 |
| GRUB | `src/*.svg` → PNG 변환, JetBrains Mono `.pf2` 3종 생성, `GRUB_THEME` · `GRUB_GFXMODE=auto`, ISO EFI 메뉴 적용, isolinux 색 |
| 복구 화면 | KWin 응답 없음 대화상자 문구(번역) · 업데이트 중단 감지 조건 · 배터리 위험 동작(최대 절전 지원 여부) |
| 글자 로고 | 윤곽선 SVG라 글꼴 의존 없음. 설치 프로그램 · 정보 화면 · 웹에 사용 |

생성기 실행에는 글꼴 원본 파일이 필요하다(`build_shell.py`, `outline.py` 머리말). 저장소에는 글꼴 파일을 넣지 않는다.

## v4 (PR #14) — Control Center 나머지 페이지 · 세션 끝내기 · 화면 캡처 · 도크 검토

- Control Center 정보 구조 12페이지와 PR #10 id 대응, 페이지별 "디자인 / 현재 구현 / 필요한 것" 표: `screens/control-center/README.md`
- 새 id 2개 제안: `input`(audio에서 분리), `accounts`(새 페이지). `system`과 `hardware`는 탭으로 합침
- 새 컴포넌트 `permissionGate`(권한 잠금 영역) — 시스템 전체 설정 위에 한 번, polkit 인증 후 활성
- PR #10 KNOWN_ISSUES 반영: KWin 창 반경은 Breeze 기본값으로 규격 수정, 무컴포지터 알림은 반경 0 QSS, Plymouth 서비스명 → 문구 표(`system/README.md` 3절), 잠금 시계 그림자 없음
- Light 2× 도크 겹침 검토: `review/README.md` — 도크 자리 예약, 작업 공간 < 640이면 한 줄 띠 배치, 창 크기 · 위치는 작업 공간 안, 1920×1200 기본 배율 150%
- 계정 페이지는 보안 검토가 먼저다. 1단계는 내 계정 정보 + 암호 변경만 권장

## 이번에 하지 않은 것 (다음 디자인 작업)

- 앱별 브랜드 아이콘 이외의 나머지 앱 아이콘(계산기 · PDF 뷰어 · 압축 · 캡처 등) 정리
- 시스템 모드 페이지 다듬기(PR #10 KNOWN_ISSUES "긴 상태 정보와 버튼 배치"), 기본 앱 페이지
- '한 줄 띠' 배치의 바탕화면 · 런처 위치 세부
