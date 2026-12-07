# Kokage Capture · Kokage Snap

필요할 때만 실행되는 Qt 6 Widgets 도구 두 개. 상주 프로세스 · 서비스 · 데몬이 없다. UI는 Kokage UI Kit(`native/kokage-ui`), 창 정보는 EWMH(`x11.h`, X11 전용)를 쓴다. 빌드: `scripts/build-tools.sh native/kokage-tools` (`-fPIC`, Qt 6.4–6.8 확인).

## Kokage Capture (`kokage-capture`)

| 호출 | 동작 | 기본 단축키 (`/etc/xdg/lxqt/globalkeyshortcuts.conf`, 이미지 hook이 설정) |
|---|---|---|
| `kokage-capture` | 영역 모드 오버레이 | Print |
| `--mode region` | 영역 | Win+Shift+S |
| `--mode window` | 창 고르기 오버레이 | — |
| `--mode full` | 전체 화면 오버레이(누르거나 Enter) | Shift+Print |
| `--mode active` | 지금 창을 바로 캡처 | Alt+Print |
| `--editor` | 편집 창부터 (시작 메뉴 ‘Kokage 캡처’) | — |
| `--delay N` | N초 뒤 시작 | — |
| `--sample FILE` | 화면 대신 그림 파일, **파일 저장 안 함**(검토 · 예시) | — |
| `--sample FILE --render OUT.png [--render-edits]` | 편집 창을 PNG로 그리고 끝냄(검토용) | — |

- 오버레이: 화면을 얼려 어둡게 하고 위 가운데에 [영역 | 창 | 전체 화면] · 닫기. 1/2/3 키로 모드, Esc · 오른쪽 클릭 취소. 선택 크기(물리 픽셀)를 표시한다. 여러 화면이면 화면마다 오버레이.
- 캡처하면 바로 **클립보드 복사** + **`~/사진/스크린샷/스크린샷 YYYY-MM-DD HHMMSS.png` 자동 저장**(XDG 사진 폴더). 편집하면 같은 파일과 클립보드를 0.5초 뒤 갱신한다.
- 편집: 자르기 · 화살표 · 사각형 · 모자이크, 실행 취소/다시 실행(Ctrl+Z/Y), 복사(Ctrl+C), 다른 이름으로 저장(Ctrl+S, PNG/JPEG), 스크린샷 폴더 열기, 새 캡처(Ctrl+N) · 지연.
- 화면 획득은 Qt `QScreen::grabWindow(0)`(X11 루트 창), 창 영역은 `_NET_CLIENT_LIST_STACKING` + `_NET_FRAME_EXTENTS`. 제목줄 포함.

Codex가 이어받을 일(연결 규격):

1. **클립보드 유지**: LXQt에는 클립보드 관리자가 없어 X11 특성상 편집 창을 닫으면 클립보드 그림이 사라진다. 편집 창을 열어 둔 동안은 유지된다. 상주 관리자를 넣지 않는다면 지금 동작을 유지하고, 넣는다면 `org.freedesktop`/X11 `CLIPBOARD_MANAGER` 표준을 따르는 경량 구현만 검토한다.
2. **알림(선택)**: 저장 완료 알림이 필요하면 `org.freedesktop.Notifications.Notify`(앱 이름 “Kokage 캡처”, 아이콘 `camera-photo`, 본문 = 저장 경로)를 쓴다. 지금은 편집 창의 상태 줄이 같은 정보를 보인다.
3. **ScreenGrab 정리**: 메뉴에서 숨기고 Print 키를 넘겼다(패키지는 그대로). 다음 전체 빌드에서 `screengrab`을 패키지 목록에서 빼도 된다.
4. **Wayland**: 범위 밖. X11 전용(창 모드는 X11 연결이 없으면 꺼진다).

## Kokage Snap (`kokage-snap`)

- Win+Z: 지금 창 위에 레이아웃 5종(2분할 · 2:1 · 3분할 · 왼쪽 크게 3분할 · 4분할) 팝업. 칸을 누르면 그 자리로 옮긴다(작업 표시줄 제외 작업 영역, 여러 화면이면 창이 있는 화면).
- `kokage-snap --apply L:Z`: 팝업 없이 레이아웃 L의 칸 Z로(0부터). 단축키 · 시험용.
- 옮기기는 EWMH `_NET_MOVERESIZE_WINDOW`(출처 표시 2 = 도구)와 최대화 해제 요청 한 번. KWin 자체 빠른 배치(Win+←/→/↑/↓)는 그대로 둔다.
- 남은 제약: Windows 11처럼 최대화 단추에 마우스를 올려 여는 방식은 KWin Breeze 장식을 고쳐야 해서 하지 않았다. 한 칸에 놓은 뒤 나머지 칸을 채울 창을 고르는 ‘스냅 도우미’도 없다(후속 후보: 열린 창 목록을 같은 팝업에 보이는 방식).
