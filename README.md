# Kokage OS

Debian 13 Stable 기반의 다양한 데스크톱·노트북용 Kokage Azure 데스크톱 OS 개발 프로젝트.
디자인·실사용성·적응성·효율성·안정성·유지보수성을 함께 평가한다. RAM/ISO/설치 용량의 절대 제한은 두지 않으며 실제 비용을 측정한다.
최신 사용자 선택에 따라 다음 Preview는 **LXQt + KWin(X11) GPU 컴포지팅**, LightDM, i3lock-color+xss-lock 및 Debian 기본 PAM으로 통합 중이다. Plasma Workspace는 탑재하지 않는다. 기존 LXQt 성공 ISO와 승인된 Plasma PR8 ISO·PR9 마감 소스는 비교·복구용으로 보존한다. 새 구성의 인증·절전·최종 디자인 승인은 실제 결과로 별도 확인한다.
Phase 2 최소 LXQt·한국어 데스크톱은 BIOS/UEFI Live·설치·실제 그래픽 로그인 검증을 통과했다.
Phase 3은 안정 기준선을 보존하고 같은 러너의 전후 자원·반응성 및 데스크톱 회귀 검증을 통과했다(47602702682).
실기기 전력 효율과 공개 릴리스 전 점검은 남아 있다. [측정 방법과 복구](docs/PHASE3_OPTIMIZATION.md)를 참조한다.

Security Hardening 1.0 후보는 Debian 보안 업데이트, nftables, 요청형 ClamAV 검사와 Control Center 보안 페이지를 통합합니다. [보안 강화 및 복구 안내](docs/SECURITY_HARDENING_KO.md) · [후보 빌드와 실기기 검증 범위](PROJECT_STATUS.md#security-hardening-10-통합-후보-2026-12-08)

현재 전환: [PR #10](https://github.com/SEJIN0523/Kokage-OS/pull/10). [한국어 설치·USB·업데이트·복구 안내](docs/PREVIEW_INSTALL_KO.md)와 [Hiyori 읽기 전용 참고·라이선스 범위](docs/HIYORI_REFERENCE.md)를 제공한다. 디자인 원본은 Claude와 사용자가 승인한 [디자인 시스템 v2](design/UI_KIT.md)이다. LXQt·KWin과 첫 Qt Widgets UI Kit 적용 앱인 Control Center가 같은 토큰을 사용한다. 기본 브라우저는 Firefox ESR이다. main 병합·공개 Release·실기기 파티션 변경은 최종 승인 전 보류다.

## 개발 환경

- 소스 편집, 브랜치, 커밋, push, PR, 실행 조회: 로컬 Windows와 Git/GitHub CLI.
- Debian ISO 빌드: GitHub Actions **표준 `ubuntu-24.04`** 러너의 일회용 Debian 13 chroot.
- Linux 검증: 표준 러너에서 QEMU TCG Live 부팅 및 가용 KVM/TCG를 통한 폐기용 디스크 설치·ISO 없는 부팅.
- Windows에 WSL2, Docker, VM을 설치하지 않는다. 기존 클라우드 연결/mount 문제를 재시도하지 않는다.
- 다른 프로젝트를 수정하지 않으며 ISO/디스크 이미지는 Git에 넣지 않는다.

```powershell
git switch -c feat/example
# 소스 변경 후
python scripts/check-source.py
git diff --check
git add <변경한-파일>
git commit -m "feat: describe change"
git push -u origin HEAD
gh pr create --base main --title "변경 제목" --body-file <PR-본문-파일>
gh run list --branch <브랜치> --limit 5
gh run view <실행-ID> --log-failed
```

`Source checks`는 main push와 PR마다 실행해 기능 브랜치의 중복 검사를 피한다. 전체 ISO는 수동 실행이 원칙이다.
Phase 3 전체 빌드는 수동 실행이며, 기존 Phase 2 ISO와 후보 ISO를 같은 러너에서 순차 검증한다.
워크플로가 main에 등록된 이후에는 다음 명령으로 다른 개발 브랜치에서도 수동 실행할 수 있다.

```powershell
gh workflow run iso.yml --ref <브랜치>
gh run list --workflow iso.yml --branch <브랜치>
gh run download <실행-ID> --name kokage-build-<전체-커밋-SHA> --dir artifacts
```

실행 로그와 버전/패키지 manifest는 3일, 빌드 성공한 개발 ISO와 SHA-256은 1일 보존한다.
ISO 빌드/Live 부팅/설치 후 부팅은 독립 잡으로 실행하므로 각 검증 상태를 확인한다.
검증 실패 시에도 빌드 ISO를 보존하며 `gh run rerun <실행-ID> --failed`는 실패한 잡만 재실행한다.
.ci/iso-validation.json을 사용하는 Phase 2 검증과 별개로, Phase 3 검증 코드만 고칠 때에는 iso.yml의 reuse_run_id/reuse_commit/reuse_sha256 입력으로 기존 Phase 3 ISO를 재사용한다. 소스 동일성 검사를 통과해야 한다.
기존 `Verify existing desktop ISO`는 Phase 2 계열 고정 ISO용이다. `.ci/iso-validation.json`의
실행 ID/원본 커밋/SHA-256을 고정하며 OS 레시피가 원본과 다르면 재사용을 거부한다.
아티팩트가 만료되거나 OS 레시피가 바뀌면 전체 ISO를 다시 빌드하고 입력을 갱신한다.
설치는 러너의 사용 가능한 기존 KVM을 우선하고 없으면 TCG를 사용한다. 가속 방식을 결과에 기록한다.
자동 Release 게시나 PR 병합은 하지 않는다. 아티팩트 만료 후에는 해당 커밋에서 다시 빌드한다.

## Phase 1 설치 이력과 현재 데스크톱 경로

2026-12-06 검증: [ISO 빌드 및 BIOS/UEFI Live PASS](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47579357662),
[같은 ISO의 BIOS/UEFI 설치 및 ISO 없는 부팅 PASS](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47582573310).
원본 실행의 TCG 900초 설치 제한 실패는 이력에 유지하며, 설치 완료는 별도 KVM 재검증 결과다.
ISO는 약 1.043 GiB, 커널은 Debian 공식 6.12.118-1이다. 자세한 조건과 해시는 [BENCHMARKS.md](BENCHMARKS.md)를 참조한다.

과거 Phase 1 ISO는 `kokage-phase1-amd64.iso`, 현재 Phase 2/3 아티팩트는 `kokage-amd64.iso`와 `SHA256SUMS`다.
Windows에서는 내려받은 디렉터리에서 해시를 비교할 수 있다.

```powershell
Get-FileHash .\kokage-phase1-amd64.iso -Algorithm SHA256
Get-Content .\SHA256SUMS
```

새 통합 후보 ISO의 기본 부팅은 Plasma Live 데스크톱이다. 보존한 Phase2/3 및 이전 Preview ISO는 LXQt다. 설치하려면 부트 메뉴의 **Start installer**에서
Debian 공식 텍스트 설치를 선택하고 언어, 키보드, 계정, 대상 디스크와 파티션을 설정한다.
설치가 끝나면 ISO를 분리하고 설치한 디스크로 부팅한다. 과거 Phase 1 CLI ISO에는 데스크톱이 없으며 현재 Phase 2/3 ISO는 LXQt를 포함한다.
현재 텍스트 설치기는 English를 선택하고 설치 후 한국어 세션을 설정한다. CI도 이 경로를 검증한다.
물리 디스크 설치는 사용자 승인 후 별도 진행하며, CI는 새 가상 디스크만 사용한다.

## 구조 및 검증 범위

- `auto/config`: Debian suite/미러/서명 검증/BIOS+UEFI 설정.
- `config/`: 최소 패키지, 일회성 Live 준비 검사, 부트 메뉴 대기 시간.
- `scripts/ci-build.sh`: Ubuntu에서 서명 검증된 Debian 빌더 생성. GitHub 표준 러너 외 실행 거부.
- `scripts/build-in-debian.sh`: Debian 공식 live-build로 ISO, 패키지 목록, SHA-256, 부트 카탈로그 생성.
- `scripts/boot-smoke.py`: 디스크 연결 없이 SeaBIOS/OVMF에서 Live rootfs 준비 마커 확인.
- `scripts/install-smoke.py`: CI 전용 ISO 복사본과 새 qcow2 디스크에서 Debian 설치 및 ext4 루트/Stable 커널 부팅 확인. 자동 파티션 설정과 테스트 계정은 배포 ISO에 넣지 않는다.
- `scripts/run-install-check.sh`: 표준 러너의 기존 KVM 그룹으로 실행하거나 TCG를 사용한다. 장치 권한과 sudoers를 변경하지 않는다.
- `scripts/check-source.py`: Windows에서도 실행 가능한 파일/CI 기본 검사.

빌드 입력은 커밋, suite, 미러, 빌더/ISO 패키지 버전과 `SOURCE_DATE_EPOCH`로 추적한다.
보안 업데이트가 반영되는 이동식 Debian 미러이므로 **비트 단위 동일 ISO는 보장하지 않는다**.
기본 패키지는 공식 Debian 저장소를 사용하고 서명 검증을 끄지 않는다. 별도 잠금 소스와
글꼴은 아래 Preview 구성의 고정 출처/라이선스를 따른다. Ubuntu의 오래된 키링 문제는
공식 Debian 2025.1 키링 패키지의 고정 SHA-256 검증으로 처리한다.
non-free-firmware에는 패키지별 재배포 조건이 있으며 이미지 안의
`/usr/share/doc/*/copyright`와 아티팩트의 `copyright-index.txt`를 확인한다.
공개 릴리스의 소스 제공/라이선스 고지 검토는 별도 출시 조건이다.

부팅 PASS는 Debian 13 Live 루트 파일시스템, amd64, Live 사용자 생성 확인을 의미한다.
설치 검사는 실제 ISO의 설치 프로그램을 실행하고 디스크만 연결해 다시 부팅한다.
Phase 2/3의 GUI·대화형 로그인·가상 네트워크/오디오는 검증했다. Secure Boot 및 실기기 전력/호환성은 별도 검증한다.
TCG 부팅 시간은 노트북 부팅 성능으로 해석하지 않는다.

계획은 [KOKAGE_MASTER_PLAN.md](KOKAGE_MASTER_PLAN.md), 진행 상태는
[PROJECT_STATUS.md](PROJECT_STATUS.md), 이력은 [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)를 참조한다.

## Azure Preview 개발 구성

제품 d5af867의 표준 VGA BIOS Dark1x/UEFI Light2x 설치·로그인·잘못된/정상 암호·자동 잠금·실제 절전/화면 복귀/인증 및 UEFI 종료는 [47659245822 전체 PASS](https://github.com/SEJIN0523/Kokage-OS/actions/runs/47659245822)다. 고정 ISO/원본 실행/측정 요약은 [.ci/preview-validation.json](.ci/preview-validation.json)을 참조한다. VirtIO S3 그래픽 호환성, 실제 AMD/Lenovo·Secure Boot 및 최종 디자인 승인 상태는 KNOWN_ISSUES.md와 구분해서 확인한다. 현재 검증용 Preview이며 공개 릴리스 승인이 아니다.

PR5의 Light 참조를 바탕으로 두 획 로고·물결 배경·Pretendard·JetBrains Mono와
공통 Qt/GTK 스타일을 통합한다. 새 후보의 기본 앱은 Debian의 KWrite, LXImage-Qt,
qpdfview, LXQt Archiver, Firefox ESR을 재사용한다. 자체 제작 앱으로 표기하지 않는다. KWrite는 한글 시작 UTF16 BOM 자동 판별·저장 문제 때문에 선택했으며 이전 FeatherPad 소스/ISO는 보존한다. 공통 KTextEditor/Kate 의존성은 Debian 업데이트 경로를 따르고 메뉴에는 기본 편집기 하나만 표시한다.

Kokage 설정의 **시스템 모드**에서 같은 데스크톱의 Balanced(기본) / Performance / Eco / Lite를 선택한다. Balanced는 기본 효과, Performance는 짧은 애니메이션, Eco는 절제된 효과, Lite는 선택적 효과 최소화다. 모드 전환은 사용자 설정을 백업하고 **원래 설정 복원**을 제공한다. 모드 적용 후 다른 앱에서 설정을 바꾸면 해당 변경을 덮어쓰지 않도록 복원을 중단하고 현재 설정·백업을 보존한다. 전원 공급·지원 기능 감지와 추천은 읽기 전용이며 CPU/EPP/충전 제한을 강제하지 않는다. AC/배터리 자동 전환은 아직 활성화하지 않는다. 실제 배터리 절감 효과는 실기기 검증 전 주장하지 않는다.

터미널에서는 `kokage-profile status`, `kokage-profile set balanced`(또는 `performance`, `eco`, `lite`), `kokage-profile restore`를 사용한다. 미지원 환경에서는 적용을 거부하고 원래 설정을 보존한다. 테마 전환과 화면 효과·하드웨어 전력 정책은 별개다. 여러 데스크톱을 설치해 모드를 전환하지 않는다.

다음 Plasma 통합 후보는 Debian `libkscreenlocker6`의 표준 KScreenLocker를 사용한다. LightDM은 최초 로그인에 유지하고 `/usr/lib/pam.d/kde` 및 공통 PAM 정책을 수정하지 않는다. 잠금·잘못된 암호·정상 인증·자동 잠금·절전 복귀는 새 구성에서 다시 검증한다. Azure 배경·Pretendard·사용자 로고를 표준 Breeze 화면에 적용하며 별도 인증 UI를 개발하지 않는다. 보안 수정은 Debian Stable/보안 저장소의 패키지 업데이트 경로를 따른다. 아래 i3lock-color/xss-lock 설명은 보존한 LXQt 성공 기준선에 해당하며 새 Plasma 이미지에는 중복 설치하지 않는다.

| 이전 LXQt 잠금 후보 | 유지보수·비용 | 디자인과 선택 |
|---|---|---|
| Debian i3lock | Stable 패키지/보안 업데이트 경로, 가장 작은 구성 | 정적 배경·기본 인증 표시. 시계·날짜·글꼴 구성 제약. Debian PAM 정책 제공 및 시각 실행 파일 부재 시 단순 대체 |
| 고정 i3lock-color | 별도 소스 빌드, upstream/Debian 보안 변경 직접 검토, 렌더링 의존성 추가 | Pretendard·한글 상태·시계·날짜·Light/Dark·DPI 대응. Preview 시각 계층으로 통합 |

LightDM은 최초 로그인용으로 유지한다. xss-lock 하나가 기존 세션/logind 이벤트를
받고, LXQt의 유휴 잠금과 수동 잠금도 같은 경로로 처리한다. 기존 LXQt idle watcher가
XScreenSaver timeout을 중지하므로 LXQt의 잠금 action을 사용한다. 새 프로필 기본값은
10분이고 기존 사용자 설정을 강제 변경하지 않는다. 절전은 xss-lock의 readiness FD로 연동한다.
인증은 upstream의 `pam_start("i3lock")`와 Debian `/etc/pam.d/i3lock`을 유지한다.
별도 실행 파일 `/usr/libexec/kokage/i3lock-color`는 패키지 파일을 덮어쓰지 않는다.
블러·애니메이션·상주 테마 서비스는 없고 시계는 잠긴 동안만 초 단위 갱신한다.

`native/locker-source.json`에 소스 커밋/해시, `design/font-sources.json`에 글꼴 출처/해시를
고정한다. BSD-3-Clause 및 포함 코드 고지와 글꼴 OFL 고지를 이미지에 보존한다.
i3lock-color는 Debian 보안 업데이트로 자동 갱신되지 않으므로 upstream 수정과 Debian
i3lock 보안 변경을 검토하고 새 빌드로 반영해야 한다. 인증 소스·PAM 정책은 변경하지 않는다.
실제 검증 상태는 PROJECT_STATUS.md/BENCHMARKS.md를 참조하며 잠금 회귀 통과 전 배포하지 않는다.

연동 근거: [LXQt idle watcher](https://github.com/lxqt/lxqt-powermanagement/blob/2.1.0/src/idlenesswatcher.cpp),
[LXQt 잠금 action](https://github.com/lxqt/lxqt-powermanagement/blob/2.1.0/src/watcher.cpp),
[i3lock-color 원본](https://github.com/Raymo111/i3lock-color).

## 기술 근거

- [Debian Live 빌드 요구 사항](https://live-team.pages.debian.net/live-manual/html/live-manual/installation.en.html)
- [Debian 13 live-build 설정](https://manpages.debian.org/trixie/live-build/lb_config.1.en.html)
- [Debian 2025.1 키링 패키지와 SHA-256](https://packages.debian.org/trixie/all/debian-archive-keyring/download)
- [Debian 공식 자동 설치 설정](https://www.debian.org/releases/trixie/amd64/apbs04.en.html)
