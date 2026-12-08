// Debian Firefox ESR reads defaults/pref/*.js (not /etc/firefox-esr/*.js).
// Kokage OS 기본값(pref: 사용자가 Firefox에서 바꾸면 그 선택이 우선).
// 세로 공간: 탭을 제목 줄에 넣고(창 버튼은 GTK gtk-decoration-layout으로 표시),
// 북마크 줄은 새 탭에서만 보인다.
pref("browser.tabs.inTitlebar", 1);
pref("browser.toolbars.bookmarks.visibility", "newtab");
