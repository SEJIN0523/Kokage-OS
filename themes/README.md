# Kokage OS 테마 — 적용 안내 (Codex용)

> v2 기준 환경은 **LXQt + KWin X11**(PR #10). 창 장식은 `kwin/KokageAzure*.colors`가 기본이고, `openbox/`는 main 브랜치용으로만 남긴다.
> 글꼴은 Pretendard Variable(`design/TYPOGRAPHY.md`) — 아래 v1 예시의 글꼴 줄은 그 문서를 따른다.

이 폴더는 디자인 산출물만 담는다. **ISO 레시피(`config/`)에는 아직 연결하지 않았다.**
마스터 플랜 5.1에 따라 LXQt 기준선 검증 이후, 적용 전후 자원 비교와 함께 Codex가 연결한다.
모든 파일은 `design/tools/build_assets.py`가 `design/tokens/kokage-tokens.json`으로 만든 생성물이다. 직접 고치지 말고 토큰 · 스크립트를 고친 뒤 다시 생성한다.

검증 상태: 파일 생성 · 대비 계산 **IMPLEMENTED**. LXQt/Openbox/KWin에서의 실제 표시 **NOT TESTED**.

## 파일과 설치 위치

| 저장소 | 설치 위치 (`config/includes.chroot/` 아래) | 비고 |
|---|---|---|
| `lxqt/kokage-azure-dark/`, `lxqt/kokage-azure-light/` | `usr/share/lxqt/themes/` | 패널 · 알림 QSS, `mainmenu.svg` |
| `lxqt/palettes/Kokage-Azure-*.conf` | `usr/share/lxqt/palettes/` | Qt 위젯 팔레트 |
| `icons/Kokage-Azure-Dark/`, `icons/Kokage-Azure-Light/` | `usr/share/icons/` | 앱 아이콘 10종 + 로고. 나머지는 `breeze-dark`/`breeze` 상속 |
| `openbox/Kokage-Azure-*/openbox-3/themerc` | `usr/share/themes/Kokage-Azure-*/openbox-3/` | 현재 저장소의 창 관리자 |
| `kwin/KokageAzure*.colors` | `usr/share/color-schemes/` | KWin으로 바꿀 때 창 장식 색 |
| `wallpapers/kokage-dapple-*.svg` | `usr/share/backgrounds/kokage/` | SVG 원본(2880×1800). PNG가 필요하면 빌드 단계에서 `build_assets.py --png` 또는 `rsvg-convert -w 1920`으로 만든다. 저장소에는 PNG를 커밋하지 않는다 |
| `../design/logo/kokage-mark*.svg` | 필요할 때 `usr/share/pixmaps/` | 설치 프로그램 · 정보 화면 |
| `icons/*/16x16/status/` 외 places · mimetypes · devices | 같은 아이콘 테마 안 | v3: 트레이 상태 120여 개 이름, 폴더 · 파일 형식 · 장치 (`design/shell/README.md`) |
| `fcitx5/Kokage-Azure-*/` | `usr/share/fcitx5/themes/` | `classicui.conf` `Theme=`. SVG는 librsvg pixbuf 로더 필요 |
| `grub/kokage/` | `boot/grub/themes/kokage/` (설치 시) · ISO EFI | `src/*.svg` → PNG, `.pf2`는 빌드 때 생성 (`design/system/README.md` 5절) |

새 패키지는 필요 없다(Noto Sans CJK, Breeze 아이콘, Openbox는 이미 포함). 상시 프로세스도 추가하지 않는다.

## 기본값 제안 (`etc/skel/.config/`)

다크를 기본으로 한다(원칙 1). 라이트는 설정에서 고를 수 있게 둔다.

`lxqt/lxqt.conf`

```ini
[General]
theme=kokage-azure-dark
icon_theme=Kokage-Azure-Dark

[Palette]
; themes/lxqt/palettes/Kokage-Azure-Dark.conf 와 같은 값
base_color=#131B2F
highlight_color=#5195E1
highlighted_text_color=#0C1222
link_color=#82B9F4
link_visited_color=#9FB0CC
text_color=#E8EEF8
window_color=#0C1222
window_text_color=#E8EEF8

[Qt]
; QFont::toString() 결과를 넣는다 — Pretendard Variable 9.75pt 400 (design/TYPOGRAPHY.md)
```

`lxqt/panel.conf` — 위쪽 얇은 띠. 기존 플러그인 구성은 유지하고 배치만 바꾼다.

```ini
[panel1]
position=Top
panelSize=34
iconSize=16
lineCount=1

[fancymenu]
type=fancymenu
alignment=Left
ownIcon=true
icon=/usr/share/icons/Kokage-Azure-Dark/24x24/apps/start-here-kokage.svg

[worldclock]
type=worldclock
customFormat="M'월' d'일' (ddd) AP h:mm"
formatType=custom
```

`kdeglobals` — `KokageAzureDark.colors` 내용 + `[WM] activeFont`(Pretendard Variable 10.5pt 600). Openbox를 쓰는 main 브랜치에서만 `openbox/lxqt-rc.xml`의 `<theme><name>Kokage-Azure-Dark</name>`.

`pcmanfm-qt/lxqt/settings.conf`

```ini
[Desktop]
Wallpaper=/usr/share/backgrounds/kokage/kokage-dapple-dark.png   ; 빌드 시 SVG에서 변환, 또는 Qt SVG 이미지 플러그인이 있으면 .svg
WallpaperMode=zoom
BgColor=#0a1020
FgColor=#e8eef8
ShadowColor=#0a1020
```

KWin으로 바꾸는 경우: `KokageAzureDark.colors`를 `kdeglobals`에 반영(`[General] ColorScheme=KokageAzureDark`와 색 그룹 복사)하고
Breeze 장식의 그림자 · 테두리 효과는 끈다. Openbox와 KWin 중 하나만 기본으로 둔다.

키 이름(`[Palette]`, `customFormat`, `ownIcon` 등)은 Debian 13의 LXQt 2.x 실제 설정 파일로 먼저 확인한다. 다르면 디자인 쪽에 알려 주면 생성기를 고친다.

## 확인할 것

1. 기존 QMP 스크린샷으로 다크/라이트 데스크톱을 찍어 `design/preview/overview.png`, 캔버스 '바탕화면' 보드와 비교.
2. 패널 · 메뉴 · 툴팁 · 알림 · Openbox 제목줄 · 파일 관리자 선택 줄의 대비가 `design/contrast-report.md`와 같은지.
3. 125% / 150% 배율에서 16px 로고(`start-here-kokage`)와 앱 아이콘이 뭉개지지 않는지.
4. 한국어 글자(메뉴, 시계 "12월 7일 (월) 오전 11:04") 잘림 여부.
5. 적용 전후 ISO 크기, 설치 크기, 유휴 PSS/RAM, 서비스 수 — 정적 파일만이므로 증가는 수백 KB 수준이어야 한다.
6. 배터리 시 다크 자동 전환은 Kokage Power 작업에서 별도로 구현 · 측정한다(이 PR 범위 밖).
