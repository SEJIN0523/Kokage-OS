# Kokage OS — PR #23 로컬 개발 전환 및 인수인계 지시서

작성일: 2026-12-12 (KST)  
대상: **로컬 Codex** (프로젝트 구현·검증 담당)  
목표: 기존 클라우드 개발 성과를 그대로 이어서, 실제 설치된 Kokage 데스크톱의 디자인과 동작을 검증하고 개선 후보를 준비한다.  
승인 정책: **기존 PR #23의 draft 상태 유지. 명시적 승인 전 main 병합, 공식 버전 변경, 공개 APT/ISO 릴리스, 개인 맥북 설치·설정 변경 금지.**

## 0. 즉시 실행할 작업

이 저장소에 있는 본 문서만으로 작업을 시작한다. 외부 채팅 첨부가 열리지 않아도 아래 GitHub 아티팩트 및 기존 소스·보고서를 직접 받아 이어서 수행한다.

클라우드 Codex는 현재까지의 작업을 커밋·푸시했으므로 새로운 GUI 개발을 처음부터 하지 않는다. GitHub의 동일 브랜치를 로컬에 가져와 작업을 이어간다. 원격 코드와 로컬 사용자 작업을 보호한다.

현재 보고서의 "캡처 직접 검토 BLOCKED"는 이 인수인계 시점에 기술 고문이 최신 ZIP을 별도로 다운로드하고 해시를 대조한 뒤 **216장 축소 비교표 및 주요 원본 8장**을 직접 확인함으로써 캡처 접근 자체는 해소되었다. 단, 확인된 캡처 범위만 시각 판정을 갱신하고 전체 디자인 및 패키지 승인으로 확대하지 않는다.

가장 중요한 새 목표는 기존 Debian/Xvfb/Openbox 검증을 **실제로 설치되고 로그인된 Kokage OS 전체 LXQt/KWin 세션**에서 재검증하는 것이다. 모의 창과 앱 SDK만 반복 캡처하지 않는다. 로컬의 가상환경을 활용하여 전체 OS 및 GUI 검증과 실제 before/after를 동시에 진행한다.

## 1. 반드시 이어받을 현재 상태

| 항목 | 값 |
|---|---|
| Repository | https://github.com/SEJIN0523/Kokage-OS |
| PR | https://github.com/SEJIN0523/Kokage-OS/pull/23 |
| 작업 브랜치 | `feat/desktop-ui-polish` |
| PR base | `feat/macbook-low-heat-1.0.11` |
| base SHA | `0be095c43f5c15585ffc5bc59e9115c44c3f668b` |
| 최신 확인 head (문서 포함) | `e34800a1eaac7bb02d3eaa7eadc8e0c11f8cb2c7` |
| 검증 완료 코드 SHA | `934adb374317f8bf046dc658eb6f73782bf60ff5` |
| CI | https://github.com/SEJIN0523/Kokage-OS/actions/runs/48962858879 |
| CI job | real-apps — success |
| 현재 상태 | draft, open, 미병합·미배포 |

작업 개시 시 최신 원격 SHA를 재확인한다. 위 SHA가 최신 원격과 다르면 차이를 먼저 조사한다. 작업 트리의 변경을 reset, checkout -f, clean, 강제 푸시 등으로 없애지 않는다. 새 원격 변경을 덮어쓰지 않는다.

### 우선 읽을 자료

- `docs/UI_POLISH_REPORT_KO.md` — T01~T32 및 미검증 항목, 성능, 후보 패키지
- `docs/UI_CAPTURE_REVIEW_KO.md` — 이전 82장 및 다크 fixture 실패
- `docs/UI_POLISH_BASELINE_KO.md` — 기준선 조사
- `docs/UI_POLISH_UPDATE_KO.md` — 기존 업데이트 경로
- `.github/workflows/native.yml` — 실제 빌드 및 전 페이지 sample-data 캡처
- `.github/workflows/ui-polish.yml` — Debian13 격리 검증, 정확한 baseline 가져오기
- `scripts/ui-polish/debian-test.sh`, `candidate-package.sh`, `baseline-scenes.py`, `real-apps.py`, `performance.py` — 이미 구현한 테스트를 재사용
- 기존 디자인 토큰·로고·아이콘·폰트·네이티브 UI와 경량성 제약을 유지하며, 위 저장소 문서와 본 인수인계 지시를 충분한 시작점으로 삼는다. 기존 상세 지시서의 별도 첨부는 필수 조건이 아니다.

## 2. 독립 검토 결과 (기술 고문, 2026-12-12)

GitHub API의 PR 상태와 CI job/아티팩트 메타데이터, 최신 보고서를 직접 조회했다. ZIP의 SHA-256도 공식 아티팩트 메타데이터와 동일함을 확인했다. 주요 화면 원본과 모든 PNG의 축소 비교표를 확인했으며 아직 실제 오너 맥북 또는 전체 VM을 구동하지는 않았다.

### 시각 검토

| 항목 | 확인 결과 |
|---|---|
| 이전 1.0.11 원본의 Light 복귀 | `before/1x/5-window-0.png`의 sidebar가 밝아진 반면 목록·경로·도구 모음은 어두운 상태로 남아 있고 하단 상태 텍스트도 거의 읽기 어렵다. 기존 원본의 복귀 결함이 직접 확인된다. |
| 후보 실제 PCManFM Light | `debian/1x/pcmanfm/5-window-0.png`에서 목록·사이드바·도구 모음·주소·상태 줄의 밝은 계열과 텍스트가 정상 표시된다. |
| 후보 실제 PCManFM Dark | `debian/1x/pcmanfm/7-window-0.png`에서 목록 및 주요 chrome이 일관된 dark로 표현된다. 기존 큰 흰색 잔존 영역은 관찰되지 않는다. |
| 후보 탭/선택 | `debian/1x/pcmanfm/11-window-0.png`에서 활성 탭·선택 행·경로가 표시되며 텍스트는 읽을 수 있다. |
| 양방향 테마 전환 | 1x/2x 비교표에서 교대하는 밝은/어두운 표면이 일관되며 이전 대형 색상 잔존은 눈에 띄지 않는다. 반복 동작 세부 판정은 기존 자동 테스트 근거와 연결한다. |
| Sakura | 후보의 추가 캡처에서 Light/Dark 계열이 구별된다. 모든 테마의 전수 검증은 아니다. |
| 설정 작은 창 | `debian/1x/control/2-window-0.png`, `4-window-0.png`에서 700×520 아이콘 메뉴·카드·아래쪽 하드웨어 정보가 확인된다. 데이터는 sample-data이며 실제 Lenovo나 맥북의 측정값이 아니다. |
| 파일 충돌 | `debian/1x/pcmanfm/69-window-1.png`에서 파일 비교·이름 입력·Overwrite/무시/Rename/취소가 보인다. 한국어와 영문이 혼재하고, 파란 Overwrite 강조가 destructive 행동에 적절한지 실제 키보드 기본 동작을 추가 확인한다. |
| LXImage Dark | `debian/1x/lximage/3-window-0.png`에서 chrome은 dark지만 빈 중앙 캔버스가 흰색이다. 콘텐츠의 원래 배경인지 테마 적용 누락인지 아직 단정하지 못한다. 실제 이미지/빈 화면의 의미를 구분해 재현한다. |
| 한국어 일관성 | 탐색기 Places/Devices/Bookmarks, 열 Name/Type/Size/Modified 등 영문과 한글이 섞여 있다. 실제 설치 locale/번역 패키지 설정과 upstream 번역 지원을 조사한 뒤 가능한 부분만 정비한다. |
| 전체 시각적 완성도 | 실제 탐색기 색상 결함 수정은 확인된다. 그 밖의 전체 OS 디자인 정체성, 창 장식, 패널/시스템 메뉴 및 설정 전 페이지의 before/after는 확인할 수 없다. |

결론: **실제 PCManFM 테마 결함의 주요 캡처 범위에서 개선 확인. 전체 VISUAL VERIFIED/RELEASE READY는 금지.** 기존 자동 결과는 범위를 유지한다. 다음 PR 보고서에 "독립 검토로 최신 캡처 접근 BLOCKED 해소 — 화면의 일부 시각 확인, 추가 품질 및 설치 검증 진행 중"으로 갱신한다.

### 성능

이미 확인한 최종 Debian SDK 각 variant 5회 측정은 아래와 같다.

| 지표 | 1.0.11 기준 | 후보 | 평가 |
|---|---:|---:|---|
| Control 첫 관리 창 매핑 | 81.39 ms | 82.09 ms | 약 +0.86%; 큰 악화 신호 없음 |
| PCManFM 첫 관리 창 매핑 | 210.07 ms | 208.96 ms | 약 -0.53% |
| Control PSS | 39.64 MiB | 39.86 MiB | +0.22 MiB |
| PCManFM PSS | 40.32 MiB | 38.99 MiB | -1.33 MiB |

이는 창 매핑 및 앱별 짧은 PSS 측정이지 전체 세션, 부팅, 발열, 전력 측정이 아니다. 전체 세션에서 비교를 이어간다.

## 3. 로컬 개발 환경 구성

Windows 개발 PC를 우선 가정하지만 실제 로컬 OS·CPU·RAM·가상화 도구를 먼저 확인하라. Linux가 이미 설치되어 있다면 해당 환경을 활용할 수 있다.

### 3.1 세 개 층의 분리

1. **로컬 Codex 작업 공간**: Git 체크아웃, 코드/문서 수정, 빌드 실행과 캡처 분석. 사용자 일반 폴더와 분리한다.
2. **Debian 13 대상 SDK/격리 컨테이너**: 기존 CI 스크립트를 그대로 재현하여 빠른 테스트·패키지 생성. Windows라면 WSL2/Docker 같은 이용 가능한 격리 Linux 환경을 활용한다.
3. **실제 Kokage 전체 설치 VM**: 실제 1.0.11 기준 이미지로 시작. LXQt/KWin, 패널, 로그인/잠금, IME, 실제 앱, 테스트 볼륨, 업데이트·복구를 검증한다. 로컬 GUI에서 사람이 스크린샷을 직접 확인할 수 있도록 한다.

WSL/컨테이너에서 앱 창이 뜬다는 이유로 실제 Kokage 전체 VM 검증으로 대체할 수 없다. 기본 목표 VM 제안: 4~8 vCPU, 8 GiB RAM, 40~80 GiB 가상 디스크(호스트 여유에 맞추어 조절). 같은 구성에서 기준선과 후보를 비교한다. 테스트 성능은 전체 물리 PC의 절대 성능을 뜻하지 않는다.

사용 중인 가상화 도구가 있으면 그대로 사용한다. 설치 또는 BIOS 변경이 필수라면 이유와 최소한의 사용자 조치를 제시하고 승인 없이 시스템 설정을 변경하지 않는다. 별도 가상 디스크 이외의 개인 디스크 패스스루를 하지 않는다.

### 3.2 소스 가져오기

먼저 기존 로컬 clone의 유무, 변경 상태, 원격, branch를 확인한다. 이미 정상 clone이 있다면 새로운 중복 작업 공간을 무조건 만들지 않는다. 변경 없는 fresh clone을 사용하는 경우 예시:

```bash
git clone --branch feat/desktop-ui-polish https://github.com/SEJIN0523/Kokage-OS.git Kokage-OS
cd Kokage-OS
git status --short --branch
git remote -v
git fetch origin
git rev-parse HEAD
git log -5 --oneline
git branch -vv
```

기존 clone에서는 먼저 `git status --short --branch` 및 `git branch -vv` 확인. 로컬 작업 브랜치가 이미 있으면 추적 상태와 분기 여부부터 확인하고, 작업 트리가 깨끗하며 fast-forward 가능한 경우에만 동기화한다. 로컬 브랜치가 없고 작업 트리가 깨끗할 때는 `git switch --track origin/feat/desktop-ui-polish`를 사용할 수 있다.

`git rev-parse HEAD`와 `git rev-parse origin/feat/desktop-ui-polish`를 대조한다. 문서 커밋 e34800a 또는 이후 정상 원격 변경을 보존한다. 검증 SHA 934adb3로 전체 브랜치를 되감지 않는다. 필요 시 별도 worktree에서 해당 검증 SHA나 base SHA를 비교한다.

### 3.3 기존 QA ZIP 및 원본 baseline 확보

먼저 GitHub Actions에서 직접 artifact를 내려받아 로컬에 보관한다. 필요한 ZIP을 이미 갖고 있다면 재사용하며, 신규 정식 릴리스가 아니다. 이전에 기술 고문이 받은 ZIP은 공식 SHA-256과 일치했다.

- 최신 QA ZIP: `Kokage_PR23_QA_934adb3.zip` (artifact ID 16612136314)
- 원본 build baseline: `Kokage_1.0.11_baseline_0be095c.zip` (artifact ID 16584201546)
- 후보 SHA-256:
  - QA ZIP: `f2da47832b299a9620dbdcd86cacc9c66cc8699bca3ff3c6a9aea9a5a490d9f0`
  - QA ZIP 내 `package/kokage-desktop_1.0.11+pr23.934adb374317_amd64.deb`: `ca8a4ccbe3d80947fffb1d91484c8407abaf80884909a829041038da585dee9f`
  - 원본 baseline ZIP: `5823c551e507a21ab9c1d50539340d1f67314bb6ba80db0cbb50af731f65dbe5`

SHA-256을 로컬에서 재검증한다(Windows PowerShell: Get-FileHash -Algorithm SHA256, Linux: sha256sum). 기존 ZIP을 소스 변경으로 commit하지 않는다. 전용 artifact 디렉터리에 보존하며, 원본 baseline ZIP을 기존 `.github/workflows/ui-polish.yml`이 요구하는 `artifacts/baseline-build/` 구조로 풀어 실제 스크립트가 기대하는 파일 경로를 확인한다. 임의 후보 패키지를 원본 baseline으로 대신하지 않는다.

첨부 파일 없이 시작할 때에는 GitHub CLI가 이미 설치·인증되어 있다면 다음처럼 다운로드한다. 로그인 또는 권한 요구가 있을 경우 사용자에게 해당 단계만 요청하고 자격 증명은 출력하거나 저장소에 커밋하지 않는다.

```bash
gh run download 48962858879 --repo SEJIN0523/Kokage-OS --name ui-polish-debian-934adb374317f8bf046dc658eb6f73782bf60ff5 --dir artifacts/ui-polish-pr23-934adb3
gh run download 48899493535 --repo SEJIN0523/Kokage-OS --name kokage-build-0be095c43f5c15585ffc5bc59e9115c44c3f668b --dir artifacts/baseline-build
```

위 명령은 압축을 해제한 내용을 받으므로 ZIP 전체 해시는 원본 ZIP을 별도로 내려받았을 때 확인한다. 후보 deb는 포함된 SHA256SUMS로 검증한다. 원본 ISO도 필요할 경우 기존 run의 동일 이름 artifact를 별도 경로에 보관한다. 다운로드가 불가능하면 가능한 기존 소스 빌드 및 테스트 준비를 먼저 이어 가고 누락 아티팩트를 명시한다.

GitHub Actions artifact는 보존 기간이 짧다(최신 ZIP 2026-12-15 19:26 KST경 만료 예정, baseline ZIP 2026-12-15 08:53 KST경 만료 예정). 이미 확보한 원본 ZIP을 재사용할 수 있으면 우선 사용한다.

원본 ISO는 [baseline run 48899493535](https://github.com/SEJIN0523/Kokage-OS/actions/runs/48899493535)의 `kokage-iso-0be095c43f5c15585ffc5bc59e9115c44c3f668b` artifact (ID 16584762222)이다. 약 1.79 GB이며 별도 내려받는다. 만료 예정: 2026-12-19 08:53 KST경. 공식 ZIP SHA-256은 `f9fd0f8cf05212cf8026e5ad43e829907617f22e677e43d965e3cb339f5963f9`. 다운로드가 만료되었거나 불가능하면 저장된 base 소스의 기존 빌드 절차로 동일 기준선을 재구성하고 동일 바이너리임을 임의로 주장하지 않는다.

### 3.4 기존 Debian 테스트를 로컬에서 재현

**중요:** `scripts/ui-polish/debian-test.sh`에는 apt 설치, /usr 파일 설치, qa 사용자 생성과 소유권 변경 등 컨테이너를 전제로 한 작업이 있다. Windows 호스트, 평소 사용하는 Linux, 실제 맥북 또는 기존 개발용 WSL 배포판에서 직접 root로 실행하지 않는다. 반드시 폐기 가능한 Debian 컨테이너 안에서 실행한다.

기존 workflow의 정확한 이미지와 명령을 읽고, local QA 전용 checkout에서 필요한 baseline artifact를 확인하여 다음 형태로 재현한다. 호스트의 Docker/WSL 경로와 OS에 맞추어 조정한다.

```bash
# 전용 clone의 Linux 셸에서, baseline 압축 해제 및 파일 확인 후.
# 실제 실행하기 전 docker daemon, bind mount 경로, 저장 공간, 권한을 확인한다.
docker run --rm --name kokage-ui-qa-local \
  -e KOKAGE_SOURCE_SHA="$(git rev-parse HEAD)" \
  -v "$PWD:/work" -w /work \
  debian:13-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 \
  bash scripts/ui-polish/debian-test.sh
```

컨테이너가 bind mount한 checkout에 빌드 결과 및 root/qa UID 소유 파일을 남길 가능성을 고려하여 전용 clone 또는 worktree를 사용한다. 파일 소유권 문제는 특정 테스트 산출물만 대상으로 해결하고 전체 호스트 사용자 폴더의 소유권/권한을 바꾸지 않는다.

기존 native workflow의 source check, token/header/icon generator check, build-native-style, check-native-style, build-control, check-native-kit의 실행 순서를 유지한다. baseline package를 포함한 현재 자동 테스트를 삭제하거나 무시하지 않는다.

필요하다면 재사용 가능한 local QA 진입 스크립트와 README를 작은 별도 변경으로 추가하되, 기존 CI와 다른 결과가 나오지 않도록 같은 테스트·정확한 SHA·동일 조건을 유지한다. 사용자 승인 없이 배포 관련 스크립트를 바꾸지 않는다.

## 4. 로컬 작업 단계

### L0 — 보존 및 인수인계

- 원격 브랜치 및 README/보고서 검토, 기존 변경 보존.
- local environment 및 가용 가상화 도구 조사.
- 최신 QA/원본 baseline 파일의 checksum 검증.
- `git status`, 현재 코드 SHA, 원격 SHA, 설치 버전, 가상화 도구 및 테스트 아티팩트 경로를 기록.
- 클라우드 Codex는 동일 브랜치에서 동시 작업하지 않도록 역할을 분리한다. 원격 변경 발견 시 먼저 검토하고 동기화한다.

### L1 — 기존 테스트 재현 및 빠른 디자인 반복

- 기존 Debian13 QA 수행; 관련 fixture/실제 앱/DPR/프로필 보존 다시 확인.
- 전체 설정 페이지의 before/after를 원본/후보 동일 조건에서 확보.
- 실제 후보 화면을 직접 확인하며 기술 고문의 캡처 검토 항목을 PR 기록에 반영.
- 기존 밝은 잔존 결함이 재발하지 않는지 우선 확인.
- LXImage 빈 캔버스의 white 배경을 문제라고 단정하지 말고 빈 상태/이미지 콘텐츠/설정값의 구분을 조사. 의도된 밝은 캔버스라면 기능 설정을 존중하고 사유 기록. 테마 적용 누락이라면 의미론적 표면 역할로 해결.
- PCManFM 영문 현지화와 기존 번역 파일의 실제 적용 상태 확인; upstream 기능을 해치거나 단순 번역 때문에 앱을 포크하지 않는다.
- 파일 충돌 대화상자의 destructive/default 포커스를 확인. 확인 버튼이 보인다는 이유만으로 동작을 바꾸지 않고 실제 기본 키보드·취소 흐름을 안전하게 검증.
- 기본 화면의 정렬·아이콘·여백·탭·가독성을 실제 앱 기준으로 정리한다.

### L2 — 실제 Kokage 설치 VM 기준선

- 정확한 1.0.11 원본 이미지/기존 설치를 정상 상태로 준비한다.
- 신규 QA 사용자 및 테스트용 임시 파일·가상 디스크만 사용.
- 기준선의 로그인, 데스크톱, 패널, 메뉴, 잠금/복귀, 탐색기, Control Center, QTerminal, LXImage 등 필수 화면 캡처.
- Snapshot 또는 안전한 복제 VM을 준비하고 기준선/후보를 동일 사양·설정으로 비교한다.
- 같은 논리 작업영역 1x/2x 시험을 실제 세션에서 수행하고 패널에 의해 예약된 geometry를 기록한다. 물리 출력만 동일한 1x/2x 비교 금지.
- 실제 앱의 한국어 locale/Fcitx5 및 긴 문자열 확인.

### L3 — 후보 설치·전체 세션 검증

- 기존 보고서의 검토용 deb를 사용할 경우 SHA를 확인한 뒤 **테스트 VM에만** 설치한다. 후보 적용 전/후 실제 패키지 버전 및 플러그인 로드 증거 기록.
- 자체 수정 후에는 정확한 새 SHA의 후보를 기존 build 스크립트로 생성한다. 934adb3의 검증을 새 코드에 그대로 전용하지 않는다.
- 팝업·창 장식·패널·트레이·로그인·잠금 등 현재 미검증 전 범위에 우선순위를 둔다.
- 실제 Files의 북마크 지속성, 테스트 볼륨, 휴지통/복원, 권한 제한·오류, 열기/저장, 상세/아이콘/썸네일/큰 목록, 키보드 접근성 검증.
- Control Center 전 페이지는 sample-data 캡처뿐 아니라 폐기 가능 VM에서 실제 backend 조작을 안전한 범위에서 확인한다.
- 설정·실제 탐색기·데스크톱 대표 화면 (기준선↔후보, Light↔Dark, 1x↔2x)을 제출.
- 오너와 기술 고문의 디자인 판단을 위해 핵심 12~24장과 전체 원본 아티팩트를 별도 보존한다.
- 기능 회귀와 주요 색상/UX 결함이 없고 기존 기능은 보존되어야 한다.

### L4 — 성능·업데이트 검증

- 전체 Kokage 세션 idle PSS, CPU, 실행 속도 및 반복 상태 전환을 기준선과 후보의 동일 VM에서 측정한다.
- macbook-low-heat 기준선의 기존 정책 변경 금지. VM 수치로 실제 맥북 전력/발열을 주장하지 않는다.
- VM에서 패키지 업데이트·앱 재실행/로그아웃·상태 보존·롤백을 검사.
- APT 서명 transport와 설정의 업데이트 UI는 기존 인증 경계를 유지하는 격리 QA 경로가 마련된 경우 검증. 신뢰 확인을 비활성화하거나 공개 저장소를 바꾸지 않는다.
- 신규 설치 및 서명 테스트 환경이 불가한 경우 BLOCKED와 원인을 남긴다.

### L5 — 검증 완료 후 동일 PR로 푸시

개발 중에는 기존 작업을 활용하여 코드를 최소 변경하고 실측 근거를 쌓는다. 작은 논리 단위로 로컬 커밋하되 미완성 코드를 여러 번 원격에 푸시하여 CI를 불필요하게 반복시키지 않는다.

원격 최신 작업과 merge base를 확인한 후, 정상 fast-forward push가 가능하고 필수 로컬 테스트가 통과한 경우 기존 `feat/desktop-ui-polish`에 푸시한다. force push, main 직접 push, 임의 base 변경 금지.

CI의 Native UI checks 및 Debian GUI polish를 필요한 횟수만 실행한다. `.github/workflows/ui-polish.yml`은 `.ci/ui-polish-request.json` 변경 또는 workflow_dispatch로 실행된다는 현행 구조를 확인하고 기존 CI 방식으로 후보 SHA와 결과를 연결한다. 코드가 변경되면 과거 Actions를 새로운 코드의 검증으로 간주하지 않는다.

최종 보고 후 오너와 기술 고문 검토를 기다린다. **PR #23은 명시적 승인 전 draft, 미병합, 미배포.**

## 5. 완료 보고서

- 최신 head SHA 및 테스트 코드 SHA; 이전 e34800a 문서 SHA와 구분.
- 환경별 실행 결과(로컬 SDK/전체 VM/실제 맥북, 각각 distinct).
- 기존 T01~T32의 PASS 범위 및 아직 검증하지 못한 항목.
- 직접 시각 검토의 확인 화면과 남은 결함.
- 새 기능 없이 색상·배치·가독성이 실제로 나아진 부분, 개선 전후 캡처.
- 실제 전체 세션 성능 및 자원 비용.
- 후보 패키지 SHA-256, 기존 설정/테마/즐겨찾기/기능 보존 및 롤백 근거.
- 서명 업데이트/UI·신규 설치·맥북 검증 상태.
- 기존 base 의존 관계와 최종 통합 순서. 아직 병합·배포하지 않는다.

PASS는 실제 검증한 범위에만 사용하고 부분 검증·NOT TESTED·BLOCKED를 구별한다.

## 6. 최우선 금지 사항

- 기존 공식 로고·아이콘·Pretendard, 토큰, LXQt/KWin, PCManFM 엔진 전면 교체 금지.
- 현행 브라우저 영상 가속/코덱·TLP·부트·커널·보안·인증 정책 변경 금지.
- 개인 맥북에 후보 직접 설치 금지. 실제 데이터·개인 프로필·디스크를 테스트하지 않는다.
- 클라우드와 로컬이 동일 브랜치에서 동시에 수정하는 상황 방지.
- Git 강제 reset/clean/force push 금지.
- 공개 배포 및 공식 버전 번호 임의 확정 금지.

이 지시서를 받은 로컬 Codex는 별도의 재설계부터 시작하지 말고 **L0 → L1 → L2 → L3 → L4 → L5** 순서로 실제 검증을 이어간다. 독립적으로 수행 가능한 일은 계속 진행하며, 사용자 직접 승인/설치/조작이 필요한 경우에만 구체적인 요청을 한다.

