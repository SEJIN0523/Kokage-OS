# 로그인 · 잠금 · 부팅 · 설치 화면

같은 배경(그늘 사이 햇살), 같은 로고, 같은 글꼴, 같은 컴포넌트를 쓴다. 기준 해상도 1280×800 논리 px.
현재 PR #10 구성(LightDM GTK greeter, i3lock-color + xss-lock, Plymouth script, Debian 설치 프로그램)에서 **바로 구현할 수 있는 범위**로 그렸고,
그 구성으로 안 되는 부분은 "제약"에 적었다. 인증 · 암호 처리는 모두 기존 PAM/polkit/cryptsetup 경로 그대로이며 디자인은 겉모습만 바꾼다.

## 1. LightDM 로그인 — `login-dark.svg`, `login-light.svg`, `login-error-dark.svg`

| 요소 | 규격 | 구현 (lightdm-gtk-greeter) |
|---|---|---|
| 배경 | 바탕화면과 같은 그림, 1x/2x | `background=` (현재 azure-dark.png 경로 유지) |
| 위쪽 띠 | 34px, bar 색, 아래 1px border. 왼쪽 호스트 이름, 가운데 시계, 오른쪽 입력기 · 접근성 · 세션 · 전원 | `indicators=~host;~spacer;~clock;~spacer;~layout;~a11y;~session;~power`, `clock-format=%-m월 %-d일 (%a) %p %-I:%M` |
| 로그인 상자 | 360 폭, surface, 1px border, 반경 16, 안쪽 32 | GTK CSS `#login_window` |
| 사용자 그림 | 88 원, 기본은 남색 앱 타일 로고 | `default-user-image=` 에 `design/logo/kokage-app-tile-navy.svg`를 원형으로 쓸 수 있게 둔 PNG/SVG, `round-user-image=true` |
| 사용자 선택 | dropdown 규격(32) | `#user_combobox` |
| 암호 | textField lg(40), 보기 아이콘 없음(GTK 기본 기능만) | `#password_entry` |
| 로그인 단추 | primary lg, 상자 폭 | `#login_button` (`.suggested-action`) |
| 오류 | infoArea danger "암호가 맞지 않습니다" | `#greeter_infobar` (`.error`) |
| 글꼴 | Pretendard Variable 9.75 | `font-name=` |

제약 — GTK greeter는 상자 안 배치를 바꿀 수 없다(사용자 → 암호 → 단추 순서 고정). 그 범위에서 색 · 반경 · 간격만 맞춘다. 로고는 배경 그림에 넣지 않는다(화면비마다 위치가 어긋남) — 기본 사용자 그림과 위쪽 띠의 작은 로고로 대신한다.

## 2. 잠금 — `lock-dark.svg`, `lock-light.svg`, `lock-states-*.svg`

i3lock-color 인수로 그대로 옮길 수 있는 값이다(현재 `lock-screen.py` 수정 범위).

| 요소 | 값 | i3lock-color |
|---|---|---|
| 시계 | clock 48px(36pt) 600, text | `--time-size=48 --time-pos=x+w/2:y+h/2-110 --time-str=%H:%M` |
| 날짜 | 14px, textSub, "12월 7일 월요일" | `--date-str=%-m월 %-d일 %A --date-pos=x+w/2:y+h/2-70` |
| 표시기 | 반지름 32, 선 2, 안쪽 surface, 테두리 border | `--radius=32 --ring-width=2 --inside-color --ring-color --line-color=00000000` |
| 입력 중 | 테두리 위 accentDeco 호(4px) | `--keyhl-color=<accentDeco>`, `--bshl-color=<textSub>` |
| 확인 중 | 테두리 accentDeco, 안쪽 selection | `--ringver-color --insidever-color --verif-text="확인하는 중"` |
| 틀림 | 테두리 danger, 문구 danger | `--ringwrong-color=<danger> --wrong-text="암호가 맞지 않습니다"` |
| Caps Lock | 문구 warning | `--modif-color`, Caps Lock 표시 켬 |
| 안내 | "암호를 입력하여 잠금 해제" 14px textSub | `--greeter-text` |
| 아래 정보 | 배터리 % · 입력기 | i3lock-color로 넣기 어려우면 생략(배경 그림에 넣지 않음 — 값이 바뀜) |

시계 · 날짜에는 그림자를 넣지 않는다(PR #10 KNOWN_ISSUES "Light 잠금 시계의 강한 그림자") — 대비는 배경 그림의 밝기로 확보한다. 자물쇠 아이콘은 i3lock-color가 그릴 수 없으므로 실제 구현에서는 빠진다(시안의 참고 요소). 빨간 PR #10 값 `#CD877C`는 danger 토큰으로 바꾼다.

## 3. Plymouth 부팅 · 종료 — `plymouth.svg`, `plymouth-boot-1280x800.svg`

- 바탕: `wall`(다크) **#0A1020** — LightDM 배경색과 같아 넘어갈 때 깜빡이지 않음. 스크립트 `Window.SetBackgroundTop/BottomColor(0.039, 0.063, 0.125)`.
- 로고: 다크 그라데이션 로고 96px(2x 192px), 가운데에서 24px 위. 원본 `design/logo/kokage-mark-on-dark.svg`를 빌드 때 PNG로.
- 상태 문구: 로고 아래 48px, 14px, textSub. **실제 이벤트가 있을 때만**: 종료 "안전하게 종료하는 중", 다시 시작 "다시 시작하는 중", fsck "저장장치를 확인하는 중", 그 외 서비스 이름은 "시스템을 준비하는 중 · Esc: 자세히"(현재 스크립트 동작 유지).
- 진행 막대: fsck처럼 실제 비율이 오는 경우에만 240 폭 thin(4) 막대. 그 밖에는 막대 · 회전 표시 없음.
- 디스크 암호: 안내 문구(text) + 280×40 입력 상자(surface, 1px focus 테두리, 반경 8) + 점(•) 개수. 상자는 미리 그린 PNG를 스프라이트로.
- 실패: 제목 "시스템을 시작하지 못했습니다" + 안내 한 줄. 복구 경로(Esc, GRUB 복구 모드)는 그대로.
- 글꼴 · initramfs 크기 결정은 `../TYPOGRAPHY.md` 3절.

### 부팅 문구 — 서비스 이름 대신 쓰는 말 (PR #10 KNOWN_ISSUES: 실제 부팅 프레임에 내부 서비스명 노출)

Plymouth 스크립트는 systemd가 보내는 상태 문자열을 그대로 보여 주지 않는다. 아래 표에 맞는 것만 바꿔 보여 주고, 나머지는 기본 문구로 묶는다.
원문은 Esc(자세히) 화면에서만 보인다.

| 상태 문자열에 들어 있으면 | 보여 줄 문구 |
|---|---|
| `systemd-fsck`, `fsck` | 저장장치를 확인하는 중 |
| `cryptsetup`, `systemd-cryptsetup` | 디스크 암호화를 해제하는 중 |
| `NetworkManager`, `wpa_supplicant` | (표시하지 않음 — 부팅을 기다리게 하지 않는 서비스) |
| `systemd-udev`, `udev` | 장치를 준비하는 중 |
| `plymouth-quit`, `lightdm`, `display-manager` | (표시하지 않음 — 곧 로그인 화면) |
| 종료 단계 `shutdown.target`, `umount` | 안전하게 종료하는 중 |
| 다시 시작 `reboot.target` | 다시 시작하는 중 |
| 그 밖의 모든 것 | 시스템을 준비하는 중 · Esc: 자세히 |

문구는 1초 이상 같은 것을 유지하고(깜빡임 방지), 3초 안에 끝나는 단계는 아예 바꾸지 않는다.


## 4. 설치 화면 — `installer-*.svg`, `d-i-banner.svg`

### 지금 ISO (Debian 설치 프로그램)
그래픽 d-i는 위쪽 배너(800×75)와 GTK 테마 정도만 바꿀 수 있다. `d-i-banner.svg`를 PNG로 바꿔 넣는다(배경 window, 로고 40, "Kokage OS / 설치 · Debian 13 기반"). 텍스트 설치 프로그램(CI)은 바꾸지 않는다.

### 다음 단계 (Qt 설치 프로그램 — Calamares 브랜딩 또는 자체)
시안 5장은 UI Kit 컴포넌트만으로 그렸다. Calamares를 쓰면 branding.desc(색 · 로고 · 사이드바)와 Qt 스타일로 대부분 옮겨지고, 자체 구현이면 `Kk::AppShell`을 그대로 쓴다.

| 단계 | 화면 | 핵심 규칙 |
|---|---|---|
| 시작 | `installer-welcome-*` | 언어 dropdown, "설치 없이 써 보기"(secondary) / "설치 시작"(primary). AC 미연결이면 warning 대신 info로 안내(설치는 막지 않음) |
| 디스크 | `installer-disk-dark` | 디스크 dropdown + 현재 구성 막대(차트 계열 색) + 방법 선택 카드 3개(라디오). "지우고 설치"는 danger 태그 + danger 인라인 알림 |
| 확인 | `installer-confirm-dark` | 속성 목록 요약 + **위험 확인창**(기본 포커스 '취소', 단추 글자 "지우고 설치"). 확인창에 디스크 이름 · 크기를 다시 표시 |
| 설치 | `installer-progress-dark` | 실제 단계 기반 진행률(패키지 412/896), 남은 시간은 '약'. 단계 목록(완료 · 진행 중 · 대기), 자세한 기록은 고정폭 |
| 완료 | `installer-done-dark` | 성공 아이콘, "지금 다시 시작"(primary) / "계속 써 보기" |

단계 사이드바는 `Kk::Sidebar`의 단계 변형(번호 원 22, 완료 시 accent 채움 + ✓)이다.
실기기 파티션 변경은 사용자 승인 사항이므로, 설치 프로그램 구현과 실기기 시험은 Codex의 승인 경계를 따른다.

## 5. GRUB 부팅 메뉴 — `grub-menu.svg`, `grub-advanced.svg`, `themes/grub/kokage/`

설치된 시스템과 ISO의 UEFI 메뉴에 같은 테마를 쓴다. Plymouth · LightDM과 같은 바탕색(`wall` 다크 #0A1020)이라 부팅 전체가 한 화면처럼 이어진다.

| 요소 | 규격 | theme.txt |
|---|---|---|
| 바탕 | 단색 #0A1020 (그림 없음 — 해상도마다 늘어나지 않음) | `desktop-color` |
| 로고 | 다크 그라데이션 96px, 위 18% | `+ image` (`logo.png`) |
| 메뉴 | 600 폭 가운데, 항목 40 · 간격 6 · 안쪽 16. 선택 = selection 바탕 + 1px accentDeco 테두리, 반경 8 | `boot_menu`, `selected_item_pixmap_style = "select_*.png"` (9조각) |
| 글자 | 항목 16px, 선택 Bold, 기본 textSub · 선택 text | `item_font`, `selected_item_font` |
| 시간 제한 | 4px 막대(track/accentDeco) + "Booting in N s" | `progress_bar`/`label` `id = "__timeout__"` — GRUB이 실제 남은 시간으로 채움 |
| 도움말 | 아래 56px "Up/Down select · Enter boot · e edit · c command line" | `+ label` |
| 고급 메뉴 | 커널별 일반 · **recovery mode** 항목 — 복구 진입 경로 | grub-mkconfig 기본 생성 그대로 (`GRUB_DISTRIBUTOR="Kokage OS"`) |

글꼴 — **GRUB 화면은 영어만** 쓴다. 이유: GRUB은 `.pf2` 비트맵 글꼴만 읽고, Pretendard를 `.pf2`로 바꾸는 것은 OFL의 "형식 변경 = 수정본"에 해당해
Reserved Font Name 때문에 이름을 바꿔야 하며 한글 전체를 넣으면 크기도 커진다. JetBrains Mono는 RFN이 없어 `grub-mkfont`로 그대로 변환 가능 →
`JetBrains Mono Regular 14/16`, `Bold 16` 세 개 `.pf2`(라틴만). 한글이 꼭 필요해지면 이름을 바꾼 Pretendard 서브셋(`TYPOGRAPHY.md` 3절 C안)으로.

빌드: `src/*.svg` → 같은 이름 PNG(`rsvg-convert`), `grub-mkfont -s 16 -o jetbrainsmono-16.pf2 JetBrainsMono-Regular.ttf` 등.
`/boot/grub/themes/kokage/`에 두고 `GRUB_THEME=/boot/grub/themes/kokage/theme.txt`, `GRUB_GFXMODE=auto`. 저장소에는 SVG · theme.txt만 넣는다.

ISO BIOS 메뉴(isolinux/syslinux): 테마 기능이 약하므로 바탕 #0A1020, 선택 막대 selection, 글자 #E8EEF8 / #9FB0CC 색만 맞춘다(`vesamenu` `menu color`). 로고 그림은 넣지 않는다.

## 6. 시스템 오류 · 복구 — `recovery-dark.svg`

새 컴포넌트 없이 대화상자 · 상태 화면 · 알림 · 인라인 알림만 조합한다. 문구는 **무슨 일 → 지금 할 수 있는 일 → 자세히** 순서.

| 상황 | 화면 | 구현 위치 |
|---|---|---|
| 앱 응답 없음 | 위험 확인창 "KWrite가 응답하지 않습니다" [기다리기(기본)] [강제로 끝내기] | KWin 응답 없음 대화상자 — 문구는 KWin 번역, 모양은 Kokage 스타일 · 색 구성 |
| 업데이트 중단 | 소프트웨어 앱 첫 화면의 오류 상태 + 속성 목록 + [지금 복구](권한 요청) | Kokage Software — `dpkg --configure -a` 상당 작업은 polkit 경유 |
| 배터리 위험 | 위험 확인창 + 실제 남은 초 진행 막대, [AC 연결함] [지금 최대 절전] | 전원 정책(lxqt-powermanagement 또는 Kokage Power) |
| 저장 공간 부족 | 긴급 알림 + [정리하기] | 알림 · 파일 앱 경고 배너 |
| 기본 그래픽 모드 | 일반 알림 + [진단 열기] | 세션 시작 시 진단 결과 |
| 서비스 시작 실패 | 일반 알림 + [자세히] | systemd 실패 유닛 확인(진단) |
| 세션 시작 실패 | LightDM infobar "세션을 시작하지 못했습니다" | greeter |
| 부팅 실패 | Plymouth "시작 실패" + GRUB 고급 메뉴의 recovery mode | 3 · 5절 |

emergency/rescue 셸, fsck 수동 복구 같은 콘솔 단계는 영어 원문을 그대로 둔다(디자인 대상 아님).

## 7. 검수 (NOT TESTED)

VM 캡처로 greeter · 잠금(각 상태) · Plymouth(부팅 · 종료 · 암호) · d-i 배너를 찍어 이 시안과 나란히 비교. 1x/2x, 1280×800/1920×1200.
