# 글꼴 — 런타임 적용 · 라이선스

## 0. 정책 변경 이력 — 왜 Pretendard 중심이 되었나

| 시점 | 제목 · 로고 | 본문 UI | 근거 |
|---|---|---|---|
| 최초 캔버스 | M PLUS Rounded 1c | Noto Sans KR | 둥근 인상. 캔버스 메모에 "실제 OS에서는 Pretendard로 바꿔도 같은 인상" |
| v1 (PR #11) | M PLUS Rounded 1c — 로고 · 큰 제목만, OS에 설치 안 함 | Noto Sans CJK KR (Debian `fonts-noto-cjk`) | Noto Sans KR(Google 가변 글꼴)은 Debian 패키지가 없어 같은 디자인의 CJK 패키지로 |
| v2 (PR #12) | **글자 로고만** M PLUS Rounded 1c(라틴) · Noto Sans KR(한글) | **Pretendard Variable** | 아래 1~4 |

1. **M PLUS Rounded 1c에는 한글이 없다.** 글리프 실측: 한글 음절 0자(가나 189 · 한자 4,954). 한국어 제목에 지정해도 한글은 다른 글꼴로 대체되어, 실제로 둥근 모양이 적용되는 것은 라틴 · 숫자뿐이다. 캔버스의 한글 제목도 대체 글꼴로 그려지고 있었다. UI 제목 글꼴로는 한국어 OS에서 일관되게 쓸 수 없다.
2. **저장소에 기록된 채택 결정과 구현을 따랐다.** PR #10의 `design/reference/TYPOGRAPHY.md`에 "사용자 채택: Pretendard 중심 통합 UI"가 있고, greeter · 잠금 · Plymouth가 이미 Pretendard로 연결되어 있었다. 디자인 문서만 다른 글꼴을 말하면 정책이 둘이 되므로 v2에서 맞췄다. **이 변경을 PR 설명에서 별도 결정 사항으로 밝히지 않은 것은 디자인 쪽 누락**이다.
3. 기술: Pretendard는 한글 11,172자 + 라틴이 같은 메트릭으로 설계된 UI용 글꼴이고 가변 굵기(400/500/600/700을 한 파일로), Debian 13 main 패키지(`fonts-pretendard`), OFL. Noto Sans CJK KR은 이미 설치되어 추가 비용이 없다. 13px 실측에서 Pretendard는 한글이 약 6% 좁아 패널 문구("78% · 6.1W · 5시간 12분 · 12월 7일 오전 11:04")가 약 8% 짧고, 숫자만은 Noto Sans CJK KR이 약 5% 좁다 — 폭 차이는 결정적이지 않고, 주된 근거는 1 · 2다.
4. 비용(되돌릴 근거): Pretendard 추가 설치 크기(패키지 보고 약 13.8 MB)와 Plymouth용 글꼴 문제(3절). Noto Sans CJK KR로 돌아가면 이 비용은 0이다.

최초 정책에서 **유지하는 것**: 글자 로고(`logo/wordmark/`)는 캔버스대로 라틴 `kokage` = M PLUS Rounded 1c ExtraBold, 한글 `코카게 OS` = Noto Sans KR ExtraBold + Medium. 윤곽선 그림이므로 OS에 글꼴을 설치하지 않는다.
본문 글꼴을 Noto Sans CJK KR로 되돌리는 것은 토큰 `type.ui.family` 한 줄 변경이며 시안 재생성으로 끝난다(결정은 사용자).

디자인 기준: **Pretendard Variable**(UI 전체) + **JetBrains Mono**(고정폭) + **Noto Sans CJK**(폴백).
크기와 굵기 역할은 `tokens/kokage-tokens.json`의 `type.roles`가 원본이다.

| 역할 | px (96 dpi) | Qt pt | 굵기 | 쓰임 |
|---|---:|---:|---:|---|
| caption | 11 | 8.25 | 400 | 축 눈금, 각주, 섹션 머리(600) |
| small | 12 | 9 | 400 | 보조 문구, 도움말, 상태 표시줄 |
| body | 13 | 9.75 | 400 | 기본 본문, 표, 입력값 |
| label | 13 | 9.75 | 500 | 단추, 메뉴, 탭, 사이드바 |
| bodyStrong | 13 | 9.75 | 600 | 목록 첫 줄 |
| subtitle | 14 | 10.5 | 600 | 카드 · 대화상자 · 창 제목 |
| title | 16 | 12 | 600 | 섹션 제목 |
| pageTitle | 20 | 15 | 600 | 앱 페이지 제목 |
| metric | 28 | 21 | 600 | 숫자 지표 (tnum) |
| display | 34 | 25.5 | 700 | 설치 · 환영 |
| clock | 48 | 36 | 600 | 잠금 · 바탕화면 시계 (tnum) |

규칙: 크기는 **pt로 지정**해 DPI를 따라가게 한다(`setPixelSize` 금지 — 배율에서 이중 계산이 생긴다). 시계 · % · W · 표의 숫자 열은
OpenType `tnum`을 켠다(Qt 6.7+ `QFont::setFeature("tnum", 1)`, 그 이전 버전이면 생략하고 숫자 열 너비를 고정).

## 1. 패키지와 라이선스

| 글꼴 | 받는 곳 | 라이선스 | 지킬 것 |
|---|---|---|---|
| Pretendard 1.3.9 | **Debian 13 `fonts-pretendard` (main)** 권장. 지금 PR #10은 upstream `PretendardVariable.ttf`를 직접 넣고 있음 | SIL OFL 1.1, **Reserved Font Name "Pretendard"** (© 2021 Kil Hyung-jin). Inter · Source Han Sans · M PLUS 1p 파생 | 글꼴만 따로 팔지 않음. 라이선스 · 저작권 고지 동봉. **글꼴 파일을 고치면(서브셋 포함) 이름에 "Pretendard"를 쓸 수 없음** |
| JetBrains Mono 2.x | Debian은 `fonts-jetbrains-mono`가 **contrib**. main만 쓰면 upstream TTF + `OFL.txt` 동봉(현재 방식) | SIL OFL 1.1, RFN 없음 (© 2020 The JetBrains Mono Project Authors) | 고지 동봉 |
| Noto Sans CJK | `fonts-noto-cjk` (main, 이미 포함) | SIL OFL 1.1 | — |
| M PLUS Rounded 1c | 설치하지 않음 (google/fonts `ofl/mplusrounded1c`) | SIL OFL 1.1 (© The Rounded M+ Project Authors) | 글자 로고 윤곽선에만. 글꼴로 만든 그림은 글꼴 소프트웨어가 아님 |
| Noto Sans KR | 설치하지 않음 (google/fonts `ofl/notosanskr`, 가변) | SIL OFL 1.1 (© Adobe, RFN 'Source') | 한글 글자 로고 윤곽선에만 |

Codex 확인 사항

- `fonts-pretendard`로 바꾸면 보안 · 갱신 · 고지(`/usr/share/doc/fonts-pretendard/copyright`)를 Debian이 맡는다. 바꾸기 전에 `dpkg -L fonts-pretendard`로 가변/정적 파일 구성과 fontconfig 이름(`Pretendard Variable` 또는 `Pretendard`)을 확인하고, 직접 넣은 파일과 **같은 이름이 두 번 등록되지 않게** 하나만 남긴다. 설치 크기는 실측(패키지 Installed-Size 약 13.8 MB 보고).
- 직접 넣는 경우 `/usr/share/doc/kokage-fonts/`에 각 글꼴의 `OFL.txt`와 저작권 줄을 둔다(PR #10 `font-sources.json`의 고정 커밋 · SHA-256 유지).

## 2. 런타임 적용 — 한 곳에서 정하고 모두가 따라가게

글꼴 이름은 아래 표의 각 설정에 **같은 값**으로 들어가야 한다. 기본값은 `/etc/skel`과 시스템 설정으로 넣고, 사용자가 바꾼 값은 덮어쓰지 않는다.

| 대상 | 설정 위치 | 값 |
|---|---|---|
| fontconfig (모든 앱의 기본) | `/etc/fonts/conf.d/60-kokage-fonts.conf` | `sans-serif` → Pretendard Variable, Noto Sans CJK KR / `monospace` → JetBrains Mono, Noto Sans Mono CJK KR. `lang=ja`, `zh-*`일 때는 해당 Noto CJK를 Pretendard보다 앞에 |
| Qt 앱 (LXQt 플랫폼 테마) | `~/.config/lxqt/lxqt.conf` `[Qt] font=` | `Pretendard Variable, 9.75pt, 400`. 문자열은 손으로 쓰지 말고 `QFont::toString()` 결과를 넣는다(Qt 6 형식 16필드) |
| 고정폭 (Qt `QFontDatabase::FixedFont`) | fontconfig `monospace` | JetBrains Mono 9.75pt. QTerminal은 자체 설정에 같은 값 |
| GTK 3 앱 | `~/.config/gtk-3.0/settings.ini` | `gtk-font-name=Pretendard Variable 9.75` (LXQt 모양 설정의 "GTK 설정 적용"이 쓰는 파일과 같게) |
| KWin 제목줄 | `~/.config/kdeglobals` `[WM] activeFont` | `Pretendard Variable, 10.5pt, 600` (subtitle 역할) |
| LXQt 패널 시계 | `panel.conf` `[worldclock]` | 패널 글꼴 상속, 크기 small(9pt) |
| LightDM GTK greeter | `lightdm-gtk-greeter.conf` `font-name=` | `Pretendard Variable 9.75` (현재 10.5 → 본문 역할로 맞춤) |
| 잠금 (i3lock-color) | 실행 인수 `--*-font` | `Pretendard Variable` — 시계 36pt(48px), 날짜 · 안내 10.5pt |
| Plymouth | 스크립트 `Image.Text(..., "<글꼴> 10.5")` | 아래 3절 |
| Xft 렌더링 | `Xft.antialias: 1`, `Xft.hintstyle: hintslight`, `Xft.rgba: none` | OLED는 서브픽셀 배열이 일반 RGB 줄이 아니므로 **회색조 안티에일리어싱**(`rgba none`, `lcdfilter` 끔) |

가변 글꼴: Qt 6는 fontconfig의 이름 붙은 인스턴스(Regular · Medium · SemiBold · Bold)로 400/500/600/700을 고른다 — 이 네 굵기만 쓰면 버전 상관없이 동작한다.
GTK/Pango와 i3lock(cairo)도 같은 인스턴스를 쓴다. 450 같은 중간 굵기는 쓰지 않는다.

## 3. 부팅(Plymouth) 글꼴 — 결정 필요

Plymouth 문구는 initramfs 안에서 그려지므로 글꼴 파일이 initramfs에 들어가야 한다. PR #10은 Pretendard Variable 전체(약 6.7 MB)를 넣는다.

| 방법 | 장점 | 비용 · 조건 |
|---|---|---|
| A. 전체 글꼴 유지 (현재) | 구현 단순, 임의 문구 표시 | initramfs 크기 · 부팅 시 읽기 시간 실측 필요 |
| B. **고정 문구는 빌드 때 그림(PNG)으로**, 임의 문구(오류 · 암호 프롬프트)만 글꼴 | 대부분 부팅에서 글꼴을 쓰지 않음 | 문구 5~6개 PNG 1x/2x. 임의 문구용 글꼴은 여전히 필요 |
| C. 한글 서브셋 글꼴 | 수백 KB 수준 | **OFL RFN 때문에 이름을 바꿔야 함**(예: "Kokage Boot Sans") + OFL 고지 + 원 저작권 줄 유지. 서브셋 밖 글자는 표시 안 됨 |

디자인 권장: **B + A의 작은 대체**(임의 문구는 영어/숫자 위주이므로 Noto Sans CJK 대신 이미 있는 글꼴로 충분한지 Codex가 확인). 결정은 initramfs 크기 · 부팅 시간 실측 뒤 Codex가 한다.

GRUB: `.pf2`로의 형식 변환도 OFL상 수정본이다. 그래서 GRUB 화면은 영어 + JetBrains Mono(RFN 없음)로 한다(`system/README.md` 5절).

## 4. 콘솔(tty)

리눅스 콘솔은 한글을 그리지 못한다. tty · 복구 모드 · Plymouth의 "자세히"(Esc) 화면의 시스템 메시지는 영어 그대로 둔다. kmscon 같은 추가 구성 요소는 넣지 않는다.

## 5. 검증 (NOT TESTED)

- `fc-match sans-serif`, `fc-match monospace`, `fc-match 'sans-serif:lang=ja'`
- Qt: `QFontInfo(qApp->font()).family()`가 Pretendard Variable, 9.75pt
- 한글 · 영문 · 숫자 기준선, 굵기 500/600 실제 적용, 한자 · 가나 폴백 모양(한국어 문서의 한자는 Noto Sans CJK KR 자형)
- 1x / 1.5x / 2x에서 글자 잘림, Fcitx5 조합 중 표시
