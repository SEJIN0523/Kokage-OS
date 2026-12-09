// Debian Firefox ESR reads defaults/pref/*.js (not /etc/firefox-esr/*.js).
// Kokage OS 기본값(pref: 사용자가 Firefox에서 바꾸면 그 선택이 우선).
// 세로 공간: 탭을 제목 줄에 넣고(창 버튼은 GTK gtk-decoration-layout으로 표시),
// 북마크 줄은 새 탭에서만 보인다.
pref("browser.tabs.inTitlebar", 1);
pref("browser.toolbars.bookmarks.visibility", "newtab");
// 2026-12-09 상단 바 아래 빈 공간 줄이기: 세로 탭(Firefox 136+ 정식 기능)으로
// 가로 탭 줄을 없애고 주소창 한 줄만 남긴다. 창 버튼은 주소창 오른쪽 끝으로 간다.
// 되돌리기: 탭 칸에서 오른쪽 클릭 → "가로 탭 켜기"(그 선택이 이 기본값보다 우선).
pref("sidebar.revamp", true);
pref("sidebar.verticalTabs", true);
pref("sidebar.main.tools", "history,bookmarks");
// 컴팩트 밀도: 도구 줄 여백만 줄인다(Mozilla 공식 지원 대상은 아님 — 깨지면 이 두 줄만 뺀다).
pref("browser.compactmode.show", true);
pref("browser.uidensity", 1);
