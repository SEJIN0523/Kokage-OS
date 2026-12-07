# Kokage 새 버전 내보내기 (온라인 업데이트)

설치된 Kokage는 하루 한 번 목록을 새로 고쳐, `kokage-desktop`의 새 버전이 있으면 알림을 보내고 **설정 → 업데이트**에서 설치 · 되돌리기를 할 수 있습니다. 새 버전을 내보내는 순서:

1. 소스 변경 후 `config/includes.chroot/usr/share/kokage/release.json`의 `version`을 올린다(예: 1.0.0 → 1.0.1). 같은 버전 번호는 다시 게시할 수 없다.
2. 같은 파일 옆 `changelog.json` 맨 앞에 그 버전의 변경 항목을 적는다. 이 항목이 업데이트 화면의 "변경 내역"으로 보인다.
3. `.ci/essentials-request.json`을 바꿔 빌드 + 설치 회귀(`essentials.yml`)를 돌린다.
4. 통과하면 `.ci/apt-repo-request.json`에 `{"action":"publish","build_run_id":"<빌드 실행 번호>","build_commit":"<커밋 40자리>"}`를 넣어 푸시한다. 워크플로가 Debian 13 컨테이너에서 이전 버전 → 새 버전 업데이트와 되돌리기를 실제로 해 본 뒤에만 서명 · 게시한다.
5. 다음 날까지 설치본에 알림이 오고, 바로 받으려면 설정 → 업데이트 → **업데이트 확인**.

Kokage 패키지에 들어가는 것: 이름에 `kokage`가 들어간 `/usr`, `/etc` 아래 파일(설정 · 도구 · 테마 · 아이콘 · 세션 스크립트 · Polkit · 서비스). 새 사용자 기본값(`/etc/skel`)과 다른 Debian 패키지 설정 파일은 ISO에만 있어 업데이트로 바뀌지 않는다. Debian 보안 업데이트는 같은 화면에서 함께 설치된다.
