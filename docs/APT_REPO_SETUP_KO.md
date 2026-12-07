# Kokage APT 저장소 — 사용자가 직접 할 일 (한 번만)

설치된 Kokage가 온라인 업데이트를 받으려면 **서명 키**가 필요합니다. 비밀 키는 Claude나 저장소 파일에 들어가면 안 되므로 직접 만들어 GitHub Secret에만 넣습니다. 전체 10분 정도 걸립니다.

| 단계 | 할 일 | 어디서 |
|---|---|---|
| 1 | 서명 키 만들기 | Hiyori 터미널 **또는** Windows의 Git Bash |
| 2 | GitHub Secret 등록 | GitHub 웹 |
| 3 | GitHub Pages 켜기 | GitHub 웹 |
| 4 | 비밀 키 파일 정리 | 1번 컴퓨터 |
| 5 | Claude에게 "설정 완료"라고 알리기 | 채팅 |

---

## 1. 서명 키 만들기

### Hiyori OS에서 (권장)

터미널(Konsole)을 열고 아래를 **한 줄씩** 붙여 넣습니다.

```sh
mkdir -p ~/kokage-key && cd ~/kokage-key
export GNUPGHOME="$PWD/gnupg" && mkdir -m 700 -p "$GNUPGHOME"
gpg --batch --passphrase '' --quick-gen-key 'Kokage OS APT <noreply@users.noreply.github.com>' ed25519 sign 5y
gpg --armor --export-secret-keys > kokage-apt-private.asc
gpg --armor --export > kokage-apt-public.asc
gpg --list-keys
```

- 마지막 줄에 `Kokage OS APT`와 40자리 지문(영문 · 숫자)이 보이면 성공입니다.
- 암호(passphrase)는 일부러 비워 둡니다. GitHub가 자동으로 서명해야 하기 때문입니다. 대신 이 키는 Kokage 저장소 서명에만 쓰고, 파일은 4단계에서 안전한 곳에만 남깁니다.
- 유효 기간은 5년입니다. 그 전에 같은 방법으로 새 키를 만들어 교체합니다.

### Windows에서 (Git Bash)

Git for Windows를 설치했다면 시작 메뉴 → **Git Bash**를 열고 위와 **같은 명령**을 붙여 넣습니다(Git Bash에 gpg가 들어 있습니다). 파일은 `C:\Users\<사용자>\kokage-key` 에 생깁니다.

## 2. GitHub Secret 등록

1. 브라우저에서 `https://github.com/SEJIN0523/Kokage-OS` 를 엽니다.
2. 위쪽 **Settings** → 왼쪽 **Secrets and variables** → **Actions**.
3. **New repository secret** 을 누릅니다.
4. **Name**: `KOKAGE_APT_PRIVATE_KEY` (정확히 이대로).
5. **Secret**: `kokage-apt-private.asc` 파일 내용을 **전부** 붙여 넣습니다. 첫 줄 `-----BEGIN PGP PRIVATE KEY BLOCK-----`부터 마지막 줄 `-----END PGP PRIVATE KEY BLOCK-----`까지 빠짐없이.
   - Hiyori: `cat ~/kokage-key/kokage-apt-private.asc` 로 내용을 띄워 복사하거나, 파일을 텍스트 편집기로 엽니다.
   - Windows: 메모장으로 `kokage-apt-private.asc`를 엽니다.
6. **Add secret**.

(암호를 비워 두었으므로 `KOKAGE_APT_PASSPHRASE`는 만들 필요가 없습니다. 암호를 넣어 만들었다면 같은 방법으로 그 암호를 `KOKAGE_APT_PASSPHRASE` 이름으로 등록합니다.)

## 3. GitHub Pages 켜기

1. 같은 저장소의 **Settings** → 왼쪽 **Pages**.
2. **Build and deployment** → **Source**: `Deploy from a branch`.
3. **Branch**: `gh-pages` / `/(root)` → **Save**.
4. 1~2분 뒤 `https://sejin0523.github.io/Kokage-OS/` 를 열어 "Kokage OS APT 저장소" 문구가 보이면 됩니다. (`gh-pages` 브랜치는 Claude가 미리 만들어 두었습니다.)

이 저장소는 Pages가 **이미 켜져 있습니다**(2026-12-08 확인). Source · Branch가 위와 다르면 위처럼 바꿔 저장하면 됩니다. 지금 Pages로 다른 페이지(디자인 시안 등)를 보여 주고 있었다면 바꾸기 전에 Claude에게 알려 주세요 — 그 페이지는 `gh-pages` 브랜치로 옮겨야 합니다.

저장소는 공개 상태 그대로 두세요(비공개면 무료 요금제에서 Pages가 꺼집니다).

## 4. 비밀 키 파일 정리

- `kokage-apt-private.asc`는 **USB 같은 별도 저장소에 하나만 백업**하고 컴퓨터에서는 지웁니다. 키를 잃어버리면 새 키를 만들어 교체해야 하고, 그 사이 설치된 Kokage는 한 번 수동으로 키를 바꿔야 합니다.
- 비밀 키를 채팅 · GitHub 이슈 · 저장소 파일에 붙여 넣지 마세요. 공개 키(`kokage-apt-public.asc`)는 공개해도 괜찮습니다 — Claude가 Secret에서 공개 키만 뽑아 저장소에 넣습니다.

```sh
# Hiyori: 백업 후 삭제
cp ~/kokage-key/kokage-apt-private.asc /run/media/$USER/<USB이름>/
rm -rf ~/kokage-key
```

## 5. 그다음 Claude가 하는 일

1. Secret에서 **공개 키만** 출력해 `config/kokage-apt/kokage-archive-keyring.asc`로 커밋
2. 최종 ISO 빌드(저장소 주소 · 공개 키 포함) → BIOS · UEFI 설치 회귀
3. 실제 버전 간 업데이트 검증 → `kokage-desktop 1.0.0` 서명 게시
4. 게시된 실제 주소(`https://sejin0523.github.io/Kokage-OS/apt`)를 Debian 13 컨테이너에서 서명 확인
