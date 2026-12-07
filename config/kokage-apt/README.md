# Kokage APT 저장소 설정

- `kokage.sources`: 설치본에 들어가는 저장소 주소.
- `kokage-archive-keyring.asc`: 저장소 서명 **공개 키**(비밀 키 아님). 이 파일이 있을 때만 빌드가
  `kokage.sources`와 키링을 이미지와 `kokage-desktop` 패키지에 넣는다. 없으면 개발용 빌드(온라인 업데이트 없음).
- 비밀 키는 GitHub Secret `KOKAGE_APT_PRIVATE_KEY`에만 있다(`docs/APT_REPO_SETUP_KO.md`).
